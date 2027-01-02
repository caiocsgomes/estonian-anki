import contextlib
import io
import json
import shutil
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build
import sync
from common import ROOT, fields_for, load_notes, model
from notes import next_identity


class HandoffTests(unittest.TestCase):
    def test_new_topic_extends_the_deck_without_code_changes(self):
        original = load_notes()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("cards", "sources", "media"):
                shutil.copytree(ROOT / name, root / name)
            allocation = next_identity(original, "food")
            # Synthetic source IDs isolate the test from live dictionary records.
            forms = {"nominative": "õun", "genitive": "õuna", "partitive": "õuna"}
            source = {
                "word": "õun", "word_id": 900001, "meaning_id": 900002,
                "paradigm_id": 900003, "forms": forms,
            }
            note = dict(
                original[0], id=allocation["id"], order=allocation["order"],
                forms=forms, context="apple", tags=[allocation["tag"]],
                source="900001-900002-900003.json",
            )
            (root / "sources" / note["source"]).write_text(json.dumps(source))
            (root / allocation["card_file"]).write_text(json.dumps(note))
            notes = load_notes(root)
            self.assertEqual(len(notes), len(original) + 1)
            self.assertEqual(notes[-1]["forms"], forms)
            self.assertEqual(fields_for(notes[-1])["Answer"], "õun, õuna, õuna")
            with patch.object(build, "ROOT", root):
                build.package(notes, root / "deck.apkg", model())
            with zipfile.ZipFile(root / "deck.apkg") as archive:
                # The fixture shares a picture with an existing note.
                expected_media = {n["image"] for n in notes if n.get("image")}
                self.assertEqual(len(json.loads(archive.read("media"))), len(expected_media))
                database = root / "deck.db"
                database.write_bytes(archive.read("collection.anki2"))
            with contextlib.closing(sqlite3.connect(database)) as connection:
                self.assertEqual(connection.execute("select count(*) from notes").fetchone()[0], len(notes))
                self.assertEqual(connection.execute("select count(*) from cards").fetchone()[0], len(notes))

    def test_duplicate_target_is_rejected_but_another_meaning_is_allowed(self):
        original = load_notes()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("cards", "sources", "media"):
                shutil.copytree(ROOT / name, root / name)
            note = dict(original[0], id="et-other-001", order=max(n["order"] for n in original) + 1)
            path = root / "cards/duplicate.json"
            path.write_text(json.dumps(note))
            with self.assertRaisesRegex(ValueError, "duplicate word and meaning"):
                load_notes(root)
            source = json.loads((root / "sources" / note["source"]).read_text())
            source["meaning_id"] = 900004
            note["source"] = f'{source["word_id"]}-900004-{source["paradigm_id"]}.json'
            (root / "sources" / note["source"]).write_text(json.dumps(source))
            path.write_text(json.dumps(note))
            self.assertEqual(len(load_notes(root)), len(original) + 1)

    def test_identity_allocation_supports_long_sequences_and_hyphenated_topics(self):
        result = next_identity([{"id": "et-public-transport-999", "order": 1532}], "public-transport")
        self.assertEqual(result["id"], "et-public-transport-1000")
        self.assertEqual(result["order"], 1533)
        with self.assertRaises(ValueError):
            next_identity([], "../unsafe")

    def test_adoption_is_read_only_and_refuses_differing_content(self):
        note = load_notes()[0]
        fields = fields_for(note)
        actions = []

        def call(action, **params):
            actions.append(action)
            if action == "version":
                return 6
            if action == "findNotes":
                return [123]
            if action == "notesInfo":
                return [{"fields": {k: {"value": v} for k, v in fields.items()}}]
            raise AssertionError(f"Adoption must not mutate Anki: {action}")

        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "nested/anki.json"
            with (
                patch.object(sync, "STATE", state),
                patch.object(sync, "api", call),
                patch.object(sync, "load_notes", return_value=[note]),
                patch.object(sys, "argv", ["sync.py", "--adopt-current"]),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                sync.main()
                baseline = state.read_text()
                self.assertEqual(json.loads(baseline)[note["id"]], fields)
                fields = dict(fields, Context="A separate edit in Anki")
                with self.assertRaisesRegex(RuntimeError, "conflict"):
                    sync.main()
                self.assertEqual(state.read_text(), baseline)
        self.assertEqual(set(actions), {"version", "findNotes", "notesInfo"})


if __name__ == "__main__":
    unittest.main()
