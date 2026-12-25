"""rustfence - static audit of Rust unsafe blocks and FFI boundaries.

Zero dependencies. Scans .rs source for unsafe blocks without SAFETY comments,
raw pointer dereferences, transmute, static mut, extern FFI without panic guards,
and unwrap in library code. Evidence-based: file:line + raw line. Two formats
share one Report.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Rule:
    id: str
    pattern: re.Pattern
    title: str
    severity: str
    why: str


RULES: tuple[Rule, ...] = (
    Rule("RF001", re.compile(r"\bunsafe\s*\{"), "unsafe block", "medium",
         "unsafe block requires a SAFETY: comment explaining the invariant"),
    Rule("RF002", re.compile(r"\*\s*\w+\s*(?:=|\.|;)|\*\s*\(?\w+ as \*mut"), "raw pointer deref", "high",
         "raw pointer dereference must be proven non-null and aligned"),
    Rule("RF003", re.compile(r"mem::transmute\s*(::|\()|transmute_copy"), "transmute", "high",
         "transmute bypasses type safety; size equality must be proven"),
    Rule("RF004", re.compile(r"\bstatic\s+mut\b"), "mutable static", "high",
         "static mut is being deprecated; prefer Atomic or Mutex"),
    Rule("RF005", re.compile(r"extern\s+\"C\"\s*(?:\{|fn\b)"), "FFI boundary", "medium",
         "extern C calls can unwind across FFI; use catch_unwind at boundary"),
    Rule("RF006", re.compile(r"\.unwrap\(\)|\.expect\("), "panic in library", "low",
         "unwrap/expect can panic; avoid on untrusted input in libraries"),
    Rule("RF007", re.compile(r"MaybeUninit|assume_init"), "uninitialized memory", "medium",
         "assume_init on uninitialized bytes is UB"),
)

SAFETY_RE = re.compile(r"SAFETY\s*:", re.I)
SKIP_DIRS = {".git", "target", "node_modules", "__pycache__", ".venv"}
SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


@dataclass(frozen=True)
class Finding:
    source: str
    line: int
    rule: str
    title: str
    severity: str
    why: str
    evidence: str

    def as_dict(self) -> dict:
        return {"source": self.source, "line": self.line, "rule": self.rule,
                "title": self.title, "severity": self.severity, "why": self.why,
                "evidence": self.evidence}


@dataclass
class Report:
    findings: list[Finding] = field(default_factory=list)
    files_scanned: int = 0
    notes: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def sorted(self) -> list[Finding]:
        return sorted(self.findings, key=lambda f: (SEV_ORDER[f.severity], f.source, f.line))

    def as_dict(self) -> dict:
        return {"findings": [f.as_dict() for f in self.sorted()],
                "finding_count": len(self.findings), "files_scanned": self.files_scanned,
                "notes": self.notes, "errors": self.errors}


def scan_text(text: str, source: str) -> list[Finding]:
    lines = text.splitlines()
    out: list[Finding] = []
    for lineno, line in enumerate(lines, 1):
        for rule in RULES:
            if not rule.pattern.search(line):
                continue
            # RF001: a SAFETY comment on this or the preceding line satisfies the contract.
            if rule.id == "RF001":
                ctx = line + " " + (lines[lineno - 2] if lineno >= 2 else "")
                if SAFETY_RE.search(ctx):
                    continue
            out.append(Finding(source=source, line=lineno, rule=rule.id,
                               title=rule.title, severity=rule.severity,
                               why=rule.why, evidence=line.strip()[:200]))
    return out


def scan_path(root: str) -> Report:
    rep = Report()
    if not os.path.exists(root):
        rep.errors.append(f"{root}: path does not exist")
        return rep
    if os.path.isfile(root):
        files, base = [root], os.path.dirname(root) or "."
    else:
        files, base = [], root
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in filenames:
                if name.lower().endswith(".rs"):
                    files.append(os.path.join(dirpath, name))
    for path in sorted(files):
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError as exc:
            rep.errors.append(f"{path}: {exc}")
            continue
        rep.files_scanned += 1
        rel = os.path.relpath(path, base).replace("\\", "/")
        rep.findings.extend(scan_text(text, rel))
    if not rep.findings:
        rep.notes.append("no unsafe-pattern hit; this is a textual audit, not a compiler/UB check")
    else:
        rep.notes.append("findings are review candidates; safe code can be flagged and unsafe code can hide")
    return rep


def render_text(rep: Report) -> str:
    lines = ["rustfence report", f"  files scanned : {rep.files_scanned}",
             f"  findings      : {len(rep.findings)}"]
    for f in rep.sorted():
        lines.append(f"  [{f.severity:<8}] {f.rule} {f.source}:{f.line} {f.title}")
        lines.append(f"             evidence: {f.evidence}")
    for n in rep.notes:
        lines.append(f"  note: {n}")
    for e in rep.errors:
        lines.append(f"  error: {e}")
    return "\n".join(lines)
