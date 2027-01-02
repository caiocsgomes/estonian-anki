"""Download the images identified in the source records."""

import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

from common import ROOT


def main():
    for path in sorted((ROOT / "cards").glob("*.json")):
        note = json.loads(path.read_text())
        if not note.get("image"):
            continue
        if Path(note["image"]).name != note["image"]:
            raise ValueError(f"Image must be a filename: {path}")
        target = ROOT / "media" / note["image"]
        if target.exists():
            continue
        if not re.fullmatch(r"[0-9]+(?:-[0-9]+){0,2}\.json", note["source"]):
            raise ValueError(f"Invalid source filename: {path}")
        source = json.loads((ROOT / "sources" / note["source"]).read_text())
        url = source["image_url"]
        if not url.startswith("https://sonaveeb.ee/files/images/"):
            raise ValueError(f"Unexpected image host: {url}")
        with urlopen(Request(url, headers={"User-Agent": "EstonianAnki/0.1"}), timeout=30) as response:
            data = response.read()
        if target.suffix == ".svg":
            from xml.etree import ElementTree
            element = ElementTree.fromstring(data)
            if element.tag != "{http://www.w3.org/2000/svg}svg":
                raise ValueError(f"Expected SVG: {url}")
        elif target.suffix.lower() in (".jpg", ".jpeg") and data.startswith(b"\xff\xd8"):
            pass
        elif target.suffix.lower() == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n"):
            pass
        elif target.suffix.lower() == ".webp" and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            pass
        else:
            raise ValueError(f"Unsupported image or mismatched file extension: {url}")
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(data)
        print(f"Downloaded {target.name}")


if __name__ == "__main__":
    main()
