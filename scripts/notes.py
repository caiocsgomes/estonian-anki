"""Inspect notes, validate the deck, and allocate the next unused identity."""

import argparse
import json
import re

from common import ROOT, TOPIC_PATTERN, load_notes


def next_identity(notes, topic):
    if not re.fullmatch(TOPIC_PATTERN, topic):
        raise ValueError("Use lowercase letters and hyphens for the topic, such as food or public-transport")
    prefix = f"et-{topic}-"
    numbers = [
        int(note["id"][len(prefix):])
        for note in notes
        if note["id"].startswith(prefix) and note["id"][len(prefix):].isdigit()
    ]
    identity = f"{prefix}{max(numbers, default=0) + 1:03d}"
    order = max((note["order"] for note in notes), default=0) + 1
    return {
        "id": identity,
        "order": order,
        "card_file": f"cards/{order:04d}-{identity}.json",
        "image_basename": identity,
        "tag": f"estonian::{topic}",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="Validate every note and source")
    commands.add_parser("list", help="List all existing words and identities")
    find = commands.add_parser("find", help="Find matching forms or English meanings")
    find.add_argument("text")
    next_command = commands.add_parser("next", help="Suggest an unused ID and order; creates no files")
    next_command.add_argument("topic")
    args = parser.parse_args()
    notes = load_notes()
    if args.command == "check":
        print(f"Validated {len(notes)} notes and their sources.")
        return
    if args.command == "next":
        result = next_identity(notes, args.topic)
    else:
        result = []
        for note in notes:
            context = note.get("context") or note.get("meaning", "")
            text = " ".join([*note["forms"].values(), context, note.get("prompt", "")])
            if args.command == "find" and args.text.casefold() not in text.casefold():
                continue
            source = json.loads((ROOT / "sources" / note["source"]).read_text())
            result.append({
                "id": note["id"], "order": note["order"], "forms": note["forms"],
                "context": context, "word_id": source["word_id"],
                "meaning_id": source["meaning_id"], "source": note["source"],
            })
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as error:
        raise SystemExit(str(error))
