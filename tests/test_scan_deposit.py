"""The leak scan that gates the deposit and any archive handed to someone else."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "infra"))

import scan_deposit  # noqa: E402  - the scan is a script, not a package


def test_a_clean_tree_passes(tmp_path):
    (tmp_path / "main.tex").write_text("Nothing about the machine here.\n")
    assert scan_deposit.main(["scan", str(tmp_path)]) == 0


def test_an_address_is_a_leak(tmp_path):
    (tmp_path / "main.tex").write_text("written by someone@university.example.org\n")
    scanned, leaks = scan_deposit.scan(tmp_path)
    assert scanned == 1
    assert leaks == [("main.tex", "e-mail address")]


def test_a_bibliography_is_scanned(tmp_path):
    (tmp_path / "references.bib").write_text("@misc{x, note = {/Users/someone/notes}}\n")
    _, leaks = scan_deposit.scan(tmp_path)
    assert leaks == [("references.bib", "absolute home path")]


def test_allow_exempts_exactly_one_address(tmp_path):
    (tmp_path / "main.tex").write_text("{author@university.example.org}\n")
    assert (
        scan_deposit.main(["scan", str(tmp_path), "--allow", "author@university.example.org"]) == 0
    )


def test_allow_does_not_exempt_another_address(tmp_path):
    (tmp_path / "main.tex").write_text(
        "author@university.example.org other@elsewhere.example.net\n"
    )
    assert (
        scan_deposit.main(["scan", str(tmp_path), "--allow", "author@university.example.org"]) == 1
    )


def test_allow_does_not_exempt_a_path(tmp_path):
    (tmp_path / "main.tex").write_text("author@university.example.org /home/someone\n")
    assert (
        scan_deposit.main(["scan", str(tmp_path), "--allow", "author@university.example.org"]) == 1
    )


def test_allow_without_a_value_is_refused(tmp_path):
    assert scan_deposit.main(["scan", str(tmp_path), "--allow"]) == 2


def test_a_key_is_a_credential(tmp_path):
    (tmp_path / "notes.md").write_text("export KEY=sk-abcdefghij0123456789\n")
    _, leaks = scan_deposit.scan(tmp_path)
    assert leaks == [("notes.md", "credential")]


def test_a_hyphenated_word_ending_in_sk_is_not_a_credential(tmp_path):
    (tmp_path / "main.tex").write_text("voided because of a task-instruction defect\n")
    _, leaks = scan_deposit.scan(tmp_path)
    assert leaks == []
