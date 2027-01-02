"""Read Ekilex data with the API key supplied through EKILEX_API_KEY."""

import argparse
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE_URL = "https://ekilex.ee"


class APIError(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, url):
        raise APIError("Ekilex redirected the request. Check the API URL before retrying.")


class Ekilex:
    def __init__(self, key=None, opener=None):
        self.key = key if key is not None else os.environ.get("EKILEX_API_KEY")
        if not self.key:
            raise APIError("Set EKILEX_API_KEY in the agent's environment. The script does not read .env files.")
        self.opener = opener or build_opener(NoRedirect())

    def get(self, path):
        if not path.startswith("/api/"):
            raise APIError("Only Ekilex API paths are supported")
        request = Request(BASE_URL + path, headers={
            "ekilex-api-key": self.key,
            "Accept": "application/json",
            "User-Agent": "EstonianAnki/0.1",
        })
        try:
            with self.opener.open(request, timeout=30) as response:
                return json.load(response)
        except HTTPError as error:
            error.close()
            raise APIError(f"Ekilex returned HTTP {error.code}. Check the key and requested record.") from None
        except URLError:
            raise APIError("Could not reach Ekilex. Check the network and retry.") from None
        except ValueError:
            raise APIError("Ekilex did not return valid JSON.") from None


def summarize_word(data):
    """Keep useful evidence without the API's editing metadata."""
    result = []
    for lexeme in data.get("lexemes", []):
        word = lexeme.get("lexemeWord") or {}
        meaning = lexeme.get("meaning") or {}
        result.append({
            "word_id": word.get("wordId") or lexeme.get("wordId"),
            "word": word.get("wordValue"),
            "meaning_id": lexeme.get("meaningId"),
            "dataset": lexeme.get("datasetCode"),
            "part_of_speech": lexeme.get("pos"),
            "proficiency_level": lexeme.get("lexemeProficiencyLevelCode"),
            "word_frequency": word.get("wordFrequency"),
            "definitions": [
                {"language": d.get("lang"), "value": d.get("value")}
                for d in meaning.get("definitions") or [] if d.get("public")
            ],
            "images": [image.get("url") for image in meaning.get("images") or []],
            "examples": [
                {"text": u.get("value"), "language": u.get("lang"),
                 "translations": [{"text": t.get("value"), "language": t.get("lang")}
                                  for t in u.get("translations") or []]}
                for u in lexeme.get("usages") or [] if u.get("public")
            ],
            "registers": lexeme.get("registers"),
            "regions": lexeme.get("regions"),
            "governments": lexeme.get("governments"),
            "has_collocations": bool(lexeme.get("primaryCollocations") or lexeme.get("secondaryCollocations")),
        })
    return result


def summarize_paradigms(data):
    # This endpoint uses paradigmForms, not the forms property in word details.
    return [{
        "paradigm_id": paradigm["id"],
        "inflection_type": paradigm.get("inflectionType"),
        "forms": [{
            "morph_code": form["morphCode"], "value": form["value"],
            "audio_file": form.get("audioFile"),
        } for form in paradigm["paradigmForms"]
            if form.get("morphExists") and not form.get("questionable")],
    } for paradigm in data]


def positive_id(value):
    result = int(value)
    if result < 1:
        raise argparse.ArgumentTypeError("Use a positive ID")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", action="store_true", help="Print the unabridged API response")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("search", "form"):
        commands.add_parser(name).add_argument("text")
    for name in ("word", "paradigms"):
        commands.add_parser(name).add_argument("word_id", type=positive_id)
    commands.add_parser("corpora")
    args = parser.parse_args()
    if args.command == "search":
        path = "/api/word/search/" + quote(args.text, safe="")
    elif args.command == "form":
        path = "/api/form/search/" + quote(args.text, safe="")
    elif args.command == "word":
        path = f"/api/word/details/{args.word_id}"
    elif args.command == "paradigms":
        path = f"/api/paradigm/details/{args.word_id}"
    else:
        path = "/api/freq_corp/search"
    result = Ekilex().get(path)
    if not args.raw:
        if args.command == "word":
            result = summarize_word(result)
        elif args.command == "paradigms":
            result = summarize_paradigms(result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except APIError as error:
        raise SystemExit(str(error))
