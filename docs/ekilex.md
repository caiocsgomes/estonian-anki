# Ekilex API for card creation

Use the API to verify vocabulary and collect evidence.
The API is a REST service, not an MCP server.
Its documentation is at <https://ekilex.ee/swagger-ui/index.html>.

## Credentials

The helper reads `EKILEX_API_KEY` from its environment.
The local credential file is `~/.config/.credentials.sh`.
Load it and run the API command in the same shell:

```sh
set +x
set -a
source "$HOME/.config/.credentials.sh"
set +a
.venv/bin/python scripts/ekilex.py search "lusikas"
```

`set -a` exports assignments from the credential file.
Separate tool calls might not share environment variables.
Do not display the credential file or its values.
On another computer, the user must provide the key through that computer's environment.
The helper sends it in the `ekilex-api-key` header.
It does not read `.env` files.
Do not paste a key into commands, repository files, commits, or chat output.
Never forward this key to image hosts.

The existing deck builds without a key.
New API lookups require a key.

## Commands

Run these commands from the repository root after `make setup`.
These commands only read the API. They do not create or change cards.

```sh
.venv/bin/python scripts/ekilex.py search "lusikas"
.venv/bin/python scripts/ekilex.py word 197146
.venv/bin/python scripts/ekilex.py paradigms 197146
.venv/bin/python scripts/ekilex.py form "lusikat"
.venv/bin/python scripts/ekilex.py corpora
```

Use `--raw` before the command to inspect all API fields:

```sh
.venv/bin/python scripts/ekilex.py --raw word 197146
```

## Choose the word and meaning

`search` calls `/api/word/search/{word}`.
Check the `lang` value: Estonian is `est`.
Similar spellings can have different word IDs.

`word` calls `/api/word/details/{wordId}`.
The helper lists each lexeme with its dataset and meaning ID.
Prefer the `eki` dataset when it provides the required evidence.
Select the meaning that matches the intended card.
For example, a cooking pot and a flowerpot are different learning targets.

The inventory uses `(word_id, meaning_id)` to detect duplicate learning targets.
Two different meanings can share a word ID.
Store their evidence in separate source files.

## Choose the forms

`paradigms` calls `/api/paradigm/details/{wordId}`.
Select one paradigm and record its `paradigm_id`.
Use these singular forms in this order:

| API morph code | Card form |
|---|---|
| `SgN` | Nominative |
| `SgG` | Genitive |
| `SgP` | Partitive |

Use each form's plain `value`.
Do not use `displayForm`, which can contain pronunciation markers.
Do not mix forms from different paradigms.

The raw endpoint returns `paradigmForms`.
This differs from the `forms` property nested in word details.
The helper excludes missing or questionable forms.
If a required form is absent, investigate before creating the card.

`form` calls `/api/form/search/{formValue}`.
Use it to identify a word from an inflected form encountered while reading.

## Useful evidence

| Data | Possible use |
|---|---|
| Definitions and meaning IDs | Disambiguate words and avoid duplicate targets |
| Singular and plural forms | Verify inflections and later grammar cards |
| Proficiency levels | Choose vocabulary suitable for the learner |
| Usage examples | Add concise context or design a future sentence template |
| Collocations | Identify natural word combinations |
| Governments and grammar notes | Check required cases and constructions |
| Register and region labels | Identify formal, colloquial, or regional vocabulary |
| Images | Build picture prompts |
| Audio references | Investigate pronunciation support |

Availability varies by entry and dataset.
Examples and translations can be absent.
The helper reports whether collocations exist; use `--raw word` to inspect them.
The current card template does not display audio or sentence exercises.
An `audio_file` value can be only a filename.
Verify the serving URL before adding audio; do not guess it.

## Frequency and learning level

The API schema includes `wordFrequency`, `formFrequency`, and `morphFrequency`.
These fields can be absent or null.
Do not interpret missing data as zero frequency.
Do not infer a numeric rank from an undocumented string.

`corpora` returns corpus metadata, not a ranked vocabulary list.
The checked response listed `enc17`, dated 2017, with `public: false`.
That metadata does not establish access to a complete frequency dataset.
The checked `lusikas` entry supplied no usable frequency value.

The same entry supplied proficiency level `A1`.
Use proficiency levels and the user's topics to select cards when frequency is unavailable.
Proficiency belongs to a lexeme and can differ between meanings.
Keep these values in source evidence unless the user asks to display them.

## Fresh chats and clones

Another chat can use the same local checkout, environment, and Anki profile.
Another computer needs its own API credentials and AnkiConnect access.
AnkiConnect listens locally at `http://127.0.0.1:8765`.
It does not provide direct access to AnkiWeb.

Before editing existing notes on a fresh clone, run `make adopt-current`.
It records a local baseline only when Anki matches the repository.
It does not overwrite differing Anki content.
For an existing checkout, retain its `.state/` directory.
Set `ANKI_STATE_DIR` to share that directory between worktrees for the same collection.
