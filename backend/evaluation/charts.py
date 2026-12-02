"""Small horizontal bar charts as SVG text, so no plotting library is needed.

Colours are slots 1 and 2 of a palette checked for colour-blind separation. Orange
is faint on white, so every bar also carries its number and the report has tables.
"""
from html import escape

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#9c9c9c"
INK, MUTED = "#191919", "#5c5c5c"
WIDTH, LABEL, RIGHT, BAR, GAP, GROUP_GAP = 720, 190, 50, 16, 2, 12


def bar(x, y, width, colour):
    """Square at the baseline, rounded at the data end."""
    r = min(4, width / 2, BAR / 2)
    return (f'<path d="M{x},{y}h{width - r:.1f}q{r},0 {r},{r}v{BAR - 2 * r}q0,{r} -{r},{r}'
            f'h-{width - r:.1f}z" fill="{colour}"/>')


def text(x, y, value, *, anchor="start", colour=INK, size=13, weight=400):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{colour}" font-size="{size}" '
            f'font-weight="{weight}">{escape(str(value))}</text>')


def bar_chart(title, groups, series):
    """groups: [(label, [value per series])]; series: [(name, colour)].

    A group with one value takes the first colour, or its own as (label, [value], colour).
    """
    largest = max((value for group in groups for value in group[1]), default=0) or 1
    scale = (WIDTH - LABEL - RIGHT) / largest
    parts, y = [text(0, 18, title, size=15, weight=700)], 34
    if len(series) > 1:
        x = LABEL
        for name, colour in series:
            parts.append(f'<rect x="{x}" y="{y - 10}" width="12" height="12" rx="2" fill="{colour}"/>')
            parts.append(text(x + 18, y, name, colour=MUTED, size=12))
            x += 30 + 7 * len(name)
        y += 18
    for group in groups:
        label, values = group[0], group[1]
        height = len(values) * BAR + (len(values) - 1) * GAP
        parts.append(text(LABEL - 10, y + height / 2 + 4, label, anchor="end"))
        for index, value in enumerate(values):
            top = y + index * (BAR + GAP)
            colour = group[2] if len(group) > 2 else series[index][1]
            if value:
                parts.append(bar(LABEL, top, value * scale, colour))
            parts.append(text(LABEL + value * scale + 6, top + BAR - 4, value, size=12))
        y += height + GROUP_GAP
    parts.insert(0, f'<line x1="{LABEL}" y1="{34 if len(series) == 1 else 52}" x2="{LABEL}" y2="{y - GROUP_GAP}" stroke="#d6d6d6"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {y}" width="{WIDTH}" height="{y}" '
            f'role="img" aria-label="{escape(title)}" font-family="system-ui, Segoe UI, sans-serif">'
            f'<rect width="{WIDTH}" height="{y}" fill="#ffffff"/>' + "".join(parts) + "</svg>\n")
