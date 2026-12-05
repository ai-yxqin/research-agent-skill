#!/usr/bin/env python3
"""LaTeX & BibTeX manuscript consistency auditor (EXP-10 / Rule-Manuscript-Lint).

Uses only the Python standard library to check:
  1. Bidirectional \\cite <-> .bib key alignment.
  2. \\ref / \\eqref / \\autoref / \\cref <-> \\label alignment.
  3. Existing & non-empty \\includegraphics targets (optional --check-figs).
  4. Forbidden internal codenames or stale numbers (--forbid / --forbid-file).
  5. Suspicious non-ASCII typography such as em-dashes or curly quotes (--check-unicode).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

CITE_RE = re.compile(r"\\(?:[cC]ite\w*|parencite|textcite|nocite)\*?(?:\[[^\]]*\])*\{([^}]+)\}")
LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
REF_RE = re.compile(r"\\(?:ref|eqref|autoref|cref|Cref|pageref)\{([^}]+)\}")
FIG_RE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")
BIB_ENTRY_RE = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,", re.IGNORECASE)

FIG_EXTENSIONS = (".pdf", ".png", ".jpg", ".jpeg", ".eps")
SUSPICIOUS_UNICODE = {
    "\u2014": "em-dash (—)",
    "\u2013": "en-dash (–)",
    "\u201c": "left curly double quote (“)",
    "\u201d": "right curly double quote (”)",
    "\u2018": "left curly single quote (‘)",
    "\u2019": "right curly single quote (’)",
    "\u00a0": "non-breaking space",
}


def strip_latex_comments(line: str) -> str:
    """Remove unescaped LaTeX comments (%) from a single line."""
    for idx, ch in enumerate(line):
        if ch == "%":
            backslashes = 0
            pos = idx - 1
            while pos >= 0 and line[pos] == "\\":
                backslashes += 1
                pos -= 1
            if backslashes % 2 == 0:
                return line[:idx]
    return line


def load_forbidden_terms(inline_terms: list[str] | None, forbid_file: str | None) -> list[str]:
    """Combine CLI --forbid terms and newline-delimited terms from --forbid-file."""
    terms: list[str] = []
    if inline_terms:
        for item in inline_terms:
            cleaned = item.strip()
            if cleaned and cleaned not in terms:
                terms.append(cleaned)
    if forbid_file:
        path = Path(forbid_file)
        if not path.is_file():
            raise FileNotFoundError(f"--forbid-file not found: {path}")
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            stripped = raw_line.strip()
            if stripped and not stripped.startswith("#") and stripped not in terms:
                terms.append(stripped)
    return terms


def collect_bib_keys(bib_paths: list[Path]) -> set[str]:
    """Parse entry keys from one or more .bib files."""
    keys: set[str] = set()
    for bib in bib_paths:
        text = bib.read_text(encoding="utf-8", errors="replace")
        for match in BIB_ENTRY_RE.finditer(text):
            key = match.group(1).strip()
            if key and not key.lower().startswith("comment"):
                keys.add(key)
    return keys


def resolve_figure_target(tex_dir: Path, tex_file: Path, raw_target: str) -> Path | None:
    """Resolve an \\includegraphics path relative to tex_file or tex_dir."""
    candidates: list[Path] = []
    rel_target = Path(raw_target.strip())
    search_roots = [tex_file.parent, tex_dir]

    for base in search_roots:
        direct = base / rel_target
        candidates.append(direct)
        if not rel_target.suffix:
            for ext in FIG_EXTENSIONS:
                candidates.append(base / f"{rel_target}{ext}")

    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def audit_manuscript(
    tex_dir: Path,
    bib_paths: list[Path],
    forbidden_terms: list[str],
    check_figs: bool,
    check_unicode: bool,
) -> dict[str, Any]:
    """Run all static checks across .tex and .bib files under tex_dir."""
    tex_files = sorted(tex_dir.rglob("*.tex"))
    bib_keys = collect_bib_keys(bib_paths)

    cited_keys: set[str] = set()
    defined_labels: set[str] = set()
    referenced_keys: set[str] = set()
    missing_citations: list[dict[str, Any]] = []
    missing_refs: list[dict[str, Any]] = []
    figure_issues: list[dict[str, Any]] = []
    forbidden_hits: list[dict[str, Any]] = []
    unicode_hits: list[dict[str, Any]] = []

    for tex_file in tex_files:
        rel_tex = tex_file.relative_to(tex_dir).as_posix()
        lines = tex_file.read_text(encoding="utf-8", errors="replace").splitlines()
        for lineno, raw_line in enumerate(lines, start=1):
            clean_line = strip_latex_comments(raw_line)
            if not clean_line.strip():
                continue

            for m in CITE_RE.finditer(clean_line):
                for key in m.group(1).split(","):
                    k = key.strip()
                    if k:
                        cited_keys.add(k)
                        if bib_paths and k not in bib_keys:
                            missing_citations.append({"file": rel_tex, "line": lineno, "key": k})

            for m in LABEL_RE.finditer(clean_line):
                lbl = m.group(1).strip()
                if lbl:
                    defined_labels.add(lbl)

            for m in REF_RE.finditer(clean_line):
                for key in m.group(1).split(","):
                    k = key.strip()
                    if k:
                        referenced_keys.add(k)

            if check_figs:
                for m in FIG_RE.finditer(clean_line):
                    target = m.group(1).strip()
                    resolved = resolve_figure_target(tex_dir, tex_file, target)
                    if resolved is None:
                        figure_issues.append(
                            {"file": rel_tex, "line": lineno, "target": target, "issue": "missing_file"}
                        )
                    elif resolved.stat().st_size == 0:
                        figure_issues.append(
                            {"file": rel_tex, "line": lineno, "target": target, "issue": "zero_byte_file"}
                        )

            for term in forbidden_terms:
                if term in clean_line:
                    forbidden_hits.append({"file": rel_tex, "line": lineno, "term": term})

            if check_unicode:
                for ch, desc in SUSPICIOUS_UNICODE.items():
                    if ch in clean_line:
                        unicode_hits.append({"file": rel_tex, "line": lineno, "char": desc})

    # Second pass validation for refs (labels can be defined later in the document).
    if referenced_keys:
        for tex_file in tex_files:
            rel_tex = tex_file.relative_to(tex_dir).as_posix()
            lines = tex_file.read_text(encoding="utf-8", errors="replace").splitlines()
            for lineno, raw_line in enumerate(lines, start=1):
                clean_line = strip_latex_comments(raw_line)
                for m in REF_RE.finditer(clean_line):
                    for key in m.group(1).split(","):
                        k = key.strip()
                        if k and k not in defined_labels:
                            missing_refs.append({"file": rel_tex, "line": lineno, "key": k})

    uncited_bib_keys = sorted(bib_keys - cited_keys) if bib_paths else []
    total_issues = (
        len(missing_citations)
        + len(uncited_bib_keys)
        + len(missing_refs)
        + len(figure_issues)
        + len(forbidden_hits)
        + len(unicode_hits)
    )

    return {
        "tex_dir": str(tex_dir.resolve()),
        "tex_files_scanned": len(tex_files),
        "bib_files_scanned": [str(b) for b in bib_paths],
        "stats": {
            "bib_entries": len(bib_keys),
            "unique_cited_keys": len(cited_keys),
            "defined_labels": len(defined_labels),
            "unique_ref_keys": len(referenced_keys),
            "total_issues": total_issues,
        },
        "issues": {
            "missing_citations": missing_citations,
            "uncited_bib_keys": uncited_bib_keys,
            "missing_refs": missing_refs,
            "figure_issues": figure_issues,
            "forbidden_hits": forbidden_hits,
            "unicode_hits": unicode_hits,
        },
    }


def render_text_report(report: dict[str, Any]) -> str:
    """Format audit results as a concise human-readable report."""
    st = report["stats"]
    iss = report["issues"]
    lines = [
        f"LaTeX Audit Summary ({report['tex_dir']})",
        f"  .tex files: {report['tex_files_scanned']} | .bib files: {len(report['bib_files_scanned'])}",
        f"  Bib entries: {st['bib_entries']} | Cited keys: {st['unique_cited_keys']}",
        f"  Labels: {st['defined_labels']} | Referenced keys: {st['unique_ref_keys']}",
        f"  Total issues: {st['total_issues']}",
    ]
    sections = [
        ("Missing citations (not in .bib)", iss["missing_citations"]),
        ("Missing cross-references (no \\label)", iss["missing_refs"]),
        ("Figure issues", iss["figure_issues"]),
        ("Forbidden term hits", iss["forbidden_hits"]),
        ("Suspicious Unicode typography", iss["unicode_hits"]),
    ]
    for title, items in sections:
        if items:
            lines.append(f"\n[{title}] ({len(items)})")
            for item in items:
                detail = item.get("key") or item.get("target") or item.get("term") or item.get("char")
                extra = f" ({item['issue']})" if "issue" in item else ""
                lines.append(f"  - {item['file']}:{item['line']} -> {detail}{extra}")

    if iss["uncited_bib_keys"]:
        lines.append(f"\n[Uncited .bib entries] ({len(iss['uncited_bib_keys'])})")
        for key in iss["uncited_bib_keys"]:
            lines.append(f"  - {key}")

    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Audit LaTeX/BibTeX citations, cross-refs, figures, and forbidden terms (stdlib only)."
    )
    parser.add_argument("--tex-dir", required=True, help="Directory containing .tex manuscript files.")
    parser.add_argument("--bib", action="append", help="Path to .bib file (auto-discovers *.bib if omitted).")
    parser.add_argument("--forbid", action="append", help="Forbidden term/codename (repeatable).")
    parser.add_argument("--forbid-file", help="Path to newline-delimited forbidden terms file.")
    parser.add_argument("--check-figs", action="store_true", help="Verify \\includegraphics targets exist and are non-empty.")
    parser.add_argument("--check-unicode", action="store_true", help="Flag stray Unicode dashes, curly quotes, or NBSP.")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 if any issue is found.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON instead of text.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    tex_dir = Path(args.tex_dir)
    if not tex_dir.is_dir():
        print(f"Error: --tex-dir is not an existing directory: {tex_dir}", file=sys.stderr)
        return 2

    if args.bib:
        bib_paths = [Path(b) for b in args.bib]
        for bp in bib_paths:
            if not bp.is_file():
                print(f"Error: --bib file not found: {bp}", file=sys.stderr)
                return 2
    else:
        bib_paths = sorted(tex_dir.rglob("*.bib"))

    try:
        forbidden_terms = load_forbidden_terms(args.forbid, args.forbid_file)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    report = audit_manuscript(
        tex_dir=tex_dir,
        bib_paths=bib_paths,
        forbidden_terms=forbidden_terms,
        check_figs=args.check_figs,
        check_unicode=args.check_unicode,
    )

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_text_report(report))

    if args.strict and report["stats"]["total_issues"] > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
