"""The landing page: its numbers, its claims and its links."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from web.build import PAGES, ROOT, build, main
from web.charts import SPEEDUP_RANGE, LogAxis, draw_map
from web.data import Row, default_rows, facts, number, read_rows
from web.tables import PATTERNS

RESULTS = ROOT / "results" / "main"
ADDRESS = "https://example.org/joulegap"


@pytest.fixture(scope="module")
def site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("web") / "dist"
    build(out, ADDRESS + "/")
    return out


@pytest.fixture(scope="module")
def rows() -> list[Row]:
    return read_rows(RESULTS)


def test_headline_numbers_match_the_report(rows: list[Row]) -> None:
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    counts = summary["verdicts"]["default"].values()
    shown = facts(rows, RESULTS)
    assert shown["agree"] == str(sum(verdicts.get("agrees", 0) for verdicts in counts))
    assert shown["diverge"] == str(sum(verdicts.get("diverges", 0) for verdicts in counts))
    assert shown["total"] == str(summary["comparisons"]["default"])
    assert shown["reduced_total"] == str(summary["comparisons"]["reduced"])


def test_the_sentences_on_the_page_hold_in_the_data(rows: list[Row]) -> None:
    chosen = default_rows(rows)
    assert {row.pattern for row in chosen} == set(PATTERNS)
    assert {row.pattern for row in chosen if row.verdict == "diverges"} == {"waiting"}
    for row in chosen:
        if row.pattern == "waiting":
            assert row.speedup > 1
            assert (row.energy < 1) == (row.size == "small")
        elif row.speedup < 1:
            assert row.pattern in ("parallelism", "smt")
            assert row.energy > 1
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    others = summary["breakdown"]["predictor"]["other patterns"]
    assert others["model"]["correct"] <= others["baseline"]["correct"]


def test_every_page_is_complete(site: Path) -> None:
    for page, (title, _description, robots) in PAGES.items():
        text = (site / page).read_text(encoding="utf-8")
        assert text.count("<h1") == 1
        assert f"<title>{title}</title>" in text
        assert f'content="{robots}"' in text
        assert not re.search(r"\$[a-z{]", text)


def test_links_inside_the_site_lead_somewhere(site: Path) -> None:
    home = (site / "index.html").read_text(encoding="utf-8")
    ids = set(re.findall(r'id="([^"]+)"', home))
    for page in PAGES:
        text = (site / page).read_text(encoding="utf-8")
        for link in re.findall(r'(?:href|src)="([^"]+)"', text):
            local = link.removeprefix(f"{ADDRESS}/")
            if local.startswith(("http", "mailto:")):
                continue
            path, _, anchor = local.partition("#")
            if path not in ("", "./"):
                assert (site / path).is_file(), link
            elif anchor and anchor != "main":
                assert anchor in ids, link


def test_the_404_page_works_at_any_depth(site: Path) -> None:
    text = (site / "404.html").read_text(encoding="utf-8")
    assert f'href="{ADDRESS}/style.css"' in text
    assert "404" not in (site / "sitemap.xml").read_text(encoding="utf-8")


def test_the_map_shows_every_comparison_and_says_what_is_off_the_scale(rows: list[Row]) -> None:
    drawing = draw_map(rows, width=760, height=520, name="wide")
    assert len(set(re.findall(r'data-row="(\d+)"', drawing))) == len(rows)
    beyond = sum(row.speedup > SPEEDUP_RANGE[1] for row in rows)
    assert beyond > 0
    assert f"{beyond} at the edge" in drawing


def test_log_axis_is_even_in_ratios_and_stops_at_its_ends() -> None:
    axis = LogAxis(0.1, 10, 0, 100)
    assert [axis.at(value) for value in (0.1, 1, 10)] == [0, 50, 100]
    assert (axis.at(0.001), axis.at(500)) == (0, 100)


@pytest.mark.parametrize(
    ("value", "text"), [(201.2, "201"), (1.0725, "1.07"), (0.004919, "0.00492"), (0.39, "0.39")]
)
def test_ratios_are_written_without_exponents(value: float, text: str) -> None:
    assert number(value) == text


def test_the_indexnow_key_is_published_only_when_set(site: Path, tmp_path: Path) -> None:
    assert not (site / "indexnow-key.txt").exists()
    build(tmp_path / "dist", ADDRESS, "abc123\n")
    assert (tmp_path / "dist" / "indexnow-key.txt").read_text(encoding="utf-8") == "abc123"


def test_a_folder_with_other_files_is_left_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "notes.txt").write_text("mine", encoding="utf-8")
    assert main(["--out", str(tmp_path)]) == 1
    assert "not from an earlier build" in capsys.readouterr().err
    assert (tmp_path / "notes.txt").read_text(encoding="utf-8") == "mine"


def test_an_address_without_https_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="https"):
        build(tmp_path / "dist", "example.org")


def test_missing_results_are_an_error(tmp_path: Path) -> None:
    header = (RESULTS / "comparisons.csv").read_text(encoding="utf-8").splitlines()[0]
    (tmp_path / "comparisons.csv").write_text(header + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no comparisons"):
        read_rows(tmp_path)
