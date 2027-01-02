"""Build a complete deck, single-note packages, and a browser preview."""

import genanki
import chevron

from common import (
    ROOT,
    anki_note,
    deck_for,
    fields_for,
    is_verb,
    load_notes,
    model,
    verb_model,
)


def package(notes, path, note_model=None, verb_note_model=None):
    decks = {}
    noun_model = note_model or model()
    v_model = verb_note_model or verb_model()
    for note in notes:
        deck_id, deck_name = deck_for(note)
        if deck_id not in decks:
            decks[deck_id] = genanki.Deck(deck_id, deck_name)
        selected = v_model if is_verb(note) else noun_model
        decks[deck_id].add_note(anki_note(note, selected))
    result = genanki.Package(list(decks.values()))
    result.media_files = list(dict.fromkeys(
        str(ROOT / "media" / n["image"]) for n in notes if n.get("image")
    ))
    result.write_to_file(str(path))


def build():
    notes = load_notes()
    out = ROOT / "dist"
    (out / "sequence").mkdir(parents=True, exist_ok=True)
    # Remove obsolete generated packages, never source notes or Anki notes.
    for path in (out / "sequence").glob("*.apkg"):
        path.unlink()
    noun_model = model()
    v_model = verb_model()
    package(notes, out / "estonian.apkg", noun_model, v_model)
    sections = []
    for note in notes:
        package([note], out / "sequence" / f'{note["order"]:02d}-{note["id"]}.apkg', noun_model, v_model)
        fields = fields_for(note)
        # Anki renders field HTML without escaping it.
        if is_verb(note):
            front_template = (ROOT / "templates/verb_front.html").read_text()
            back_template = (ROOT / "templates/verb_back.html").read_text()
        else:
            front_template = (ROOT / "templates/front.html").read_text()
            back_template = (ROOT / "templates/back.html").read_text()
        for name in fields:
            front_template = front_template.replace("{{" + name + "}}", "{{{" + name + "}}}")
            back_template = back_template.replace("{{" + name + "}}", "{{{" + name + "}}}")
        front = chevron.render(front_template, fields)
        back = chevron.render(back_template, {**fields, "FrontSide": ""})
        front = front.replace('src="', 'src="../media/')
        sections.append(
            f'<article class="card"><small>{note["order"]:02d} / {len(notes)}</small>'
            f'{front}<details><summary>Show answer</summary>'
            f'{back}</details></article>'
        )
    (out / "preview.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Estonian vocabulary cards</title><style>'
        + (ROOT / "templates/style.css").read_text()
        + "\n.prompt { font-size: 24px; line-height: 1.4; margin-top: 16px; }\n"
        + 'body{background:#e8e5de}article{border-radius:16px}'
        + 'summary{cursor:pointer;margin-top:24px}</style>'
        + "".join(sections) + "</html>"
    )
    print(f"Built {len(notes)} cards, {len(notes)} single-note packages, and dist/preview.html")
    return notes


if __name__ == "__main__":
    build()
