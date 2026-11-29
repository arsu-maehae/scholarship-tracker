"""Offline tests for text normalisation and the content hash. Fixtures are fictional.

Run from backend: python -m unittest discover -s tests -p "test_pipeline*.py" -v
"""
from pathlib import Path
import unittest

from pipeline.text import content_hash, visible_text

PAGE = (Path(__file__).parent / "fixtures" / "award_page.html").read_bytes()

EXPECTED = """[TEST] Quokka Award
This fictional award exists only for tests. Deadline: 12 January 2030.
Plain div text about who may apply.
Transcript
Two reference letters
One must be academic
Funding table
Item | Amount
Monthly allowance | EUR 1,000
Travel | | Not covered
Language requirement
IELTS 6.5 or equivalent.
Duration
Two years
Text inside a wrapping form is still content.
Show eligibility"""


def digest(html, charset=None):
    return content_hash(visible_text(html, charset))


class NormalisationTests(unittest.TestCase):
    def test_saved_page_keeps_content_and_drops_noise(self):
        # The empty cell keeps its column, so "Not covered" is not read as the amount.
        self.assertEqual(visible_text(PAGE), EXPECTED)

    def test_hash_ignores_markup_scripts_tracking_and_whitespace(self):
        changed = PAGE
        for old, new in ((b"abc-123", b"zzz-999"), (b"color: red", b"color: blue"), (b"8f3a", b"1b2c"),
                         (b"id=999", b"id=1000"), (b"4,512 visitors", b"4,513 visitors"),
                         (b"Home menu link", b"New menu"), (b"    <h1>", b"\n\n\t\t<h1  class='x' data-v='2'>"),
                         (b"fictional award", b"fictional\n      award"), (b"Two years", "Two ye­ars".encode())):
            self.assertIn(old, changed)
            changed = changed.replace(old, new)
        self.assertNotEqual(changed, PAGE)
        self.assertEqual(digest(changed), digest(PAGE))

    def test_hash_sees_real_changes(self):
        for old, new in ((b"12&nbsp;January", b"19&nbsp;January"), (b"EUR 1,000", b"EUR 900"),
                         (b"<li>Transcript</li>", b"")):
            with self.subTest(old=old):
                self.assertNotEqual(digest(PAGE.replace(old, new)), digest(PAGE))

    def test_every_article_long_block_and_late_block_is_kept(self):
        long = "word " * 1000
        blocks = "".join(f"<p>line {i}</p>" for i in range(400))
        text = visible_text(f"<body><article>First</article><article>Second</article><p>{long}</p>{blocks}</body>")
        for expected in ("First", "Second", long.strip(), "line 399"):
            self.assertIn(expected, text)

    def test_main_is_preferred_only_when_it_is_the_single_one_with_text(self):
        self.assertEqual(visible_text("<body><p>Banner</p><main>Real</main></body>"), "Real")
        self.assertEqual(visible_text("<body><p>Outside</p><main> </main></body>"), "Outside")
        self.assertEqual(visible_text("<body><main>One</main><main>Two</main></body>"), "One\nTwo")

    def test_omitted_closing_tags_lose_nothing(self):
        for html in ("<html><head><title>t</title><body><p>Content</p></body></html>",
                     "<html><head><meta charset=utf-8><title>t</title><p>Content</p>"):
            with self.subTest(html=html):
                self.assertEqual(visible_text(html), "Content")
        self.assertEqual(visible_text("<table><tr><td>a<td>b<tr><td>c<td>d</table>"), "a | b\nc | d")
        # Whitespace between cells does not change the line, so it cannot change the hash.
        self.assertEqual(visible_text("<table><tr>\n <td>a</td>\n <td></td>\n <td>c</td></tr></table>"),
                         visible_text("<table><tr><td>a</td><td></td><td>c</td></tr></table>"))

    def test_unclosed_nav_does_not_swallow_the_page(self):
        self.assertIn("Content", visible_text("<body><nav>Menu<main><p>Content</p></main></body>"))

    def test_page_charset_without_a_header(self):
        html = '<meta charset="tis-620"><body><p>ทุนการศึกษา</p></body>'.encode("tis-620")
        self.assertEqual(visible_text(html), "ทุนการศึกษา")
        self.assertEqual(visible_text("<p>ทุน</p>".encode(), "utf-8"), "ทุน")

    def test_deep_nesting_and_empty_pages(self):
        self.assertEqual(visible_text("<div>" * 3000 + "deep" + "</div>" * 3000), "deep")
        self.assertEqual(visible_text(b"<body><div id='app'></div><script>render()</script></body>"), "")

    def test_hash_is_sha256_hex(self):
        self.assertEqual(content_hash("abc"), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")


if __name__ == "__main__":
    unittest.main()
