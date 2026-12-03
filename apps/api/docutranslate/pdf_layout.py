"""Geometry and reading order for bounded native PDF pages."""

from dataclasses import dataclass
from statistics import median

BBox = tuple[float, float, float, float]
MAX_FIGURES = 12
MAX_TABLE_CELLS = 400
MAX_LAYOUT_GLYPHS = 40_000


def box_area(box: BBox) -> float:
    return max(0, box[2] - box[0]) * max(0, box[3] - box[1])


def overlap(left: BBox, right: BBox) -> float:
    return box_area(
        (
            max(left[0], right[0]),
            max(left[1], right[1]),
            min(left[2], right[2]),
            min(left[3], right[3]),
        )
    )


def object_box(obj: dict) -> BBox:
    return obj["x0"], obj["top"], obj["x1"], obj["bottom"]


@dataclass(frozen=True)
class TableCell:
    box: BBox
    text: str
    row: int
    column: int


def native_tables(page) -> tuple[list[tuple[BBox, list[TableCell]]], bool]:
    edges = page.edges
    if len(edges) < 6:
        return [], False
    if len(edges) > 1000:
        return [], True
    result = []
    skipped = False
    used_cells = 0
    for table in page.find_tables():
        rows = table.rows
        if len(rows) < 2 or max(len(row.cells) for row in rows) < 2:
            continue
        used_cells += sum(len(row.cells) for row in rows)
        if used_cells > MAX_TABLE_CELLS or any(
            cell is None for row in rows for cell in row.cells
        ):
            skipped = True
            continue
        values = table.extract(x_tolerance=2, y_tolerance=3)
        cells = [
            TableCell(cell, values[row_index][column] or "", row_index, column)
            for row_index, row in enumerate(rows)
            for column, cell in enumerate(row.cells)
        ]
        if any(cell.text.strip() for cell in cells):
            result.append((table.bbox, cells))
        else:
            skipped = True
    return result, skipped


def reading_lanes(chars: list[dict], width: float, left: float = 0) -> float | None:
    """Choose a persistent, clear gutter between concurrently occupied columns."""
    if len(chars) < 70:
        return None
    height = max(6.0, median(char["height"] for char in chars))
    bands: dict[int, list[dict]] = {}
    for char in chars:
        bands.setdefault(round(char["top"] / height), []).append(char)
    minimum_gap = max(18.0, width * 0.045)
    best: tuple[int, float] | None = None
    for index in range(28, 73, 2):
        cut = left + width * index / 100
        score = 0
        for band in bands.values():
            west = [c["x1"] for c in band if c["x1"] <= cut]
            east = [c["x0"] for c in band if c["x0"] >= cut]
            if len(west) < 5 or len(east) < 5:
                continue
            if any(c["x0"] < cut < c["x1"] for c in band):
                continue
            if min(east) - max(west) >= minimum_gap:
                score += 1
        if score >= max(3, len(bands) // 3) and (
            best is None
            or (score, -abs(cut - left - width / 2))
            > (best[0], -abs(best[1] - left - width / 2))
        ):
            best = (score, cut)
    return best[1] if best else None


def order_blocks(blocks: list[dict], gutter: float | None) -> list[dict]:
    def by_position(block):
        return block["bbox"][1], block["bbox"][0]

    if gutter is None:
        return sorted(blocks, key=by_position)
    output: list[dict] = []
    lanes: list[dict] = []
    for block in sorted(blocks, key=by_position):
        left, _, right, _ = block["bbox"]
        if left < gutter < right:
            output.extend(
                sorted(
                    lanes,
                    key=lambda item: (item["bbox"][0] >= gutter, *by_position(item)),
                )
            )
            lanes.clear()
            output.append(block)
        else:
            lanes.append(block)
    output.extend(
        sorted(lanes, key=lambda item: (item["bbox"][0] >= gutter, *by_position(item)))
    )
    return output
