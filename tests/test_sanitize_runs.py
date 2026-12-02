"""The sanitizer that makes the run records fit to publish."""

import json
import sys
from pathlib import Path

from pipelines.common import locks

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "infra"))

import sanitize_runs  # noqa: E402  - the sanitizer is a script, not a package

#: Where a checkout once was, made up: not this checkout, and under no real home.
MOVED_ROOT = "/Users/someone/old-place/compiled-sdlc"


def a_cell(runs: Path, name: str, root: str, *, under: str = "") -> Path:
    cell = runs / under / name if under else runs / name
    cell.mkdir(parents=True)
    init = {"type": "system", "subtype": "init", "cwd": f"{root}/runs/{name}/workspace"}
    later = {"type": "assistant", "text": f"edited {root}/runs/{name}/workspace/App.java"}
    (cell / "transcript.jsonl").write_text(json.dumps(init) + "\n" + json.dumps(later) + "\n")
    (cell / "record.json").write_text(json.dumps({"cell": name}))
    return cell


def test_the_recorded_root_is_learned_from_the_transcripts(tmp_path):
    a_cell(tmp_path, "CR-101__baseline__seed1", MOVED_ROOT)
    a_cell(tmp_path, "CR-101__lcir__seed1", MOVED_ROOT, under="pilot-revision-1")
    assert sanitize_runs.recorded_roots(tmp_path) == {MOVED_ROOT}


def test_a_moved_checkout_still_writes_its_old_root_as_the_placeholder(tmp_path):
    runs = tmp_path / "runs"
    a_cell(runs, "CR-101__baseline__seed1", MOVED_ROOT)
    out = tmp_path / "out" / "runs"
    assert str(locks.REPO_ROOT) != MOVED_ROOT
    assert sanitize_runs.main(["--runs", str(runs), "--out", str(out)]) == 0
    text = (out / "CR-101__baseline__seed1" / "transcript.jsonl").read_text()
    assert "/REPO/runs/CR-101__baseline__seed1/workspace" in text
    assert MOVED_ROOT not in text and "/HOME/old-place" not in text


def test_a_working_directory_outside_its_cell_teaches_no_root(tmp_path):
    cell = a_cell(tmp_path, "CR-101__baseline__seed1", MOVED_ROOT)
    init = {"type": "system", "subtype": "init", "cwd": "/Users/someone/elsewhere"}
    (cell / "transcript.jsonl").write_text(json.dumps(init) + "\n")
    assert sanitize_runs.recorded_roots(tmp_path) == set()
