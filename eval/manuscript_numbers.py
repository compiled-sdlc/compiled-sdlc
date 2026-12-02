"""Turn the evaluation's output into LaTeX macros the paper uses.

The manuscript must not contain a hand-typed measurement. Every figure it
quotes is defined here as a macro, generated from the summary `make eval`
writes and from the lock files the experiment is pinned to. If a number is not
in one of those, there is no macro for it, and the manuscript cannot state it.

A run set that has not met the experiment's discipline is marked as a pilot in
the macros themselves, so a table drawn from it carries the label whether or
not the author remembered to add one.

    make numbers            (writes data/numbers.tex; NUMBERS_OUT=... to redirect)
"""

import argparse
import json
from pathlib import Path

from eval import records as records_module
from pipelines.common import locks
from pipelines.common.changerequests import CHANGE_REQUEST_DIR

DEFAULT_OUTPUT = locks.REPO_ROOT / "data" / "numbers.tex"

HEADER = """\
% Written by `make numbers` from data/eval-summary.json and the lock files.
% Do not edit: every number here is rewritten on each build, and a number that
% is not here is one the evaluation did not produce.
"""

# LaTeX macro names cannot carry digits or underscores, so arm names are spelled.
ARM_MACRO = {
    "baseline": "Baseline",
    "lcir": "Lcir",
    "lcir_no_ast": "LcirNoAst",
    "compressed": "Compressed",
}
COMPONENT_MACRO = {
    "plan_validity": "PlanValidity",
    "bundle_assembly": "BundleAssembly",
    "tier_approval": "TierApproval",
    "evidence_path": "EvidencePath",
    "provenance": "Provenance",
}


def macro(name: str, value: str) -> str:
    return f"\\newcommand{{\\{name}}}{{{value}}}"


def money(value: float | None) -> str:
    return "\\todo{not measured}" if value is None else f"{value:.4f}"


#: Small counts read as words in prose. Generated rather than typed, so the word
#: and the figure cannot drift apart.
NUMBER_WORDS = {
    0: "No",
    1: "One",
    2: "Two",
    3: "Three",
    4: "Four",
    5: "Five",
    6: "Six",
    7: "Seven",
    8: "Eight",
    9: "Nine",
    10: "Ten",
    11: "Eleven",
    12: "Twelve",
}


TENS = {
    2: "Twenty",
    3: "Thirty",
    4: "Forty",
    5: "Fifty",
    6: "Sixty",
    7: "Seventy",
    8: "Eighty",
    9: "Ninety",
}
TEENS = {
    13: "Thirteen",
    14: "Fourteen",
    15: "Fifteen",
    16: "Sixteen",
    17: "Seventeen",
    18: "Eighteen",
    19: "Nineteen",
}


def spelled(value: int) -> str:
    """A count below a hundred as a capitalised word, or the digits above it."""
    value = int(value)
    if value in NUMBER_WORDS:
        return NUMBER_WORDS[value]
    if value in TEENS:
        return TEENS[value]
    if 20 <= value < 100:
        tens, units = divmod(value, 10)
        return TENS[tens] + ("" if units == 0 else "-" + NUMBER_WORDS[units].lower())
    return str(value)


def set_aside_macros(summary: dict) -> list[str]:
    """Runs executed outside the analysed matrix, and the totals they make.

    Absent from summaries written before the set-aside directories were counted.
    """
    counts = summary.get("set_aside")
    if not counts:
        return []
    voided, discarded, pilot = counts["voided"], counts["discarded"], counts["pilot"]
    analysed = summary["cells"]
    return [
        macro("runVoided", str(voided)),
        macro("runDiscarded", str(discarded)),
        macro("runDiscardedWord", spelled(discarded)),
        macro("runPilot", str(pilot)),
        macro("runPilotWord", spelled(pilot)),
        macro("runExecutedMatrix", str(analysed + voided)),
        macro("runExecutedAll", str(analysed + voided + discarded + pilot)),
    ]


def whole(value: float | None) -> str:
    return "\\todo{not measured}" if value is None else f"{value:,.0f}".replace(",", "\\,")


def fraction(value: float | None, state: str = "") -> str:
    if value is None:
        return {"not recorded": "not recorded", "not observable": "not observable"}.get(
            state, "\\todo{not measured}"
        )
    return f"{value:.2f}"


def run_window_macros(window: dict) -> list[str]:
    """The first and last day of the analysed runs, when the summary has them."""
    first, last = window.get("first_started"), window.get("last_finished")
    if not first or not last:
        return []
    return [macro("runFirstDay", first[:10]), macro("runLastDay", last[:10])]


def build(summary: dict) -> list[str]:
    """Every macro the manuscript may use."""
    lines = [HEADER]

    executor = locks.executor()
    target = locks.target()
    environment = locks.read_lock(locks.REPO_ROOT / "bench" / "environment.lock")
    change_requests = len(list(CHANGE_REQUEST_DIR.glob("CR-*.yaml")))

    lines += [
        "% --- what the experiment is pinned to ---",
        macro("pinTarget", target["target"]["name"].replace("_", "\\_")),
        macro("pinCommit", target["target"]["commit"][:12]),
        # Where the application lives upstream and which release the pin is,
        # so the paper can name what was tested. The URL is given as a page a
        # reader can open, without the clone suffix.
        macro("pinRepository", target["target"]["repository"].removesuffix(".git")),
        macro("pinVersion", target["build"]["version"]),
        macro("pinDate", target["target"]["commit_date"][:10]),
        macro("pinModel", executor["model"]["id"]),
        # The executor bills a second, smaller model for its own internal calls;
        # tokens are priced per model, so the paper has to be able to name it.
        macro("pinExecutor", executor["cli"]["binary"]),
        macro("pinExecutorVersion", executor["cli"]["version"]),
        macro("pinJdk", str(environment["toolchain"]["jdk_major"])),
        macro("pinServices", str(len(environment["services"]))),
        macro("pinServicesWord", spelled(len(environment["services"]))),
        macro("pricesCaptured", summary["pricing_captured_on"]),
        macro("budgetTurns", str(executor["budget"]["max_turns"])),
        macro("budgetWallClock", str(int(executor["budget"]["wall_clock_seconds"]))),
        macro("budgetCost", f"{executor['budget']['max_cost_usd']:.2f}"),
        macro("changeRequestCount", str(change_requests)),
        "",
        "% --- the run set these numbers come from ---",
        macro("runLabel", "PILOT" if summary["is_pilot"] else "full run"),
        macro("runIsPilot", "true" if summary["is_pilot"] else "false"),
        macro("runCells", str(summary["cells"])),
        macro("runCounted", str(summary["counted"])),
        macro("runExcluded", str(summary["excluded"])),
        macro("runSeeds", str(summary["seeds"])),
        macro("runChangeRequests", str(len(summary["change_requests"]))),
        macro("runArms", str(len(summary["arms"]))),
        macro("runFrontier", ", ".join(summary["pareto_frontier"]).replace("_", "\\_")),
        # When the runs were made, by UTC calendar day, so the paper can date
        # its apparatus. Absent from summaries written before it was recorded.
        *run_window_macros(summary.get("run_window") or {}),
        *set_aside_macros(summary),
        "",
        "% --- success-adjusted lifecycle cost, per arm ---",
    ]

    total_spend = 0.0
    for entry in summary["salc"]:
        name = ARM_MACRO.get(entry["arm"])
        if name is None:
            continue
        total_spend += entry["total_cost_usd"]
        spread = entry["distributions"]
        lines += [
            macro(f"salc{name}", money(entry["salc_usd_per_verified"])),
            macro(f"verified{name}", str(entry["verified"])),
            macro(f"cells{name}", str(entry["cells_counted"])),
            macro(f"successRate{name}", f"{entry['success_rate'] * 100:.0f}"),
            macro(f"cost{name}", money(spread["cost_usd"]["median"])),
            macro(f"costIqrLow{name}", money(spread["cost_usd"]["q1"])),
            macro(f"costIqrHigh{name}", money(spread["cost_usd"]["q3"])),
            macro(f"tokens{name}", whole(spread["total_tokens"]["median"])),
            macro(f"reasoning{name}", whole(spread["reasoning_tokens"]["median"])),
            macro(f"turns{name}", whole(spread["turns"]["median"])),
            macro(f"wall{name}", whole(spread["wall_time_seconds"]["median"])),
            macro(f"spread{name}", f"{spread['cost_usd']['spread']:.1f}"),
        ]
    lines.append(macro("runTotalSpend", f"{total_spend:.2f}"))

    # Relative interquartile range: the spread as a fraction of the median, which
    # is what makes two arms at different price points comparable on variability.
    for entry in summary["salc"]:
        name = ARM_MACRO.get(entry["arm"])
        spread = entry["distributions"]["cost_usd"]
        median = spread.get("median") or 0.0
        # Older summaries carry the quartiles without the range between them.
        iqr = spread.get("iqr", spread.get("q3", 0.0) - spread.get("q1", 0.0))
        if name and median:
            lines.append(macro(f"relIqr{name}", f"{iqr / median:.2f}"))

    lines += ["", "% --- which differences the run supports ---"]
    for gap in summary.get("cost_gaps", []):
        pair = f"{ARM_MACRO.get(gap['cheaper'], '')}Vs{ARM_MACRO.get(gap['dearer'], '')}"
        if "Vs" in pair and pair != "Vs":
            lines += [
                macro(f"costGap{pair}", money(gap["gap_usd"])),
                macro(f"costRatio{pair}", f"{gap['ratio']:.1f}" if gap["ratio"] else "--"),
                macro(f"costClears{pair}", "true" if gap["clears"] else "false"),
            ]
    success = summary.get("success_gaps", [])
    established = [gap for gap in success if gap["clears"]]
    widest_cells = max((gap["cells"] for gap in success), default=0)
    seed_spread = max((gap["widest_within_arm_spread"] for gap in success), default=0.0)
    lines += [
        macro("successGapsEstablished", str(len(established))),
        macro("successGapWidest", str(widest_cells)),
        macro("successSeedSpread", f"{seed_spread * 100:.0f}"),
    ]

    review = summary.get("review") or {}
    if review.get("measured"):
        lines += ["", "% --- the review study and the rate sweep ---"]
        rates = review["rates"]
        rate_macro = {"0": "Zero", "60": "Sixty", "120": "OneTwenty", "180": "OneEighty"}
        for arm, entry in review["arms"].items():
            name = ARM_MACRO.get(arm)
            if not name or entry["median_minutes"] is None:
                continue
            lines.append(macro(f"reviewMinutes{name}", f"{entry['median_minutes']:.2f}"))
        for rate in rates:
            suffix = rate_macro.get(rate, rate)
            for arm, value in review["salc_by_rate"][rate].items():
                name = ARM_MACRO.get(arm)
                if name and value is not None:
                    lines.append(macro(f"salc{name}At{suffix}", money(value)))
            order = review["ordering_by_rate"][rate]
            # Protocol names, not code identifiers: the paper prints this line.
            rendered = " $<$ ".join(
                review["arms"].get(arm, {}).get("protocol", arm).replace("_", "\\_")
                for arm in order
            )
            lines.append(macro(f"orderingAt{suffix}", rendered))
        changes = review["ordering_changes_at_rate"]
        lines.append(macro("orderingChangesAt", changes if changes else "--"))
        lines.append(macro("reviewRates", ", ".join(f"\\${rate}" for rate in rates if rate != "0")))
        # The rates themselves, so prose never types one either.
        for rate in rates:
            lines.append(macro(f"reviewRate{rate_macro.get(rate, rate)}", rate))
        # How far the review term outweighs model cost once it is priced at all.
        shares = []
        for entry in summary["salc"]:
            minutes = review["arms"].get(entry["arm"], {}).get("median_minutes")
            if minutes and entry["model_cost_usd"]:
                human = 120.0 * (minutes * entry["cells_counted"] / 60.0)
                shares.append(human / entry["model_cost_usd"])
        # The rate at which the imputed review term equals model cost.
        crossovers = []
        for entry in summary["salc"]:
            minutes = review["arms"].get(entry["arm"], {}).get("median_minutes")
            if minutes and entry["model_cost_usd"]:
                hours = minutes * entry["cells_counted"] / 60.0
                crossovers.append(entry["model_cost_usd"] / hours)
        if crossovers:
            lines += [
                macro("crossoverLow", f"{min(crossovers):.0f}"),
                macro("crossoverHigh", f"{max(crossovers):.0f}"),
            ]
        if shares:
            lines += [
                macro("humanOverModelLow", f"{min(shares):.0f}"),
                macro("humanOverModelHigh", f"{max(shares):.0f}"),
            ]
        study = review.get("study") or {}
        lines += [
            macro("reviewItems", str(study.get("items_sampled", "--"))),
            macro("reviewItemsPerArm", str(study.get("items_per_arm", "--"))),
            macro("reviewItemsPerArmWord", spelled(study.get("items_per_arm") or 0).lower()),
            macro("reviewReviewers", str(study.get("reviewers", "--"))),
        ]

    boot = summary.get("bootstrap") or {}
    if boot:
        lines += ["", "% --- clustered bootstrap: effect sizes with intervals ---"]
        lines += [
            macro("bootResamples", f"{boot['resamples']:,}".replace(",", "\\,")),
            macro("bootSeed", str(boot["seed"])),
            macro("ciLevel", "95"),
        ]
        for arm, entry in boot["arms"].items():
            name = ARM_MACRO.get(arm)
            if not name:
                continue
            lines.append(macro(f"protocol{name}", entry["protocol"]))
            for key, prefix in (
                ("mean_cost", "cost"),
                ("adjusted_cost", "adj"),
                ("success_rate", "rate"),
            ):
                interval = entry.get(key)
                if not interval:
                    continue
                digits = 3 if key == "success_rate" else 2
                lines += [
                    macro(f"{prefix}Point{name}", f"{interval['point']:.{digits}f}"),
                    macro(f"{prefix}Low{name}", f"{interval['ci_low']:.{digits}f}"),
                    macro(f"{prefix}High{name}", f"{interval['ci_high']:.{digits}f}"),
                ]
            spread = entry.get("within_task_spread") or {}
            if spread.get("median_ratio"):
                lines += [
                    macro(f"withinTask{name}", f"{spread['median_ratio']:.2f}"),
                    macro(f"withinTaskMax{name}", f"{spread['max_ratio']:.2f}"),
                ]
        separated = 0
        for pair in boot["pairs"]:
            top = ARM_MACRO.get(pair["dearer"])
            bottom = ARM_MACRO.get(pair["cheaper"])
            if not top or not bottom:
                continue
            key = f"{top}Vs{bottom}"
            for field, prefix in (("cost_ratio", "ratioCost"), ("adjusted_ratio", "ratioAdj")):
                interval = pair.get(field)
                if interval:
                    lines += [
                        macro(f"{prefix}{key}", f"{interval['point']:.2f}"),
                        macro(f"{prefix}Low{key}", f"{interval['ci_low']:.2f}"),
                        macro(f"{prefix}High{key}", f"{interval['ci_high']:.2f}"),
                    ]
            if pair.get("success_separated"):
                separated += 1
        lines.append(macro("successSeparatedPairs", str(separated)))
        lines.append(macro("bootPairs", str(len(boot["pairs"]))))

    # What the minified protocol actually achieved on the prompt, as opposed to
    # what "compression" would suggest.
    prompts = {}
    for entry in summary["salc"]:
        name = ARM_MACRO.get(entry["arm"])
        median = entry["distributions"].get("input_tokens", {}).get("median")
        if name and median:
            prompts[name] = median
            lines.append(macro(f"promptTokens{name}", whole(median)))
    if prompts.get("Compressed") and prompts.get("Baseline"):
        ratio = prompts["Compressed"] / prompts["Baseline"]
        lines.append(macro("promptRetention", f"{ratio:.2f}"))
        lines.append(macro("promptReduction", f"{(1 - ratio) * 100:.0f}"))

    billed = summary.get("models_billed") or []
    if len(billed) > 1:
        lines += [
            macro("pinMainModel", billed[0]["model"]),
            macro("pinInternalModel", billed[1]["model"]),
            macro("internalModelShare", f"{billed[1]['share'] * 100:.1f}"),
        ]

    # What typing alone adds, in the currencies the paper quotes.
    per_arm = {entry["arm"]: entry["distributions"] for entry in summary["salc"]}
    if "baseline" in per_arm and "lcir_no_ast" in per_arm:
        base, typed = per_arm["baseline"], per_arm["lcir_no_ast"]
        for measure, name in (("total_tokens", "Tokens"), ("turns", "Turns")):
            low, high = base[measure]["median"], typed[measure]["median"]
            if low:
                lines.append(macro(f"typingAdds{name}", f"{(high / low - 1) * 100:.0f}"))

    neutral = summary.get("cache_neutral") or {}
    if neutral.get("pairs"):
        lines += ["", "% --- the same comparison with the caching discount removed ---"]
        for pair in neutral["pairs"]:
            top, bottom = ARM_MACRO.get(pair["dearer"]), ARM_MACRO.get(pair["cheaper"])
            if top and bottom and pair.get("ratio"):
                interval = pair["ratio"]
                lines += [
                    macro(f"neutralRatio{top}Vs{bottom}", f"{interval['point']:.2f}"),
                    macro(f"neutralLow{top}Vs{bottom}", f"{interval['ci_low']:.2f}"),
                    macro(f"neutralHigh{top}Vs{bottom}", f"{interval['ci_high']:.2f}"),
                ]
        moved = [p for p in neutral["pairs"] if p["separated"]]
        lines.append(macro("neutralSeparated", str(len(moved))))

    # How much of the cost the caching discount was actually saving.
    ratios = []
    for entry in summary["salc"]:
        arm = entry["arm"]
        billed = entry["distributions"]["cost_usd"]["median"]
        neutral_arm = (neutral.get("arms") or {}).get(arm, {}).get("adjusted_cost")
        adjusted = entry.get("salc_usd_per_verified")
        if neutral_arm and adjusted:
            ratios.append(neutral_arm["point"] / adjusted)
    if ratios:
        lines.append(macro("cacheDiscountFactor", f"{sum(ratios) / len(ratios):.1f}"))

    lines += ["", "% --- why bundle assembly failed ---"]
    taxonomy = summary.get("bundle_assembly_failures", [])
    failed = sum(entry["bundles_failed"] for entry in taxonomy)
    structural = sum(entry["failed_for_structural_reasons_only"] for entry in taxonomy)
    tier_cells = 0
    for index in summary["governance"]:
        for component in index["components"]:
            if component["component"] == "tier_approval":
                tier_cells = max(tier_cells, component.get("cells_applicable", 0))
    lines += [
        macro("assemblyFailures", str(failed)),
        macro("assemblyStructural", str(structural)),
        macro("assemblyOther", str(failed - structural)),
        macro("tierCells", str(tier_cells)),
    ]

    lines += ["", "% --- governance completeness, per arm and component ---"]
    for index in summary["governance"]:
        name = ARM_MACRO.get(index["arm"])
        if name is None:
            continue
        lines.append(
            macro(
                f"gci{name}",
                "not observable" if index["index"] is None else f"{index['index']:.2f}",
            )
        )
        for component in index["components"]:
            suffix = COMPONENT_MACRO.get(component["component"])
            if suffix is None:
                continue
            lines.append(
                macro(f"gci{name}{suffix}", fraction(component["value"], component["state"]))
            )

    lines += [
        "",
        "% --- the ratio the pilot's cost profile turns on ---",
        macro(
            "irPremium",
            _ratio(summary, "lcir", "baseline"),
        ),
        macro(
            "ablationPremium",
            _ratio(summary, "lcir_no_ast", "baseline"),
        ),
    ]
    return lines


def _ratio(summary: dict, arm: str, against: str) -> str:
    """One arm's median cost as a multiple of another's."""
    costs = {
        entry["arm"]: entry["distributions"]["cost_usd"]["median"] for entry in summary["salc"]
    }
    if arm not in costs or against not in costs or not costs[against]:
        return "\\todo{not measured}"
    return f"{costs[arm] / costs[against]:.1f}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, default=Path("data") / "eval-summary.json")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    arguments = parser.parse_args(argv)

    if not arguments.summary.exists():
        print(f"no evaluation summary at {arguments.summary}; run make eval first")
        return 1
    summary = json.loads(arguments.summary.read_text())
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text("\n".join(build(summary)) + "\n")
    label = records_module.PILOT_LABEL if summary["is_pilot"] else records_module.FULL_LABEL
    print(f"wrote {arguments.output} from {arguments.summary} ({label})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
