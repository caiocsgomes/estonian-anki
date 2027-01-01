"""Download the images identified in the source records."""

import json
from urllib.request import Request, urlopen

from common import ROOT


def main():
    for path in sorted((ROOT / "cards").glob("*.json")):
        note = json.loads(path.read_text())
        target = ROOT / "media" / note["image"]
        if target.exists():
            continue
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
        elif not data.startswith(b"\xff\xd8"):
            raise ValueError(f"Expected JPEG: {url}")
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(data)
        print(f"Downloaded {target.name}")


if __name__ == "__main__":
    main()
