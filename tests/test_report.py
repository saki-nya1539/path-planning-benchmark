"""Results tables in the READMEs must match docs/results/summary.csv."""

from __future__ import annotations

from pathlib import Path

import pytest

from pathbench import report

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = ROOT / "docs" / "results" / "summary.csv"


def _text(path: Path) -> str:
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


@pytest.mark.parametrize(("name", "lang"), [("README.md", "en"), ("README_ja.md", "ja")])
def test_readme_tables_match_summary_csv(name, lang):
    rows = report.load_summary(SUMMARY)
    block = report.extract_block(_text(ROOT / name))
    expected = report.results_tables(rows, lang)
    assert block.strip() == expected.strip(), (
        f"{name} is out of date: run python -m pathbench.report --update README.md README_ja.md"
    )


def test_tables_cover_every_row_of_the_csv():
    rows = report.load_summary(SUMMARY)
    md = report.results_tables(rows)
    for r in rows:
        assert f"| `{r['planner']}` |" in md
    for scenario in {r["scenario"] for r in rows}:
        assert f"**Scenario: `{scenario}`**" in md
    table_rows = [line for line in md.splitlines() if line.startswith("| `")]
    assert len(table_rows) == len(rows)


def _row(**kw):
    base = {
        "planner": "p",
        "scenario": "s",
        "success_rate": "0.5",
        "length_mean": "12.345",
        "length_std": "0.5",
        "turning_rad_mean": "1.234",
        "time_ms_median": "123.45",
    }
    return {**base, **kw}


def test_formatting():
    md = report.results_tables([_row(), _row(planner="q", time_ms_median="0.305")])
    assert "| `p` | 50.0% | 12.35 ± 0.50 | 1.23 | 123.5 |" in md
    assert md.splitlines()[-1].endswith("| 0.30 |")  # below 10 ms: two decimals


def test_missing_values_are_na():
    md = report.results_tables(
        [_row(success_rate="0.0", length_mean="", length_std="", turning_rad_mean="")]
    )
    assert "| `p` | 0.0% | n/a | n/a | 123.5 |" in md
    one = report.results_tables([_row(length_std="")])
    assert "| 12.35 |" in one  # one success: no std


def test_japanese_headers():
    md = report.results_tables([_row()], "ja")
    assert "**シナリオ: `s`**" in md
    assert "| プランナー | 成功率 |" in md


def test_replace_block_is_idempotent_and_keeps_the_rest():
    text = f"# t\n\nbefore\n\n{report.START}\nold\n{report.END}\n\nafter\n"
    once = report.replace_block(text, "| new |\n")
    assert once == f"# t\n\nbefore\n\n{report.START}\n\n| new |\n\n{report.END}\n\nafter\n"
    assert report.replace_block(once, "| new |\n") == once
    assert report.extract_block(once).strip() == "| new |"


@pytest.mark.parametrize(
    "text",
    [
        "no markers",
        f"{report.START} only start",
        f"{report.START} a {report.END} b {report.START} c {report.END}",
        f"{report.END} wrong order {report.START}",
    ],
)
def test_bad_markers_are_rejected(text):
    with pytest.raises(ValueError):
        report.extract_block(text)


def test_cli_update_keeps_line_endings_and_language(tmp_path, capsys):
    en = tmp_path / "README.md"
    ja = tmp_path / "README_ja.md"
    en.write_bytes(f"# x\r\n{report.START}\r\n{report.END}\r\n".encode())
    ja.write_bytes(f"# x\n{report.START}\n{report.END}\n".encode())
    assert report.main(["--summary", str(SUMMARY), "--update", str(en), str(ja)]) == 0
    assert "updated" in capsys.readouterr().out
    raw_en = en.read_bytes().decode("utf-8")
    assert "\r\n" in raw_en and "\n" not in raw_en.replace("\r\n", "")
    assert "**Scenario: `open`**" in raw_en
    assert "**シナリオ: `open`**" in ja.read_text(encoding="utf-8")
    assert report.main(["--summary", str(SUMMARY), "--update", str(en), str(ja)]) == 0
    assert capsys.readouterr().out.count("already up to date") == 2


def test_cli_prints_and_reports_errors(tmp_path, capsys):
    assert report.main(["--summary", str(SUMMARY), "--lang", "ja"]) == 0
    assert "**シナリオ: `corridors`**" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        report.main(["--summary", str(tmp_path / "missing.csv")])
    no_markers = tmp_path / "README.md"
    no_markers.write_text("# x\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        report.main(["--summary", str(SUMMARY), "--update", str(no_markers)])
