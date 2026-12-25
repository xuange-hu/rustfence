"""CLI for rustfence."""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import render_text, scan_path, scan_text


DEMO_RS = r'''use std::mem;
static mut COUNTER: u32 = 0;

pub extern "C" fn from_c(ptr: *mut u8) -> i32 {
    let v = *ptr;
    unsafe { *ptr = v + 1; }
    let x: i64 = mem::transmute(v as u32);
    x as i32
}

// SAFETY: index is bounds-checked above
unsafe { do_unsafe_thing(); }
'''


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="rustfence", description="Rust unsafe/FFI boundary audit")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("path")
    s.add_argument("--format", choices=("text", "json"), default="text")
    s.add_argument("--fail-on", choices=("critical", "high", "medium", "low", "none"), default="none")
    d = sub.add_parser("demo")
    d.add_argument("--dir", required=True)
    d.add_argument("--format", choices=("text", "json"), default="text")
    d.add_argument("--fail-on", choices=("critical", "high", "medium", "low", "none"), default="none")
    args = p.parse_args(argv)

    if args.cmd == "demo":
        os.makedirs(args.dir, exist_ok=True)
        with open(os.path.join(args.dir, "lib.rs"), "w", encoding="utf-8") as fh:
            fh.write(DEMO_RS)
        args.path = args.dir

    rep = scan_path(args.path)
    if args.format == "json":
        print(json.dumps(rep.as_dict(), ensure_ascii=False, indent=2))
    else:
        print(render_text(rep))
    if rep.errors:
        return 2
    if getattr(args, "fail_on", "none") != "none":
        rank = ("critical", "high", "medium", "low")
        threshold = rank.index(args.fail_on)
        if any(rank.index(f.severity) <= threshold for f in rep.findings):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
