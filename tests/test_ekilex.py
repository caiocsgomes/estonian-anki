import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from ekilex import APIError, Ekilex, NoRedirect, summarize_paradigms, summarize_word


class EkilexTests(unittest.TestCase):
    def test_key_is_required_and_sent_only_in_the_header(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(APIError, "EKILEX_API_KEY"):
                Ekilex()
        opener = Mock()
        opener.open.return_value = io.BytesIO(b'{"words":[]}')
        self.assertEqual(Ekilex(key="test-key", opener=opener).get("/api/word/search/test"), {"words": []})
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://ekilex.ee/api/word/search/test")
        self.assertEqual(dict((k.lower(), v) for k, v in request.header_items())["ekilex-api-key"], "test-key")
        self.assertIsNone(request.data)
        self.assertNotIn("test-key", request.full_url)

    def test_errors_and_redirects_do_not_leak_the_key(self):
        opener = Mock()
        opener.open.side_effect = HTTPError("https://ekilex.ee/api/test", 403, "test-key", {}, None)
        with self.assertRaises(APIError) as caught:
            Ekilex(key="test-key", opener=opener).get("/api/test")
        self.assertIn("403", str(caught.exception))
        self.assertNotIn("test-key", str(caught.exception))
        with self.assertRaises(APIError):
            NoRedirect().redirect_request(None, None, 302, "", {}, "https://another-host.example")

    def test_paradigm_response_preserves_plain_forms_and_audio_references(self):
        raw = [{
            "id": 123, "paradigmForms": [
                {"morphCode": "SgN", "value": "lusikas", "displayForm": "different markup",
                 "morphExists": True, "audioFile": "example.mp3"},
                {"morphCode": "SgG", "value": "lusika", "morphExists": True},
                {"morphCode": "SgP", "value": "lusikat", "morphExists": True},
                {"morphCode": "PlG", "value": "-", "morphExists": False},
                {"morphCode": "PlP", "value": "uncertain", "morphExists": True, "questionable": True},
            ],
        }]
        result = summarize_paradigms(raw)[0]
        self.assertEqual(result["paradigm_id"], 123)
        self.assertEqual([f["value"] for f in result["forms"]], ["lusikas", "lusika", "lusikat"])
        self.assertEqual(result["forms"][0]["audio_file"], "example.mp3")

    def test_missing_frequency_is_null_and_meanings_remain_separate(self):
        data = {"lexemes": [
            {"lexemeWord": {"wordId": 1, "wordValue": "example"},
             "meaningId": meaning_id, "datasetCode": "eki",
             "lexemeProficiencyLevelCode": level,
             "meaning": {"definitions": [{"public": True, "lang": "est", "value": "definition"}]},
             "usages": [{"public": True, "lang": "est", "value": "example", "translations": None}]}
            for meaning_id, level in [(10, "A1"), (20, "B2")]
        ]}
        result = summarize_word(data)
        self.assertEqual([r["meaning_id"] for r in result], [10, 20])
        self.assertEqual([r["proficiency_level"] for r in result], ["A1", "B2"])
        self.assertTrue(all(r["word_frequency"] is None for r in result))
        self.assertNotIn("rank", json.dumps(result))


if __name__ == "__main__":
    unittest.main()
