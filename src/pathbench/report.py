"""Markdown results tables for the README, generated from ``summary.csv``.

``python -m pathbench.report`` prints the tables. With ``--update README.md README_ja.md``
it rewrites the part of each file between ``<!-- results:start -->`` and
``<!-- results:end -->``; files whose name ends in ``_ja.md`` get Japanese headers.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

START = "<!-- results:start -->"
END = "<!-- results:end -->"
DEFAULT_SUMMARY = Path("docs/results/summary.csv")

HEADERS = {
    "en": {
        "scenario": "Scenario",
        "columns": (
            "Planner",
            "Success rate",
            "Path length (mean ± std)",
            "turning_rad (mean)",
            "time_ms (median)",
        ),
    },
    "ja": {
        "scenario": "シナリオ",
        "columns": (
            "プランナー",
            "成功率",
            "経路長（平均 ± 標準偏差）",
            "turning_rad（平均）",
            "time_ms（中央値）",
        ),
    },
}


def load_summary(path: Path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fmt(value: float, digits: int = 2) -> str:
    """The rounding used everywhere in the README (Python's format, on the float value)."""
    return f"{value:.{digits}f}"


def fmt_time(value: float) -> str:
    """Times: two decimals below 10 ms, one decimal from 10 ms."""
    return fmt(value, 2) if value < 10 else fmt(value, 1)


def _num(value: str, digits: int) -> str:
    return "n/a" if value == "" else fmt(float(value), digits)


def _time(value: str) -> str:
    return "n/a" if value == "" else fmt_time(float(value))


def _length(mean: str, std: str) -> str:
    if mean == "":
        return "n/a"
    m = fmt(float(mean))
    return m if std == "" else f"{m} ± {fmt(float(std))}"


def results_tables(rows: list[dict[str, str]], lang: str = "en") -> str:
    """One Markdown table per scenario, in the order the scenarios first appear."""
    h = HEADERS[lang]
    scenarios = list(dict.fromkeys(r["scenario"] for r in rows))
    parts = []
    for scenario in scenarios:
        lines = [
            f"**{h['scenario']}: `{scenario}`**",
            "",
            "| " + " | ".join(h["columns"]) + " |",
            "|---|---:|---:|---:|---:|",
        ]
        for r in rows:
            if r["scenario"] != scenario:
                continue
            cells = (
                f"`{r['planner']}`",
                f"{float(r['success_rate']) * 100:.1f}%",
                _length(r["length_mean"], r["length_std"]),
                _num(r["turning_rad_mean"], 2),
                _time(r["time_ms_median"]),
            )
            lines.append("| " + " | ".join(cells) + " |")
        parts.append("\n".join(lines))
    return "\n\n".join(parts) + "\n"


def lang_for(path: Path) -> str:
    return "ja" if path.name.endswith("_ja.md") else "en"


def extract_block(text: str) -> str:
    """The text between the markers (without them); raises ValueError if they are missing."""
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError(f"expected exactly one {START} and one {END}")
    head, rest = text.split(START)
    body, _ = rest.split(END)
    if END in head:
        raise ValueError(f"{END} comes before {START}")
    return body


def replace_block(text: str, table: str) -> str:
    """Put ``table`` between the markers, with one blank line on each side."""
    extract_block(text)  # validates the markers
    head, rest = text.split(START)
    _, tail = rest.split(END)
    return f"{head}{START}\n\n{table}\n{END}{tail}"


def update_file(path: Path, rows: list[dict[str, str]]) -> bool:
    """Rewrite the results block of ``path``; returns True if the file changed.

    Line endings are kept as they are in the file (CRLF on a Windows checkout).
    """
    raw = path.read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    new = replace_block(text, results_tables(rows, lang_for(path)))
    if new == text:
        return False
    path.write_bytes((new.replace("\n", "\r\n") if crlf else new).encode("utf-8"))
    return True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pathbench.report", description=__doc__)
    ap.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY, help="summary CSV to read")
    ap.add_argument("--lang", choices=sorted(HEADERS), default="en", help="language when printing")
    ap.add_argument(
        "--update",
        nargs="+",
        type=Path,
        metavar="FILE",
        help="rewrite the results block of these Markdown files instead of printing",
    )
    args = ap.parse_args(argv)
    if not args.summary.exists():
        ap.error(f"summary CSV not found: {args.summary}")
    rows = load_summary(args.summary)
    if not args.update:
        sys.stdout.write(results_tables(rows, args.lang))
        return 0
    for path in args.update:
        try:
            changed = update_file(path, rows)
        except (OSError, ValueError) as e:
            ap.error(f"{path}: {e}")
        print(f"{path}: {'updated' if changed else 'already up to date'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
