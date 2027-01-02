import json
from contextlib import closing
import shutil
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from build import package
from common import ROOT, DECK_ID, VERB_DECK_ID, MODEL_ID, VERB_MODEL_ID, VERB_MODEL_NAME, anki_note, deck_for, fields_for, is_verb, load_notes, model, verb_model
import sync


class DeckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notes = load_notes()

    def test_packages_have_matching_identities_and_embedded_media(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            full = root / "all.apkg"
            package(self.notes, full, model(), verb_model())
            expected_media = {n["image"] for n in self.notes if n.get("image")}
            with zipfile.ZipFile(full) as archive:
                media = json.loads(archive.read("media"))
                self.assertEqual(len(media), len(expected_media))
                self.assertEqual(set(media.values()), expected_media)
                for key, name in media.items():
                    self.assertEqual(archive.read(key), (ROOT / "media" / name).read_bytes())
                dbpath = root / "all.db"
                dbpath.write_bytes(archive.read("collection.anki2"))
            with closing(sqlite3.connect(dbpath)) as connection:
                records = connection.execute("select guid, mid, flds from notes").fetchall()
                self.assertEqual(len(records), len(self.notes))
                self.assertEqual(connection.execute("select count(*) from cards").fetchone()[0], len(self.notes))
                self.assertEqual(
                    [r[0] for r in connection.execute("select due from cards order by due")],
                    sorted(note["order"] for note in self.notes),
                )
                expected_models = {VERB_MODEL_ID if is_verb(n) else MODEL_ID for n in self.notes}
                self.assertEqual({r[1] for r in records}, expected_models)
                expected_decks = {VERB_DECK_ID if is_verb(n) else DECK_ID for n in self.notes}
                self.assertEqual({r[0] for r in connection.execute("select did from cards")}, expected_decks)
                by_id = {fields.split("\x1f")[0]: guid for guid, _, fields in records}
            for note in self.notes:
                single = root / "single.apkg"
                package([note], single, model(), verb_model())
                with zipfile.ZipFile(single) as archive:
                    dbpath = root / f'{note["id"]}.db'
                    dbpath.write_bytes(archive.read("collection.anki2"))
                with closing(sqlite3.connect(dbpath)) as connection:
                    rows = connection.execute("select guid, flds from notes").fetchall()
                    self.assertEqual(len(rows), 1)
                    self.assertEqual(rows[0][0], by_id[note["id"]])
                    self.assertEqual(rows[0][1].split("\x1f")[2], fields_for(note)["Answer"])

    def test_editing_content_keeps_guid(self):
        original = self.notes[0]
        changed = dict(original, forms={**original["forms"], "genitive": "edited form"}, context="a spoon")
        self.assertEqual(anki_note(original, model()).guid, anki_note(changed, model()).guid)
        self.assertNotEqual(
            anki_note(original, model()).guid,
            anki_note(dict(original, id="et-example-999"), model()).guid,
        )

    def test_sync_rejects_duplicate_notes(self):
        with self.assertRaisesRegex(RuntimeError, "Duplicate"):
            sync.inspect([self.notes[0]], {}, lambda action, **params: [1, 2])

    def test_sync_rejects_remote_edits_and_accepts_repository_edits(self):
        note = self.notes[0]
        desired = fields_for(note)
        remote = dict(desired, Context="A user edited this in Anki.")

        def call(action, **params):
            if action == "findNotes":
                return [123]
            return [{"fields": {k: {"value": v} for k, v in remote.items()}}]

        with self.assertRaisesRegex(RuntimeError, "conflict"):
            sync.inspect([note], {note["id"]: desired}, call)
        with self.assertRaisesRegex(RuntimeError, "conflict"):
            sync.inspect([note], {}, call)
        self.assertEqual(sync.inspect([note], {note["id"]: remote}, call)[0][1], 123)
        remote = desired
        self.assertEqual(sync.inspect([note], {}, call)[0][1], 123)

    def test_repeated_sync_updates_existing_note_once(self):
        note = self.notes[0]
        fields = fields_for(note)
        fields["Context"] = "previous wording"
        remote = {
            "fields": {k: {"value": v} for k, v in fields.items()},
            "tags": ["personal"],
        }
        calls = []

        def call(action, **params):
            calls.append(action)
            if action == "version":
                return 6
            if action == "findNotes":
                return [123]
            if action == "notesInfo":
                return [remote]
            if action == "updateNoteFields":
                self.assertEqual(params["note"]["id"], 123)
                remote["fields"] = {k: {"value": v} for k, v in params["note"]["fields"].items()}
                return None
            if action == "storeMediaFile":
                return params["filename"]
            if action == "addTags":
                remote["tags"] = sorted(set(remote["tags"]) | set(params["tags"].split()))
                return None
            raise AssertionError(f"Unexpected mutation: {action}")

        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "anki.json"
            state.write_text(json.dumps({note["id"]: fields}))
            with (
                patch.object(sync, "STATE", state),
                patch.object(sync, "api", call),
                patch.object(sync, "load_notes", return_value=[note]),
                patch.object(sync, "build"),
                patch.object(sync, "sync_templates"),
                patch.object(sys, "argv", ["sync.py", "--apply"]),
            ):
                sync.main()
                sync.main()
        self.assertEqual(calls.count("updateNoteFields"), 1)
        self.assertNotIn("importPackage", calls)
        self.assertIn("personal", remote["tags"])
        self.assertEqual({k: v["value"] for k, v in remote["fields"].items()}, fields_for(note))

    def test_new_note_uses_package_then_updates_in_place(self):
        note = self.notes[0]
        remote = None
        imported = []

        def call(action, **params):
            nonlocal remote
            if action == "version":
                return 6
            if action == "findNotes":
                return [456] if remote else []
            if action == "importPackage":
                imported.append(params["path"])
                self.assertEqual(Path(params["path"]).name, f'{note["order"]:02d}-{note["id"]}.apkg')
                remote = {"fields": {k: {"value": v} for k, v in fields_for(note).items()}}
                return True
            if action == "notesInfo":
                return [remote]
            if action == "storeMediaFile":
                return params["filename"]
            if action == "addTags":
                return None
            raise AssertionError(f"Unexpected mutation: {action}")

        with tempfile.TemporaryDirectory() as directory:
            with (
                patch.object(sync, "STATE", Path(directory) / "anki.json"),
                patch.object(sync, "api", call),
                patch.object(sync, "load_notes", return_value=[note]),
                patch.object(sync, "build"),
                patch.object(sync, "sync_templates"),
                patch.object(sys, "argv", ["sync.py", "--apply"]),
            ):
                sync.main()
                sync.main()
        self.assertEqual(len(imported), 1)

    def test_missing_and_unverified_forms_are_rejected(self):
        note = self.notes[0]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("cards", "sources", "media"):
                (root / name).mkdir()
            shutil.copyfile(ROOT / "media" / note["image"], root / "media" / note["image"])
            shutil.copyfile(ROOT / "sources" / note["source"], root / "sources" / note["source"])
            incomplete = dict(note, forms={"nominative": note["forms"]["nominative"]})
            path = root / "cards/note.json"
            path.write_text(json.dumps(incomplete))
            with self.assertRaisesRegex(ValueError, "required"):
                load_notes(root)
            unverified = dict(note, forms={**note["forms"], "partitive": "incorrect"})
            path.write_text(json.dumps(unverified))
            with self.assertRaisesRegex(ValueError, "source evidence"):
                load_notes(root)

    def test_template_sync_is_in_place_and_idempotent(self):
        templates = {"Picture → Estonian": {"Front": "{{Question}}", "Back": "{{Answer}}"}}
        styling = {"css": ".card { font-size: 34px; }"}
        actions = []

        def call(action, **params):
            nonlocal templates, styling
            actions.append(action)
            if action == "modelTemplates":
                return templates
            if action == "modelStyling":
                return styling
            if action == "updateModelTemplates":
                templates = params["model"]["templates"]
                return None
            if action == "updateModelStyling":
                styling = {"css": params["model"]["css"]}
                return None
            raise AssertionError(f"Unexpected mutation: {action}")

        sync.sync_templates(call)
        sync.sync_templates(call)
        self.assertEqual(actions.count("updateModelTemplates"), 1)
        self.assertEqual(actions.count("updateModelStyling"), 1)
        self.assertEqual(set(templates), {"Picture → Estonian"})
        self.assertNotIn("Question", templates["Picture → Estonian"]["Front"])
        self.assertNotIn("Source", templates["Picture → Estonian"]["Back"])

    def test_template_sync_rejects_unexpected_template_names(self):
        with self.assertRaisesRegex(RuntimeError, "Unexpected Anki templates"):
            sync.sync_templates(lambda action, **params: {"User template": {}})

    def test_verb_validation_and_template_sync(self):
        verb = next(n for n in self.notes if is_verb(n))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("cards", "sources", "media"):
                (root / name).mkdir()
            shutil.copyfile(ROOT / "sources" / verb["source"], root / "sources" / verb["source"])
            bad_prompt = dict(verb, prompt="Ma lähen koju.")
            path = root / "cards/verb.json"
            path.write_text(json.dumps(bad_prompt))
            with self.assertRaisesRegex(ValueError, "verb prompt"):
                load_notes(root)
            answer = verb["forms"]["present_sg1"]
            sentence = verb["prompt"].split(" (", 1)[0].replace("___", answer)
            bad_answer = dict(verb, answer=f"{answer} — {sentence}")
            path.write_text(json.dumps(bad_answer))
            with self.assertRaisesRegex(ValueError, "verb answer"):
                load_notes(root)

        templates = {"Sentence → Estonian Verb": {"Front": "{{Prompt}}", "Back": "{{Answer}}"}}
        styling = {"css": ".card { font-size: 10px; }"}
        actions = []

        def call(action, **params):
            nonlocal templates, styling
            actions.append(action)
            if action == "modelTemplates":
                return templates
            if action == "modelStyling":
                return styling
            if action == "updateModelTemplates":
                templates = params["model"]["templates"]
                return None
            if action == "updateModelStyling":
                styling = {"css": params["model"]["css"]}
                return None
            raise AssertionError(f"Unexpected mutation: {action}")

        sync.sync_templates(call, model_names=[VERB_MODEL_NAME])
        sync.sync_templates(call, model_names=[VERB_MODEL_NAME])
        self.assertEqual(actions.count("updateModelTemplates"), 1)
        self.assertEqual(actions.count("updateModelStyling"), 1)
        self.assertEqual(set(templates), {"Sentence → Estonian Verb"})
        back = templates["Sentence → Estonian Verb"]["Back"]
        self.assertIn("{{FrontSide}}", back)
        self.assertIn("{{Answer}}", back)
        self.assertIn("{{Context}}", back)

    def test_no_card_targets_parent_deck_directly(self):
        for note in self.notes:
            _, deck_name = deck_for(note)
            self.assertTrue(deck_name.startswith("Languages::Eesti::"), deck_name)

    def test_sync_blocks_silent_deck_moves_without_flag(self):
        note = self.notes[0]
        fields = fields_for(note)
        remote = {"fields": {k: {"value": v} for k, v in fields.items()}, "cards": [999]}
        deck_name = "Languages::Eesti"
        actions = []

        def call(action, **params):
            nonlocal deck_name
            actions.append(action)
            if action == "version":
                return 6
            if action == "findNotes":
                return [123]
            if action == "notesInfo":
                return [remote]
            if action == "cardsInfo":
                return [{"cardId": 999, "deckName": deck_name}]
            if action == "storeMediaFile":
                return params["filename"]
            if action == "addTags":
                return None
            if action == "createDeck":
                return 1
            if action == "changeDeck":
                deck_name = params["deck"]
                return None
            raise AssertionError(f"Unexpected action: {action}")

        with tempfile.TemporaryDirectory() as directory:
            state = Path(directory) / "anki.json"
            state.write_text(json.dumps({note["id"]: fields}))
            with (
                patch.object(sync, "STATE", state),
                patch.object(sync, "api", call),
                patch.object(sync, "load_notes", return_value=[note]),
                patch.object(sync, "build"),
                patch.object(sync, "sync_templates"),
                patch.object(sys, "argv", ["sync.py", "--apply"]),
            ):
                with self.assertRaisesRegex(RuntimeError, "deck conflict"):
                    sync.main()
            self.assertNotIn("changeDeck", actions)
            with (
                patch.object(sync, "STATE", state),
                patch.object(sync, "api", call),
                patch.object(sync, "load_notes", return_value=[note]),
                patch.object(sync, "build"),
                patch.object(sync, "sync_templates"),
                patch.object(sys, "argv", ["sync.py", "--apply", "--move-decks"]),
            ):
                sync.main()
        self.assertEqual(deck_name, deck_for(note)[1])
        self.assertIn("changeDeck", actions)


if __name__ == "__main__":
    unittest.main()
