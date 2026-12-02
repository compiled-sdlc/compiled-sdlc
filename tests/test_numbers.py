"""Tests for the number generator.

The paper quotes no measurement typed by hand: every figure in it is a macro
this generator writes from the evaluation's output and the lock files. The
property that matters is that a number the evaluation did not produce has no
macro, and so cannot be stated at all.
"""

import json

from eval import manuscript_numbers
from pipelines.common import locks


def a_summary(**overrides) -> dict:
    summary = {
        "label": "PILOT — harness validation only, not results",
        "is_pilot": True,
        "why_pilot": ["2 seed(s) per cell"],
        "cells": 8,
        "counted": 8,
        "excluded": 0,
        "arms": ["baseline", "lcir"],
        "change_requests": ["CR-101", "CR-102"],
        "seeds": 2,
        "pricing_captured_on": "2026-08-28",
        "pareto_frontier": ["baseline"],
        "salc": [
            {
                "arm": "baseline",
                "cells_counted": 4,
                "verified": 4,
                "success_rate": 1.0,
                "salc_usd_per_verified": 0.1,
                "total_cost_usd": 0.4,
                "distributions": {
                    "cost_usd": {"median": 0.1, "q1": 0.08, "q3": 0.12, "spread": 1.5},
                    "total_tokens": {"median": 1000.0},
                    "reasoning_tokens": {"median": 20.0},
                    "turns": {"median": 5.0},
                    "wall_time_seconds": {"median": 30.0},
                },
            },
            {
                "arm": "lcir",
                "cells_counted": 4,
                "verified": 2,
                "success_rate": 0.5,
                "salc_usd_per_verified": 0.6,
                "total_cost_usd": 1.2,
                "distributions": {
                    "cost_usd": {"median": 0.3, "q1": 0.25, "q3": 0.35, "spread": 1.4},
                    "total_tokens": {"median": 4000.0},
                    "reasoning_tokens": {"median": 900.0},
                    "turns": {"median": 20.0},
                    "wall_time_seconds": {"median": 120.0},
                },
            },
        ],
        "governance": [
            {
                "arm": "baseline",
                "observable": False,
                "index": None,
                "components": [
                    {"component": name, "state": "not observable", "value": None}
                    for name in (
                        "plan_validity",
                        "bundle_assembly",
                        "tier_approval",
                        "evidence_path",
                        "provenance",
                    )
                ],
            },
            {
                "arm": "lcir",
                "observable": True,
                "index": 0.8,
                "components": [
                    {"component": "plan_validity", "state": "scored", "value": 0.9},
                    {"component": "bundle_assembly", "state": "scored", "value": 0.7},
                    {"component": "tier_approval", "state": "scored", "value": 1.0},
                    {"component": "evidence_path", "state": "not recorded", "value": None},
                    {"component": "provenance", "state": "not recorded", "value": None},
                ],
            },
        ],
    }
    summary.update(overrides)
    return summary


def macros(summary: dict) -> dict[str, str]:
    """The generated macros, as a name-to-value mapping."""
    found = {}
    for line in manuscript_numbers.build(summary):
        if line.startswith("\\newcommand"):
            name = line.split("{\\", 1)[1].split("}", 1)[0]
            found[name] = line.split("}{", 1)[1].rsplit("}", 1)[0]
    return found


# --- what the manuscript may quote -----------------------------------------


def test_every_measurement_becomes_a_macro():
    found = macros(a_summary())
    assert found["salcBaseline"] == "0.1000"
    assert found["costLcir"] == "0.3000"
    assert found["verifiedLcir"] == "2"
    assert found["successRateLcir"] == "50"
    assert found["reasoningLcir"] == "900"


def test_the_run_set_label_is_a_macro_so_a_table_carries_it():
    assert macros(a_summary())["runLabel"] == "PILOT"
    assert macros(a_summary(is_pilot=False))["runLabel"] == "full run"


def test_an_arm_that_verified_nothing_has_no_number_to_quote():
    """A ratio that does not exist is a placeholder, never a zero."""
    summary = a_summary()
    summary["salc"][0]["salc_usd_per_verified"] = None
    assert "\\todo" in macros(summary)["salcBaseline"]


def test_an_unmeasured_governance_component_says_which_kind_of_absence():
    found = macros(a_summary())
    assert found["gciLcirEvidencePath"] == "not recorded"
    assert found["gciBaselinePlanValidity"] == "not observable"
    assert found["gciBaseline"] == "not observable"


def test_the_pinned_apparatus_is_read_from_the_lock_files():
    found = macros(a_summary())
    assert found["pinCommit"] == locks.target()["target"]["commit"][:12]
    assert found["pinModel"] == locks.executor()["model"]["id"]
    assert found["pinExecutorVersion"] == locks.executor()["cli"]["version"]
    assert found["budgetCost"] == f"{locks.executor()['budget']['max_cost_usd']:.2f}"


def test_the_application_is_named_from_its_pin():
    generated = macros(a_summary())
    pin = locks.target()
    assert generated["pinRepository"] == pin["target"]["repository"].removesuffix(".git")
    assert not generated["pinRepository"].endswith(".git")
    assert generated["pinVersion"] == pin["build"]["version"]


def test_the_set_aside_runs_and_their_totals_are_generated():
    summary = a_summary(set_aside={"voided": 24, "discarded": 4, "pilot": 40})
    generated = macros(summary)
    analysed = summary["cells"]
    assert generated["runVoided"] == "24"
    assert generated["runDiscardedWord"] == "Four"
    assert generated["runPilotWord"] == "Forty"
    assert generated["runExecutedMatrix"] == str(analysed + 24)
    assert generated["runExecutedAll"] == str(analysed + 24 + 4 + 40)


def test_counts_are_spelled_below_a_hundred():
    assert manuscript_numbers.spelled(6) == "Six"
    assert manuscript_numbers.spelled(17) == "Seventeen"
    assert manuscript_numbers.spelled(40) == "Forty"
    assert manuscript_numbers.spelled(42) == "Forty-two"
    assert manuscript_numbers.spelled(308) == "308"


def test_the_run_window_dates_the_apparatus():
    summary = a_summary(
        run_window={
            "first_started": "2026-08-29T01:59:08Z",
            "last_finished": "2026-08-30T00:42:04Z",
        }
    )
    generated = macros(summary)
    assert generated["runFirstDay"] == "2026-08-29"
    assert generated["runLastDay"] == "2026-08-30"


def test_a_summary_without_a_run_window_dates_nothing():
    generated = macros(a_summary())
    assert "runFirstDay" not in generated and "runLastDay" not in generated


def test_the_cost_ratios_are_derived_not_typed():
    found = macros(a_summary())
    assert found["irPremium"] == "3.0", "0.30 against 0.10"
    assert "\\todo" in macros(a_summary(salc=[]))["irPremium"]


def test_large_numbers_are_grouped_for_typesetting():
    summary = a_summary()
    summary["salc"][0]["distributions"]["total_tokens"]["median"] = 288674.0
    assert macros(summary)["tokensBaseline"] == "288\\,674"


def test_the_generator_refuses_without_an_evaluation(tmp_path, capsys):
    assert manuscript_numbers.main(["--summary", str(tmp_path / "absent.json")]) == 1
    assert "run make eval first" in capsys.readouterr().out


def test_the_generator_writes_a_file_the_manuscript_can_input(tmp_path):
    summary = tmp_path / "summary.json"
    summary.write_text(json.dumps(a_summary()))
    output = tmp_path / "generated" / "numbers.tex"
    assert manuscript_numbers.main(["--summary", str(summary), "--output", str(output)]) == 0
    text = output.read_text()
    assert text.startswith("% Written by")
    assert "\\newcommand{\\salcBaseline}" in text
