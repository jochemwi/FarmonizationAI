"""Read the source cells that a question's `location` points to."""
import re
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.utils.cell import range_boundaries

DATA = Path(__file__).resolve().parents[1] / "input/noise_data"
REF = re.compile(r"((?:experiments|soils|weather)/[^\s:;(),]+)(?:::?([^!;()]+)!([A-Z]+\d+(?::[A-Z]+\d+)?))?")
MAX_CELLS = 300

def workbook(path):
    return load_workbook(path, read_only=True, data_only=True)

def show(value):
    """A cell value as text: dates as YYYY-MM-DD, everything else as Python shows it."""
    return value.date().isoformat() if hasattr(value, "date") else repr(value)

def read_range(file, sheet, rng):
    min_col, min_row, max_col, max_row = range_boundaries(rng)
    wb = workbook(file)
    if sheet not in wb.sheetnames:
        if len(wb.sheetnames) != 1:
            return f"(sheet {sheet!r} not found; sheets: {wb.sheetnames})"
        sheet = wb.sheetnames[0]
    # a range of 1-3 cells often lacks its header or context: read 2 extra rows
    if (max_row - min_row + 1) * (max_col - min_col + 1) <= 3:
        max_row += 2
    lines, count = [], 0
    for row in wb[sheet].iter_rows(min_row=min_row, max_row=max_row,
                                               min_col=min_col, max_col=max_col):
        cells = [f"{c.coordinate}={show(c.value)}" for c in row if c.value is not None]
        count += len(cells)
        if cells:
            lines.append(" | ".join(cells))
        if count >= MAX_CELLS:
            lines.append("(truncated)")
            break
    return "\n".join(lines) or "(empty)"


def read_location(location):
    parts = []
    for path, sheet, rng in REF.findall(location):
        file = DATA / path
        if not file.exists():
            parts.append(f"## {path}\n(file not found)")
        elif file.suffix == ".xlsx" and sheet and rng:
            parts.append(f"## {path} {sheet.strip()}!{rng}\n{read_range(file, sheet.strip(), rng)}")
        elif file.suffix == ".xlsx":
            parts.append(f"## {path}\n(no range given; sheets: {workbook(file).sheetnames})")
        else:
            text = file.read_text(errors="replace").splitlines()[:60]
            parts.append(f"## {path} (first 60 lines)\n" + "\n".join(text))
    return "\n\n".join(parts) or "(no source reference found)"