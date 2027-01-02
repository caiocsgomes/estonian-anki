"""Shared note validation and Anki identities."""

import html
import json
import re
from pathlib import Path

import genanki

ROOT = Path(__file__).resolve().parents[1]
DECK_ID = 1940726011
VERB_DECK_ID = 1940726014
MODEL_ID = 1940726012
VERB_MODEL_ID = 1940726013
DECK_NAME = "Languages::Eesti::Nouns"
VERB_DECK_NAME = "Languages::Eesti::Verbs"
MODEL_NAME = "Estonian Q-A-Context"
VERB_MODEL_NAME = "Estonian Verb Sentence"
FIELDS = ["StableID", "Question", "Answer", "Context", "Picture", "Source"]
VERB_FIELDS = ["StableID", "Prompt", "Answer", "Context", "Picture"]
CASES = ("nominative", "genitive", "partitive")
VERB_FORMS = ("ma", "da", "present_sg1")
TOPIC_PATTERN = r"[a-z]+(?:-[a-z]+)*"
NOTE_ID_PATTERN = rf"et-{TOPIC_PATTERN}-[0-9]{{3,}}"


def is_verb(note):
    return note.get("type") == "verb"


def note_label(note):
    return note["forms"]["ma"] if is_verb(note) else note["forms"]["nominative"]


def model_name_for(note):
    return VERB_MODEL_NAME if is_verb(note) else MODEL_NAME


def deck_for(note):
    return (VERB_DECK_ID, VERB_DECK_NAME) if is_verb(note) else (DECK_ID, DECK_NAME)


def _validate_common(note, path, seen, orders, require_tags=True):
    if not isinstance(note["id"], str) or not re.fullmatch(NOTE_ID_PATTERN, note["id"]):
        raise ValueError(f"{path}: invalid stable ID")
    if note["id"] in seen or note["order"] in orders:
        raise ValueError(f"{path}: duplicate ID or order")
    if type(note["order"]) is not int or note["order"] < 1:
        raise ValueError(f"{path}: order must be a positive integer")
    if not isinstance(note["tags"], list) or (require_tags and not note["tags"]):
        raise ValueError(f"{path}: tags must be a nonempty list")
    if any(not isinstance(t, str) or not re.fullmatch(r"[\w:-]+", t) for t in note["tags"]):
        raise ValueError(f"{path}: invalid tags")
    if not isinstance(note["source"], str) or not re.fullmatch(r"[0-9]+(?:-[0-9]+){0,2}\.json", note["source"]):
        raise ValueError(f"{path}: invalid source filename")


def _validate_image(image, path, root):
    if not isinstance(image, str) or not image.strip():
        raise ValueError(f"{path}: image must contain text")
    if Path(image).name != image:
        raise ValueError(f"{path}: image must be a filename")
    if not (root / "media" / image).is_file():
        raise ValueError(f"{path}: missing image")


def _validate_source(note, path, root, targets):
    source = json.loads((root / "sources" / note["source"]).read_text())
    for field in ("word_id", "meaning_id", "paradigm_id"):
        if type(source.get(field)) is not int or source[field] < 1:
            raise ValueError(f"{path}: source needs a positive {field}")
    expected_word = note["forms"]["ma"] if is_verb(note) else note["forms"]["nominative"]
    if source["word"] != expected_word or not source["meaning_id"]:
        raise ValueError(f"{path}: source does not match answer")
    if source.get("forms") != note["forms"]:
        raise ValueError(f"{path}: forms do not match source evidence")
    target = (source["word_id"], source["meaning_id"])
    if target in targets:
        raise ValueError(f"{path}: duplicate word and meaning; edit the existing note")
    targets.add(target)


def load_notes(root=ROOT):
    notes = []
    seen = set()
    orders = set()
    targets = set()
    for path in sorted((root / "cards").glob("*.json")):
        note = json.loads(path.read_text())
        if is_verb(note):
            required = {"type", "id", "order", "forms", "prompt", "answer", "meaning", "tags", "source"}
            allowed = required | {"image"}
            if not required.issubset(note) or not set(note).issubset(allowed):
                raise ValueError(f"{path}: unexpected or missing fields")
            _validate_common(note, path, seen, orders, require_tags=False)
            for field in ("prompt", "answer", "meaning"):
                if not isinstance(note[field], str) or not note[field].strip():
                    raise ValueError(f"{path}: {field} must contain text")
            if not isinstance(note["forms"], dict) or set(note["forms"]) != set(VERB_FORMS):
                raise ValueError(f"{path}: ma, da, and present_sg1 forms are required")
            for form_name, value in note["forms"].items():
                if not isinstance(value, str) or not value.strip() or len(value.split()) > 3:
                    raise ValueError(f"{path}: invalid {form_name} form")
            if "___" not in note["prompt"] or f'({note["forms"]["ma"]})' not in note["prompt"]:
                raise ValueError(f"{path}: verb prompt must include ___ and ({note['forms']['ma']})")
            if not note["answer"].startswith(f'{note["forms"]["present_sg1"]} — '):
                raise ValueError(f"{path}: verb answer must start with '{note['forms']['present_sg1']} — '")
            if "image" in note:
                _validate_image(note["image"], path, root)
        else:
            required = {"id", "order", "forms", "context", "image", "tags", "source"}
            if set(note) != required:
                raise ValueError(f"{path}: unexpected or missing fields")
            _validate_common(note, path, seen, orders)
            if not isinstance(note["context"], str) or not note["context"].strip():
                raise ValueError(f"{path}: context must contain text")
            _validate_image(note["image"], path, root)
            if not isinstance(note["forms"], dict) or set(note["forms"]) != set(CASES):
                raise ValueError(f"{path}: nominative, genitive, and partitive are required")
            for case, value in note["forms"].items():
                if not isinstance(value, str) or not value.strip() or len(value.split()) > 3:
                    raise ValueError(f"{path}: invalid {case} form")
        _validate_source(note, path, root, targets)
        seen.add(note["id"])
        orders.add(note["order"])
        notes.append(note)
    if not notes:
        raise ValueError("No notes found")
    return sorted(notes, key=lambda n: n["order"])


def fields_for(note):
    if is_verb(note):
        principal = ", ".join(note["forms"][name] for name in VERB_FORMS)
        context = f'{note["meaning"]} · {principal}'
        picture = (
            f'<img src="{html.escape(note["image"], quote=True)}" alt="Vocabulary picture">'
            if note.get("image") else ""
        )
        return {
            "StableID": note["id"],
            "Prompt": html.escape(note["prompt"]),
            "Answer": html.escape(note["answer"]),
            "Context": html.escape(context),
            "Picture": picture,
        }
    answer = ", ".join(html.escape(note["forms"][case]) for case in CASES)
    return {
        "StableID": note["id"],
        "Question": "",
        "Answer": answer,
        "Context": html.escape(note["context"]),
        "Picture": f'<img src="{html.escape(note["image"], quote=True)}" alt="Vocabulary picture">',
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


def verb_model():
    return genanki.Model(
        VERB_MODEL_ID,
        VERB_MODEL_NAME,
        fields=[{"name": field} for field in VERB_FIELDS],
        templates=[{
            "name": "Sentence → Estonian Verb",
            "qfmt": (ROOT / "templates/verb_front.html").read_text(),
            "afmt": (ROOT / "templates/verb_back.html").read_text(),
        }],
        css=(ROOT / "templates/verb_style.css").read_text(),
        sort_field_index=0,
    )


def anki_note(note, note_model=None):
    if note_model is None:
        note_model = verb_model() if is_verb(note) else model()
    field_names = VERB_FIELDS if is_verb(note) else FIELDS
    fields = fields_for(note)
    return genanki.Note(
        model=note_model,
        fields=[fields[f] for f in field_names],
        tags=note["tags"],
        guid=genanki.guid_for("estonian-anki", note["id"]),
        due=note["order"],
    )
