"""Build a complete deck, single-note packages, and a browser preview."""

import genanki
import chevron

from common import ROOT, DECK_ID, DECK_NAME, anki_note, fields_for, load_notes, model


def package(notes, path, note_model):
    deck = genanki.Deck(DECK_ID, DECK_NAME)
    for note in notes:
        deck.add_note(anki_note(note, note_model))
    result = genanki.Package(deck)
    result.media_files = list(dict.fromkeys(str(ROOT / "media" / n["image"]) for n in notes))
    result.write_to_file(str(path))


def build():
    notes = load_notes()
    out = ROOT / "dist"
    (out / "sequence").mkdir(parents=True, exist_ok=True)
    # Remove obsolete generated packages, never source notes or Anki notes.
    for path in (out / "sequence").glob("*.apkg"):
        path.unlink()
    note_model = model()
    package(notes, out / "estonian.apkg", note_model)
    sections = []
    for note in notes:
        package([note], out / "sequence" / f'{note["order"]:02d}-{note["id"]}.apkg', note_model)
        fields = fields_for(note)
        # Anki renders field HTML without escaping it.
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
        + 'body{background:#e8e5de}article{border-radius:16px}'
        + 'summary{cursor:pointer;margin-top:24px}</style>'
        + "".join(sections) + "</html>"
    )
    print(f"Built {len(notes)} cards, {len(notes)} single-note packages, and dist/preview.html")
    return notes


if __name__ == "__main__":
    build()
