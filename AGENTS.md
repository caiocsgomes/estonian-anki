# Estonian Anki

## Start each task

- Read this file and `README.md`. Do not depend on an earlier chat.
- Target decks: `Languages::Eesti::Nouns` for pictured nouns and adjectives, and `Languages::Eesti::Verbs` for verbs. Keep `Languages::Eesti` empty as the parent deck.
- Run `make setup` if `.venv/` is missing.
- Run `.venv/bin/python scripts/notes.py list` before adding notes.
- Check the current Anki profile before synchronizing.
- Keep one agent responsible for writes and synchronization at a time.
- On a new clone, run `make adopt-current` before editing existing notes.
- Adoption records matching notes locally. It does not change Anki.
- If adoption reports a conflict, reconcile the content before continuing.
- For another worktree, set `ANKI_STATE_DIR` to the existing checkout's absolute `.state` path.
- Use the same state directory only for the same Anki collection.

## Git approval

- Show the diff before committing or pushing repository changes.
- Ask for approval to commit and push after showing the diff.
- Commit approved changes to `main`.
- Push approved commits to `origin/main`.
- Do not create a task branch or open a pull request.

## Supported cards

- `Estonian Q-A-Context` supports pictured nouns and adjectives with three singular case forms.
- `Estonian Verb Sentence` supports verb conjugation cards in short Estonian sentences.
- Do not mix card types in the same Anki note type.
- Ask for the desired answer forms and prompt before adding another card type.
- If a pictured noun or adjective has no suitable image, ask for one or obtain an attributed image separately.

### Verb cards

- Follow the [*Fluent Forever* approach to verb conjugation](https://blog.fluent-forever.com/how-to-learn-verb-conjugations): learn verb forms in sentences.
- Use one short Estonian sentence with one blank (`___`) and the `-ma` infinitive hint on the front.
- Show the missing verb form and the complete sentence on the back (`<form> — <sentence>`).
- Show the English meaning and principal parts (`-ma`, `-da`, `ma`-present) in Context on the back.
- Keep `image` optional for verb notes.
- Store verb cards in the `Languages::Eesti::Verbs` deck without topic tags (`"tags": []`).
- Use `et-verbs-<sequence>` as the stable ID.
- Example front: `Ma ___ täna koju. (minema)`
- Example back: `lähen — Ma lähen täna koju.`
- Example context: `to go · minema, minna, lähen`

Verb note JSON schema:

```json
{
  "type": "verb",
  "id": "et-verbs-001",
  "order": 32,
  "forms": {
    "ma": "<Sup value>",
    "da": "<Inf value>",
    "present_sg1": "<IndPrSg1 value>"
  },
  "prompt": "Ma ___ täna koju. (minema)",
  "answer": "lähen — Ma lähen täna koju.",
  "meaning": "to go",
  "tags": [],
  "source": "<word_id>-<meaning_id>-<paradigm_id>.json"
}
```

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
- Keep API keys in environment variables. Never save keys in repository files.
- Load `~/.config/.credentials.sh` in the same shell as the API command.
- Do not print the credential file or its values. See `docs/ekilex.md` for the loading command.
- Use `estonian::<topic>` tags, such as `estonian::food`.
- Existing kitchen notes retain their IDs and tags.

## Word frequency

- `wordfreq/data/est_frequency_ranked.tsv` lists ranked Estonian words from [Estonian-Wordlist-Enriched-Ekilex](https://github.com/KristjanPikhof/Estonian-Wordlist-Enriched-Ekilex).
- The file uses tab-separated columns: `word`, `rank`, and `corpus_count`.
- Use this file to select high-frequency Estonian words when planning new cards.
- Verify selected words, meanings, and forms with Ekilex before creating notes.

## Create or edit notes

1. Search the inventory with `.venv/bin/python scripts/notes.py find "<word or English meaning>"`.
2. Read `docs/ekilex.md` for the API commands and response fields.
3. Check `EKILEX_API_KEY` without printing its value.
4. If the key is missing, load the credential file. Ask the user only if the key remains unavailable.
5. Search Ekilex and select an Estonian word ID.
6. Read the word details and select the intended meaning ID.
7. Prefer the `eki` dataset when it provides the required evidence.
8. Retrieve the paradigms and choose one that provides `SgN`, `SgG`, and `SgP`.
9. Record the plain `value` strings, not pronunciation markup from `displayForm`.
10. Check whether that word ID and meaning ID already exist in `sources/`.
11. Edit the existing note if the learning target already exists.
12. Otherwise, run `.venv/bin/python scripts/notes.py next <topic>`.
13. Use the suggested ID, order, filename, and tag.
14. Create a JSON note using the schema below.
15. Create `sources/<word_id>-<meaning_id>-<paradigm_id>.json`.
16. Keep source records for different meanings in separate files.
17. Save the image as `media/<note-id>.<extension>`.
18. Run `make validate`, `make check`, and `make build`.
19. Inspect `dist/preview.html`, including the image and the revealed answer.
20. Run `make preview-sync` before `make sync`.
21. Report the verified note count and any unresolved issues.

`notes.py next` suggests an identity but does not reserve it.
Do not run concurrent card-creation tasks in the same repository.
Never reuse an ID from a deleted note.

### Note schema

All fields are required. Put the note directly inside `cards/`.
The following is a schema example, not a verified vocabulary entry:

```json
{
  "id": "et-topic-001",
  "order": 21,
  "forms": {
    "nominative": "<SgN value>",
    "genitive": "<SgG value>",
    "partitive": "<SgP value>"
  },
  "context": "<short English meaning>",
  "image": "et-topic-001.svg",
  "tags": ["estonian::topic"],
  "source": "<word_id>-<meaning_id>-<paradigm_id>.json"
}
```

Use the next available global order, not the example's `21`.
IDs follow `et-<lowercase-topic>-<sequence>`. Use at least three digits.
Hyphenated topics are supported. IDs never change when a word moves between topics.

### Source schema

Use `sources/197146.json` as a working reference.
Record these fields for every new source:

- `word`, `word_id`, `meaning_id`, and `paradigm_id`.
- `forms`, matching the note's three forms exactly.
- `definition`, for the selected meaning.
- `api_url`, `paradigm_url`, and `image_url`.
- `checked_on`, with the verification date.

Legacy source filenames containing only a word ID remain valid.
Add optional proficiency levels and usage evidence only when the API supplies them.
Keep alternative paradigms separate from the selected forms.
An English translation may need verification outside the API.
Do not invent definitions, frequencies, translations, or audio URLs.

### Images

- EKI image URLs come from the selected meaning's `images` list.
- Run `.venv/bin/python scripts/fetch_media.py` to retrieve missing EKI images.
- The downloader supports SVG, JPEG, PNG, and WebP.
- For other image sources, save the file directly and record its URL and attribution.
- Inspect each image. A word can have images for several different meanings.
- Do not assume that a publicly accessible image has a redistribution license.

## Identity and history

- Never change an existing note's `id`.
- Keep model ID, deck ID, field order, and template order stable.
- Keep the legacy Question and Source fields empty. Do not remove these fields.
- Never delete and recreate existing notes.
- Keep existing card orders stable when adding new notes.
- Build exports with `python scripts/build.py`.
- Use `python scripts/sync.py` to preview Anki changes.
- Use `python scripts/sync.py --apply` to apply changes.
- Synchronize template and styling changes through AnkiConnect.
- Stop if Anki content conflicts with the last synchronized content.
- Stop if an existing Anki card is in a different deck. Use `python scripts/sync.py --apply --move-decks` only after verifying the intended deck.
- Preserve review history and tags that Anki users add.
- Do not remove notes from Anki when a source file disappears.
- Never delete `.state/anki.json` to bypass a conflict.
- Existing Anki notes outside this project's note type need an explicit migration task.
- Do not duplicate those notes automatically.

## Checks

- Run `python -m unittest discover -s tests -v`.
- Run `python scripts/build.py` after card or template changes.
- Inspect `dist/preview.html` after visual changes.
- Do not claim live synchronization works until Anki accepts it.
