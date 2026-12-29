"""Exercise the data cache without making network requests."""
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import common


def response(payload, length=None):
    stream = io.BytesIO(payload)
    stream.headers = {} if length is None else {"Content-Length": str(length)}
    return stream


class DownloadTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name)
        for obj, attr, value in [(common, "DATA", self.data), (common.time, "sleep", lambda _: None)]:
            override = patch.object(obj, attr, value)
            override.start()
            self.addCleanup(override.stop)

    def test_interruption_then_retry_and_reuse(self):
        url = "https://example.org/states.json"
        replies = [TimeoutError(), response(b'{}', 20), response(b'{"features": []}')]
        with patch("urllib.request.urlopen", side_effect=replies) as get:
            for _ in range(2):
                with self.assertRaisesRegex(OSError, "states.json"):
                    common.fetch("states.json", url)
                self.assertEqual(list(self.data.iterdir()), [])
            self.assertEqual(common.fetch("states.json", url).read_bytes(), b'{"features": []}')
            self.assertEqual(common.fetch("states.json", url), self.data / "states.json")
            self.assertEqual(get.call_count, 3)

    def test_error_page_is_never_cached(self):
        for name in ("traffic.xlsx", "crashes.zip", "states.json"):
            with self.subTest(name=name), patch("urllib.request.urlopen", return_value=response(b"<html>Error</html>")):
                with self.assertRaises(OSError):
                    common.fetch(name, "https://example.org/" + name)
                self.assertEqual(list(self.data.iterdir()), [])
