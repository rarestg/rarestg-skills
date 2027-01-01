import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch
from zipfile import ZipFile

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import capture  # noqa: E402
from check import check  # noqa: E402


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.transcript = self.root / "Transcript.md"
        self.log = io.StringIO()
        self.enterContext(redirect_stdout(self.log))

    def test_mixed_turns_link_real_files_and_keep_revisions(self):
        image = io.BytesIO()
        Image.new("RGB", (2, 2)).save(image, format="PNG")
        name = "demo #1.html"
        draft = {
            "prompt": "Draw this",
            "html": "<p>Open <code>demo</code></p>",
            "images": [(True, "Before"), (False, "After")],
            "files": [name],
        }
        js = Mock(return_value=draft)

        def file_download(js, filename, folder):
            (folder / filename).write_text(folder.name)
            return True

        with (
            patch.object(capture, "read_image", return_value=(image.getvalue(), "png")),
            patch.object(capture, "download", side_effect=file_download),
        ):
            self.assertFalse(capture.save_turn(js, self.root, 1, True))
            draft.update(prompt="Revise it", images=[])
            self.assertFalse(capture.save_turn(js, self.root, 2, True))
        text = self.transcript.read_text()
        self.assertIn("Open `demo`", text)
        self.assertIn("![Before](Turn-01/01-upload.png)", text)
        self.assertIn("![After](Turn-01/02-response.png)", text)
        for turn in ("Turn-01", "Turn-02"):
            self.assertEqual((self.root / turn / name).read_text(), turn)
        check(self.root)

    def test_existing_and_in_progress_downloads_are_left_alone(self):
        downloads = self.root / "Downloads"
        downloads.mkdir()
        js = Mock()
        with patch.object(Path, "home", return_value=self.root):
            for filename in ("demo.html.crdownload", "demo.html"):
                path = downloads / filename
                path.write_text("existing")
                self.assertFalse(capture.download(js, "demo.html", self.root))
                self.assertEqual(path.read_text(), "existing")
            self.assertFalse(capture.download(js, "../demo.html", self.root))
        js.assert_not_called()

    def test_zip_review_flags_unlinked_and_changed_files(self):
        (self.root / "demo.html").write_text("version 2")
        (self.root / "notes.md").write_text("notes")
        with ZipFile(self.root / "bundle.zip", "w") as z:
            z.writestr("demo.html", "version 1")
            z.writestr("docs/notes.md", "notes")
            z.writestr("docs/extra.md", "more")
        self.transcript.write_text("[Demo](demo.html) [Notes](notes.md) [Bundle](bundle.zip)")
        check(self.root)
        self.assertIn("demo.html", self.log.getvalue())
        self.assertIn("docs/extra.md", self.log.getvalue())
        self.assertNotIn("docs/notes.md", self.log.getvalue())

    def test_checker_reports_defects_without_echoing_download_urls(self):
        self.transcript.write_text(
            "| Item | File |\n|---|---|\n| Asset | ![Missing](gone.png) |\n\n"
            "[Draft](sandbox:/draft.html) ![Photo](https://example.org/a?sig=sample-signature)\n\n"
            "[Bundle](bad.zip) ![Broken](bad.png)"
        )
        for name in ("bad.png", "bad.zip", "stray.md"):
            (self.root / name).write_text("invalid")
        with self.assertRaises(SystemExit) as failure:
            check(self.root)
        errors = str(failure.exception)
        for item in ("gone.png", "bad.png", "bad.zip", "stray.md"):
            self.assertIn(item, errors)
        self.assertEqual(errors.count("Nonportable link"), 2)
        self.assertNotIn("sample-signature", errors)
