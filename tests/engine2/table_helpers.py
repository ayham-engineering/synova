"""Reading the ranked-gene table out of a rendered Engine 2 page.

The table is one <tr> per ranked gene with one <td data-column-key="..."> per
column, so a test can ask what a given gene's row says instead of searching the
whole page for a substring that another row might also contain.
"""

from __future__ import annotations

import re

_ROW = re.compile(r"<tr>(.*?)</tr>", re.S)
_CELL = re.compile(r'<td data-column-key="([^"]+)">(.*?)</td>', re.S)
_TAGS = re.compile(r"<[^>]+>")


def _plain(fragment: str) -> str:
    return re.sub(r"\s+", " ", _TAGS.sub(" ", fragment)).strip()


def ranked_rows(html: str) -> list[dict[str, str]]:
    """Every body row of the ranked-genes table, as column key -> visible text."""
    start = html.index('id="ranked-genes"')
    table = html[start : html.index("</table>", start)]
    rows = []
    for row in _ROW.findall(table):
        cells = {key: _plain(text) for key, text in _CELL.findall(row)}
        if cells:
            rows.append(cells)
    return rows


def row_for(html: str, gene_id: str) -> dict[str, str]:
    return next(row for row in ranked_rows(html) if row["gene_id"] == gene_id)
