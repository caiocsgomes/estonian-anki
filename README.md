# Estonian Anki

An Estonian vocabulary deck managed as code.
Add and refine cards across topics with AI agents.
Start new agent sessions with `AGENTS.md`.
The parent deck is `Languages::Eesti`, with subdecks `Languages::Eesti::Nouns` and `Languages::Eesti::Verbs`.
For nouns and adjectives, the front shows only a picture.
Their backs show three singular forms: nominative, genitive, and partitive.
The forms appear on one comma-separated line.
The English meaning appears below the forms.
For verbs, the front shows a sentence with a blank and an infinitive hint.
When you reveal the answer, the prompt stays visible.
The answer shows the missing verb form, with the English meaning and principal parts in Context.
Answers use a 24px font. English meanings use a 16px font.
Source links remain in the repository and do not appear on cards.

## Start here

Use Python 3.11 or later.
Run these commands from the repository root:

```sh
make setup
make validate
make check
make build
```

The repository includes the card data and pictures.
Building requires neither an Ekilex API key nor a running Anki instance.

## Import the cards

Open the first numbered package in `dist/sequence/` with Anki Desktop.
Preview the card in Anki's browser.
Import the next numbered package when ready.

To import all cards, open `dist/estonian.apkg`.
Both methods use the same note identities.
Keep the imported note type and allow existing notes to update.
Do not select an import option that creates duplicates.

`dist/preview.html` provides a browser preview.
Anki's deck settings control study order.
The package numbers control which card you import next.

## Build without Make

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/build.py
.venv/bin/python -m unittest discover -s tests -v
```

To restore missing pictures, run `.venv/bin/python scripts/fetch_media.py`.

## Update Anki directly

Install [AnkiConnect](https://ankiweb.net/shared/info/2055492159) in Anki Desktop.
Its add-on code is `2055492159`.
Restart Anki and keep it open.

On a fresh clone, run `make adopt-current` before editing existing notes.
This saves a local baseline only when Anki matches the repository.
It does not change Anki.

Preview the changes:

```sh
.venv/bin/python scripts/sync.py
```

Apply the changes:

```sh
.venv/bin/python scripts/sync.py --apply
```

The script connects to `http://127.0.0.1:8765`.
Set `ANKICONNECT_KEY` if your AnkiConnect configuration requires a key.
AnkiConnect operates through Anki Desktop, not directly through AnkiWeb or the mobile apps.
Use Anki's normal synchronization to send changes to other devices.

The script updates existing notes in place.
New notes use package imports with stable GUIDs.
This keeps manual imports and direct updates compatible.
The script adds tags without removing your tags.
It does not delete notes or change review scheduling.

The script records synchronized content in `.state/anki.json`.
It stops when Anki content differs from both that record and the repository.
Resolve such conflicts by editing the JSON note before retrying.
Keep `.state/` on the computer that runs synchronization.
Set `ANKI_STATE_DIR` to use an existing state directory from another worktree.
Use that state directory only with the same Anki collection.
Manual package imports use Anki's own update rules instead of this conflict check.

## Files

| Path | Purpose |
|---|---|
| `AGENTS.md` | Rules for AI agents |
| `cards/` | Editable JSON notes with stable IDs |
| `templates/` | Front, back, and styling |
| `sources/` | Dictionary references and meaning evidence |
| `docs/ekilex.md` | API commands, available data, and limitations |
| `wordfreq/data/est_frequency_ranked.tsv` | Ranked Estonian word frequencies |
| `media/` | Pictures embedded in the packages |
| `scripts/` | Validation, download, build, and synchronization |
| `tests/` | Package and update checks |
| `dist/` | Generated import packages and preview |
| `Makefile` | Setup, checks, builds, and synchronization commands |

Git tracks the card data, source evidence, frequency data, pictures, templates, scripts, and tests.
Git ignores `.venv/`, `dist/`, `.state/`, and `.env` files.
Rebuild `dist/` after cloning the repository.

Keep note IDs, model IDs, field order, and template order unchanged.
Changing an answer does not require a new ID.
Use a new ID for a different learning target.
The synchronization script updates note content, templates, and styling.
It preserves the existing template name and position.
The legacy Question and Source fields stay empty to preserve the note schema.

## Add vocabulary with an agent

Ask the agent to read `AGENTS.md`, then specify the topic and number of cards.
The guide covers lookup, evidence, identities, validation, previews, and synchronization.
The agent needs `EKILEX_API_KEY` to verify new vocabulary.
On this computer, load it from `~/.config/.credentials.sh` as described in `docs/ekilex.md`.

```sh
.venv/bin/python scripts/notes.py list
.venv/bin/python scripts/notes.py find "spoon"
.venv/bin/python scripts/notes.py next food
.venv/bin/python scripts/ekilex.py search "lusikas"
```

The repository supports two card formats under `Languages::Eesti` (which holds no direct cards):
- Pictured nouns and adjectives (`Estonian Q-A-Context`) in `Languages::Eesti::Nouns`, with three singular case forms and `estonian::<topic>` tags.
- Verb sentences (`Estonian Verb Sentence`) in `Languages::Eesti::Verbs`, with a fill-in-the-blank sentence, `-ma` hint, principal parts, and no topic tags.

Other card types need a separately agreed format.
The agent must ask before introducing another format.
The build and tests support additional topics and card counts.

## Sources

The initial vocabulary, meanings, and singular forms were checked through the Ekilex API.
Source files record the selected word and meaning IDs.
They also record the selected paradigm ID and all three singular forms.
English meanings are editorial translations of those meanings.
The images come from EKI Sõnaveeb URLs returned by Ekilex.
Source links remain in `sources/`.
Image rights remain with their respective owners; this repository does not assign an image license.

Ekilex requests use the `ekilex-api-key` header.
No API key is needed to build these checked-in notes.
Keep any future API key in `EKILEX_API_KEY`, outside Git.

Word frequencies in `wordfreq/data/est_frequency_ranked.tsv` come from [Estonian-Wordlist-Enriched-Ekilex](https://github.com/KristjanPikhof/Estonian-Wordlist-Enriched-Ekilex).
