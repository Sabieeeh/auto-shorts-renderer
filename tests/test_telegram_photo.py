import os
import tempfile
import unittest
from unittest.mock import patch

from telegram_helper import send_photo


class TelegramPhotoTests(unittest.TestCase):
    def test_sends_photo_as_multipart_with_caption(self):
        requests = []

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                pass

            def read(self):
                return b'{"ok": true}'

        def fake_urlopen(request, timeout):
            requests.append((request, timeout))
            return FakeResponse()

        with tempfile.NamedTemporaryFile(suffix=".png") as image_file:
            image_file.write(b"png image data")
            image_file.flush()
            with (
                patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "test-token"}),
                patch("telegram_helper.urllib.request.urlopen", side_effect=fake_urlopen),
            ):
                sent = send_photo(
                    "1234", image_file.name, "<b>News</b>\nhttps://news.example/article"
                )

        self.assertTrue(sent)
        request, timeout = requests[0]
        self.assertEqual(request.full_url, "https://api.telegram.org/bottest-token/sendPhoto")
        self.assertEqual(timeout, 60)
        self.assertIn(b'name="photo"', request.data)
        self.assertIn(b"png image data", request.data)
        self.assertIn(b"<b>News</b>", request.data)


if __name__ == "__main__":
    unittest.main()
