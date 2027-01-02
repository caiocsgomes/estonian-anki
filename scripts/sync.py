"""Update Anki through AnkiConnect without recreating existing notes."""

import argparse
import base64
import json
import os
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

from build import build
from common import ROOT, MODEL_NAME, fields_for, load_notes

ENDPOINT = "http://127.0.0.1:8765"
STATE = Path(os.environ.get("ANKI_STATE_DIR", str(ROOT / ".state"))).expanduser() / "anki.json"


def api(action, **params):
    payload = {"action": action, "version": 6, "params": params}
    if os.environ.get("ANKICONNECT_KEY"):
        payload["key"] = os.environ["ANKICONNECT_KEY"]
    request = Request(ENDPOINT, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("error"):
        raise RuntimeError(f"{action}: {result['error']}")
    return result["result"]


def conflict(current, previous, desired):
    """Allow unchanged remote content or content already equal to the desired state."""
    return current != desired and current != previous


def inspect(notes, state, call=None):
    call = call or api
    operations = []
    for note in notes:
        desired = fields_for(note)
        ids = call("findNotes", query=f'"note:{MODEL_NAME}" StableID:{note["id"]}')
        if len(ids) > 1:
            raise RuntimeError(f'Duplicate Anki notes: {note["id"]}')
        if not ids:
            operations.append((note, None, desired))
            continue
        remote = call("notesInfo", notes=ids)[0]
        current = {name: field["value"] for name, field in remote["fields"].items()}
        if set(current) != set(desired):
            raise RuntimeError(f'Unexpected Anki fields: {note["id"]}')
        if conflict(current, state.get(note["id"]), desired):
            raise RuntimeError(
                f'Anki content conflict: {note["id"]}. Copy the intended edits into cards/ before retrying.'
            )
        operations.append((note, ids[0], desired))
    return operations


def sync_templates(call=None):
    """Update the existing template without changing its name or position."""
    call = call or api
    desired = {
        "Picture → Estonian": {
            "Front": (ROOT / "templates/front.html").read_text(),
            "Back": (ROOT / "templates/back.html").read_text(),
        }
    }
    current = call("modelTemplates", modelName=MODEL_NAME)
    if set(current) != set(desired):
        raise RuntimeError("Unexpected Anki templates. Keep the existing template names and order.")
    if current != desired:
        call("updateModelTemplates", model={"name": MODEL_NAME, "templates": desired})
    css = (ROOT / "templates/style.css").read_text()
    if call("modelStyling", modelName=MODEL_NAME)["css"] != css:
        call("updateModelStyling", model={"name": MODEL_NAME, "css": css})
    if (
        call("modelTemplates", modelName=MODEL_NAME) != desired
        or call("modelStyling", modelName=MODEL_NAME)["css"] != css
    ):
        raise RuntimeError("Anki template verification failed")


def save_state(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    temporary = STATE.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    temporary.replace(STATE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="Apply changes; otherwise only inspect")
    mode.add_argument(
        "--adopt-current", action="store_true",
        help="Save a local baseline only when Anki content matches the repository; does not change Anki",
    )
    args = parser.parse_args()
    notes = load_notes()
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    version = api("version")
    if version < 6:
        raise RuntimeError("AnkiConnect version 6 is required")
    operations = inspect(notes, {} if args.adopt_current else state)
    if args.adopt_current:
        existing = [(note, desired) for note, nid, desired in operations if nid is not None]
        for note, desired in existing:
            state[note["id"]] = desired
        save_state(state)
        print(f"Recorded {len(existing)} matching notes as the local baseline. Anki was not changed.")
        return
    for note, nid, desired in operations:
        print(f'{"Existing" if nid else "New"}: {note["id"]} — {note["forms"]["nominative"]}')
    if not args.apply:
        print("Preview only. --apply synchronizes note content, templates, and styling.")
        return
    build()
    for note, nid, desired in operations:
        if nid is None:
            # Package import preserves the same GUID used in manual imports.
            path = ROOT / "dist/sequence" / f'{note["order"]:02d}-{note["id"]}.apkg'
            api("importPackage", path=str(path))
            ids = api("findNotes", query=f'"note:{MODEL_NAME}" StableID:{note["id"]}')
            if len(ids) != 1:
                raise RuntimeError(f'Could not confirm imported note: {note["id"]}')
            nid = ids[0]
        else:
            # Recheck just before writing to detect edits since the inspection.
            remote = api("notesInfo", notes=[nid])[0]
            current = {k: v["value"] for k, v in remote["fields"].items()}
            if conflict(current, state.get(note["id"]), desired):
                raise RuntimeError(f'Anki changed during sync: {note["id"]}')
            if current != desired:
                api("updateNoteFields", note={"id": nid, "fields": desired})
        media = ROOT / "media" / note["image"]
        stored = api(
            "storeMediaFile",
            filename=note["image"],
            data=base64.b64encode(media.read_bytes()).decode("ascii"),
        )
        if stored != note["image"]:
            raise RuntimeError(f'Unexpected media filename: {stored}')
        api("addTags", notes=[nid], tags=" ".join(note["tags"]))
        remote = api("notesInfo", notes=[nid])[0]
        actual = {k: v["value"] for k, v in remote["fields"].items()}
        if actual != desired:
            raise RuntimeError(f'Anki verification failed: {note["id"]}')
        state[note["id"]] = desired
        save_state(state)
    sync_templates()
    print(f"Verified {len(operations)} notes and their templates in Anki. Review scheduling was not changed.")


if __name__ == "__main__":
    try:
        main()
    except (URLError, RuntimeError, ValueError) as error:
        raise SystemExit(f"{error}\nOpen Anki Desktop with AnkiConnect installed, then retry.")
