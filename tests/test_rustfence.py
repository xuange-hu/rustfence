import json
import subprocess
import sys

from rustfence import RULES, render_text, scan_path, scan_text


BAD_RS = r'''static mut G: u32 = 0;
extern "C" fn f(ptr: *mut u8) {
    let v = *ptr;
    unsafe { mem::transmute::<u32, i32>(v); }
    let x = MaybeUninit::<u32>::uninit();
    x.assume_init();
}
'''


def test_rules_unique():
    assert len({r.id for r in RULES}) == len(RULES)


def test_scan_text_flags_all():
    fs = scan_text(BAD_RS, "lib.rs")
    codes = {f.rule for f in fs}
    assert {"RF002", "RF003", "RF004", "RF005", "RF007"} <= codes
    assert any(f.severity == "high" for f in fs)


def test_safety_comment_suppresses_rf001():
    with_note = "// SAFETY: pointer is valid\nunsafe { foo(); }\n"
    fs = scan_text(with_note, "x.rs")
    assert not any(f.rule == "RF001" for f in fs)
    without = "unsafe { foo(); }\n"
    assert any(f.rule == "RF001" for f in scan_text(without, "x.rs"))


def test_scan_path_only_rs(tmp_path):
    (tmp_path / "a.rs").write_text(BAD_RS, encoding="utf-8")
    (tmp_path / "b.txt").write_text("static mut X", encoding="utf-8")
    rep = scan_path(str(tmp_path))
    assert rep.files_scanned == 1


def test_empty_honest_note(tmp_path):
    rep = scan_path(str(tmp_path))
    assert rep.findings == []
    assert "not a compiler/UB check" in " ".join(rep.notes)


def test_two_formats(tmp_path):
    (tmp_path / "a.rs").write_text(BAD_RS, encoding="utf-8")
    rep = scan_path(str(tmp_path))
    data = rep.as_dict()
    text = render_text(rep)
    assert str(data["finding_count"]) in text
    for f in data["findings"]:
        assert f["rule"] in text and f["evidence"] in text


def test_cli_demo_and_gate(tmp_path):
    out = tmp_path / "demo"
    j = subprocess.run([sys.executable, "-m", "rustfence", "demo", "--dir", str(out), "--format", "json"],
                       capture_output=True, text=True)
    assert j.returncode == 0
    payload = json.loads(j.stdout)
    assert payload["finding_count"] >= 4
    gate = subprocess.run([sys.executable, "-m", "rustfence", "demo", "--dir", str(out / "d2"),
                           "--format", "text", "--fail-on", "high"], capture_output=True, text=True)
    assert gate.returncode == 1

def test_missing_path_reports_error_and_cli_exits_two(tmp_path):
    from rustfence.__main__ import main
    missing = str(tmp_path / "does-not-exist")
    assert scan_path(missing).errors
    assert main(["scan", missing]) == 2
