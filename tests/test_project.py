import os
import tempfile
import unittest
from pathlib import Path

from blog_reader import normalize_blog_url
from comments import generate_comment
from media import create_scene_image, create_srt, split_scenes


class DesktopStudioTests(unittest.TestCase):
    def test_normalize_blog_url(self):
        self.assertEqual(normalize_blog_url("ai-ml-honeyvig.blogspot.com"), "https://ai-ml-honeyvig.blogspot.com/")

    def test_split_scenes_preserves_order(self):
        parts = split_scenes("First point. Second point.\n\nThird point.", max_chars=35)
        joined = " ".join(parts)
        self.assertLess(joined.index("First"), joined.index("Second"))
        self.assertLess(joined.index("Second"), joined.index("Third"))

    def test_comment_includes_supplied_context(self):
        comment = generate_comment("AI Agents for Developers", "A post about AI agents and APIs.", "Please mention practical examples.", "Thoughtful")
        self.assertIn("practical examples", comment.lower())
        self.assertTrue(len(comment) > 50)

    def test_srt_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "captions.srt"
            create_srt(["First caption", "Second caption"], 10, str(path))
            output = path.read_text(encoding="utf-8-sig")
            self.assertIn("00:00:00,000 --> 00:00:05,000", output)
            self.assertIn("Second caption", output)

    def test_scene_card_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scene.png"
            create_scene_image("Test article", "This is a sample generated scene card for the desktop studio.", 1, 1, str(path), include_image=False)
            self.assertTrue(path.exists())
            from PIL import Image
            with Image.open(path) as image:
                self.assertEqual(image.size, (1280, 720))


if __name__ == "__main__":
    unittest.main()
