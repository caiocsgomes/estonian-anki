# Estonian Anki

## Card rules

- Store editable notes as JSON files in `cards/`.
- Use one note for one Estonian word and one meaning.
- Show only the picture on the front. Do not show a written question.
- Always show three singular forms on the back: nominative, genitive, then partitive.
- Show the forms as one comma-separated line, without case labels.
- Example: `lusikas, lusika, lusikat`.
- Store these forms in the note's `forms` object.
- Put the English meaning in Context on the back.
- Use a 24px answer font and 16px context font.
- Do not show source links on either side of a card.
- Verify the word, meaning, and all three forms with Ekilex.
- Record the word ID, meaning ID, and image URL in `sources/`.
- Keep form evidence and source links in `sources/`, outside the displayed card.
- Use one verified paradigm consistently when a word has alternative forms.
- Keep API keys in environment variables. Never save keys in files.
- Use `estonian::kitchen` tags for kitchen vocabulary.

## Identity and history

- Never change an existing note's `id`.
- Keep model ID, deck ID, field order, and template order stable.
- Keep the legacy Question and Source fields empty. Do not remove these fields.
- Never delete and recreate existing notes.
- Build exports with `python scripts/build.py`.
- Use `python scripts/sync.py` to preview Anki changes.
- Use `python scripts/sync.py --apply` to apply changes.
- Synchronize template and styling changes through AnkiConnect.
- Stop if Anki content conflicts with the last synchronized content.
- Preserve review history and tags that Anki users add.
- Do not remove notes from Anki when a source file disappears.

## Checks

- Run `python -m unittest discover -s tests -v`.
- Run `python scripts/build.py` after card or template changes.
- Inspect `dist/preview.html` after visual changes.
- Do not claim live synchronization works until Anki accepts it.
