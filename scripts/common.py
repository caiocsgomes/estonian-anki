"""Shared note validation and Anki identities."""

import html
import json
import re
from pathlib import Path

import genanki

ROOT = Path(__file__).resolve().parents[1]
DECK_ID = 1940726011
MODEL_ID = 1940726012
DECK_NAME = "Languages::Eesti"
MODEL_NAME = "Estonian Q-A-Context"
FIELDS = ["StableID", "Question", "Answer", "Context", "Picture", "Source"]
CASES = ("nominative", "genitive", "partitive")


def load_notes(root=ROOT):
    notes = []
    seen = set()
    orders = set()
    for path in sorted((root / "cards").glob("*.json")):
        note = json.loads(path.read_text())
        required = {"id", "order", "forms", "context", "image", "tags", "source"}
        if set(note) != required:
            raise ValueError(f"{path}: unexpected or missing fields")
        if not re.fullmatch(r"et-kitchen-\d{3}", note["id"]):
            raise ValueError(f"{path}: invalid stable ID")
        if note["id"] in seen or note["order"] in orders:
            raise ValueError(f"{path}: duplicate ID or order")
        if type(note["order"]) is not int or note["order"] < 1:
            raise ValueError(f"{path}: order must be a positive integer")
        for field in ("context", "image", "source"):
            if not isinstance(note[field], str) or not note[field].strip():
                raise ValueError(f"{path}: {field} must contain text")
        if not isinstance(note["forms"], dict) or set(note["forms"]) != set(CASES):
            raise ValueError(f"{path}: nominative, partitive, and genitive are required")
        for case, value in note["forms"].items():
            if not isinstance(value, str) or not value.strip() or len(value.split()) > 3:
                raise ValueError(f"{path}: invalid {case} form")
        if not isinstance(note["tags"], list) or not note["tags"]:
            raise ValueError(f"{path}: tags must be a nonempty list")
        if any(not isinstance(t, str) or not re.fullmatch(r"[\w:-]+", t) for t in note["tags"]):
            raise ValueError(f"{path}: invalid tags")
        if Path(note["image"]).name != note["image"]:
            raise ValueError(f"{path}: image must be a filename")
        if not (root / "media" / note["image"]).is_file():
            raise ValueError(f"{path}: missing image")
        if not re.fullmatch(r"\d+\.json", note["source"]):
            raise ValueError(f"{path}: invalid source filename")
        source = json.loads((root / "sources" / note["source"]).read_text())
        if source["word"] != note["forms"]["nominative"] or not source["meaning_id"]:
            raise ValueError(f"{path}: source does not match answer")
        if source.get("forms") != note["forms"]:
            raise ValueError(f"{path}: forms do not match source evidence")
        seen.add(note["id"])
        orders.add(note["order"])
        notes.append(note)
    if not notes:
        raise ValueError("No notes found")
    return sorted(notes, key=lambda n: n["order"])


def fields_for(note):
    answer = ", ".join(html.escape(note["forms"][case]) for case in CASES)
    return {
        "StableID": note["id"],
        "Question": "",
        "Answer": answer,
        "Context": html.escape(note["context"]),
        "Picture": f'<img src="{html.escape(note["image"], quote=True)}" alt="Kitchen item">',
        "Source": "",
    }


def model():
    return genanki.Model(
        MODEL_ID,
        MODEL_NAME,
        fields=[{"name": field} for field in FIELDS],
        templates=[{
            "name": "Picture → Estonian",
            "qfmt": (ROOT / "templates/front.html").read_text(),
            "afmt": (ROOT / "templates/back.html").read_text(),
        }],
        css=(ROOT / "templates/style.css").read_text(),
        sort_field_index=0,
    )


def anki_note(note, note_model):
    fields = fields_for(note)
    return genanki.Note(
        model=note_model,
        fields=[fields[f] for f in FIELDS],
        tags=note["tags"],
        guid=genanki.guid_for("estonian-anki", note["id"]),
        due=note["order"],
    )
