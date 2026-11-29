"""Turn a page's HTML into the visible text that is stored, hashed and compared.

Written instead of porting html_blocks(), which kept only certain tags and so lost
text in plain divs, later articles, long blocks and anything past 300 blocks.
Here everything visible is kept, one line per block, table cells joined with " | ".
"""
import hashlib
import unicodedata

from bs4 import BeautifulSoup
from bs4.element import CData, NavigableString, Tag

# Never visible text, or form controls such as long country lists. <head> itself is
# not listed: when </head> is omitted, html.parser nests the whole page inside it.
INVISIBLE = ["title", "script", "style", "noscript", "template", "svg", "iframe", "select", "textarea", "datalist"]
# Site furniture around the content.
FURNITURE = ["nav", "footer", '[role="navigation"]']
BLOCKS = frozenset(
    "address article aside blockquote body br caption center dd details dialog div dl dt fieldset "
    "figcaption figure form h1 h2 h3 h4 h5 h6 header hr html legend li main menu ol p pre section "
    "summary table tbody tfoot thead tr ul".split())
CELLS = ("td", "th")
# Characters that change nothing a reader sees.
IGNORED = dict.fromkeys(map(ord, "\x00­​⁠﻿"))
_END_OF_BLOCK = object()


def visible_text(html, charset=None):
    """html is bytes (preferred, so the page's own charset is honoured) or str."""
    if isinstance(html, bytes):
        soup = BeautifulSoup(html, "html.parser", from_encoding=charset)
    else:
        soup = BeautifulSoup(html, "html.parser")
    for element in soup(INVISIBLE):
        element.extract()
    for element in soup.select(", ".join(FURNITURE)):
        # Broken markup can leave the whole page inside a <nav>; keep it then.
        if element.find("main") is None:
            element.extract()
    mains = soup.find_all("main")
    # One <main> with text is the content. Otherwise take everything that is left.
    root = mains[0] if len(mains) == 1 and mains[0].get_text(strip=True) else soup.body or soup

    lines, parts = [], []

    def end_line():
        line = " ".join("".join(parts).translate(IGNORED).split()).strip("| ")
        parts.clear()
        if line:
            lines.append(unicodedata.normalize("NFC", line))

    # An explicit stack: badly nested pages must not hit the recursion limit.
    stack = [root]
    while stack:
        node = stack.pop()
        if node is _END_OF_BLOCK:
            end_line()
        elif isinstance(node, Tag):
            if node.name in BLOCKS:
                end_line()
                stack.append(_END_OF_BLOCK)
            elif node.name in CELLS and parts:  # unclosed cells nest, so not siblings
                parts.append(" | ")
            stack.extend(reversed(node.contents))
        elif type(node) in (NavigableString, CData):  # not comments or doctypes
            parts.append(str(node))
    end_line()
    return "\n".join(lines)


def content_hash(text):
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()
