"""The website: its exported numbers, and the sentences that rest on them."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from web.scripts.export_results import OUTPUT, RESULTS, default_rows, facts, read_rows, render


def test_the_exported_file_is_up_to_date() -> None:
    assert OUTPUT.read_text(encoding="utf-8") == render()


def test_headline_numbers_match_the_report() -> None:
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    counts = summary["verdicts"]["default"].values()
    shown = facts(read_rows(RESULTS), RESULTS)
    assert shown["agree"] == sum(verdicts.get("agrees", 0) for verdicts in counts)
    assert shown["diverge"] == sum(verdicts.get("diverges", 0) for verdicts in counts)
    assert shown["total"] == summary["comparisons"]["default"]
    assert shown["reducedTotal"] == summary["comparisons"]["reduced"]


def test_the_sentences_on_the_page_hold_in_the_data() -> None:
    rows = read_rows(RESULTS)
    chosen = default_rows(rows)
    assert {row["pattern"] for row in chosen if row["verdict"] == "diverges"} == {"waiting"}
    for row in chosen:
        if row["pattern"] == "waiting":
            assert row["speedup"] > 1
            assert (row["energy"] < 1) == (row["size"] == "small")
        elif row["speedup"] < 1:
            assert row["pattern"] in ("parallelism", "smt")
            assert row["energy"] > 1
    shown = facts(rows, RESULTS)
    assert shown["slower"] == shown["slowerMoreEnergy"]
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    others = summary["breakdown"]["predictor"]["other patterns"]
    assert others["model"]["correct"] <= others["baseline"]["correct"]


def test_the_paper_page_repeats_the_paper() -> None:
    draft = Path("docs/paper/draft.md").read_text(encoding="utf-8")
    page = Path("web/src/data/paper.ts").read_text(encoding="utf-8")
    title = draft.splitlines()[0].removeprefix("# ")
    abstract = draft.split("**Abstract.** ")[1].split("\n")[0]
    doi = json.loads(Path("docs/paper/zenodo.json").read_text(encoding="utf-8"))["doi"]
    for text in (title, abstract, doi):
        assert json.dumps(text, ensure_ascii=False) in page


def test_missing_results_are_an_error(tmp_path: Path) -> None:
    header = (RESULTS / "comparisons.csv").read_text(encoding="utf-8").splitlines()[0]
    (tmp_path / "comparisons.csv").write_text(header + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="no comparisons"):
        read_rows(tmp_path)
