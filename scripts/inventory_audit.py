#!/usr/bin/env python3
"""Read-only experiment repository inventory auditor (EXP-01 / Rule-Audit-First).

Scans a research project directory using only the Python standard library to
catalog existing JSON metric files, checkpoint footprints, and directory
statuses before launching new GPU runs.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_METRIC_PATTERNS = ("metrics.json", "results.json", "status.json", "*metrics*.json")
DEFAULT_CKPT_EXTS = (".pt", ".pth", ".ckpt", ".safetensors", ".bin")
IGNORE_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".mypy_cache"}


def parse_csv_list(values: list[str] | None, defaults: tuple[str, ...]) -> tuple[str, ...]:
    """Flatten repeatable/comma-separated CLI flags into a deduplicated tuple."""
    if not values:
        return defaults
    items: list[str] = []
    for raw in values:
        for part in raw.split(","):
            cleaned = part.strip()
            if cleaned and cleaned not in items:
                items.append(cleaned)
    return tuple(items) if items else defaults


def format_bytes(num_bytes: int) -> str:
    """Format byte counts into human-readable units."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    for unit in ("KB", "MB", "GB", "TB"):
        num_bytes_f = num_bytes / 1024.0
        if num_bytes_f < 1024.0 or unit == "TB":
            return f"{num_bytes_f:.2f} {unit}"
        num_bytes = int(num_bytes_f)
    return f"{num_bytes} B"


def inspect_json_file(path: Path) -> dict[str, Any]:
    """Read a JSON file safely without crashing on malformed content."""
    info: dict[str, Any] = {
        "path": str(path),
        "size_bytes": path.stat().st_size,
        "valid": False,
        "top_keys": [],
        "error": None,
    }
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        info["valid"] = True
        if isinstance(data, dict):
            info["top_keys"] = sorted(data.keys())[:10]
        elif isinstance(data, list):
            info["top_keys"] = [f"<list:{len(data)}>"]
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        info["error"] = str(exc)
    return info


def matches_any_pattern(filename: str, patterns: tuple[str, ...]) -> bool:
    """Return True if filename matches any glob pattern (case-insensitive)."""
    lowered = filename.lower()
    return any(fnmatch.fnmatch(lowered, pat.lower()) for pat in patterns)


def classify_bucket(valid_metrics: int, invalid_metrics: int, ckpt_count: int) -> str:
    """Map observed artifacts to the 3-tier Audit-First classification."""
    if valid_metrics > 0:
        return "Direct Extract"
    if ckpt_count > 0:
        return "Zero-Retrain Eval"
    if invalid_metrics > 0:
        return "Corrupt/Partial"
    return "Missing / New Run"


def scan_repository(
    root: Path,
    metric_patterns: tuple[str, ...],
    ckpt_exts: tuple[str, ...],
    max_depth: int | None,
) -> dict[str, Any]:
    """Walk root read-only and summarize metrics and checkpoints per directory."""
    normalized_exts = tuple(e.lower() if e.startswith(".") else f".{e.lower()}" for e in ckpt_exts)
    buckets: dict[str, dict[str, Any]] = {}
    total_ckpt_bytes = 0
    total_ckpt_count = 0
    total_metric_files = 0
    corrupt_files: list[dict[str, Any]] = []

    root_resolved = root.resolve()
    for dirpath, dirnames, filenames in os.walk(root_resolved):
        current = Path(dirpath)
        rel = current.relative_to(root_resolved)
        depth = len(rel.parts)

        # Prune ignored directories and enforce optional max depth.
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS and not d.startswith("."))
        if max_depth is not None and depth >= max_depth:
            dirnames[:] = []

        rel_label = "." if rel == Path(".") else rel.as_posix()
        entry = {
            "directory": rel_label,
            "metric_files": [],
            "valid_metrics": 0,
            "invalid_metrics": 0,
            "ckpt_count": 0,
            "ckpt_bytes": 0,
            "classification": "Missing / New Run",
        }

        for name in sorted(filenames):
            fpath = current / name
            if not fpath.is_file():
                continue
            lower_name = name.lower()
            if matches_any_pattern(name, metric_patterns):
                info = inspect_json_file(fpath)
                info["rel_path"] = (rel / name).as_posix() if rel != Path(".") else name
                entry["metric_files"].append(info)
                total_metric_files += 1
                if info["valid"]:
                    entry["valid_metrics"] += 1
                else:
                    entry["invalid_metrics"] += 1
                    corrupt_files.append(info)
            elif any(lower_name.endswith(ext) for ext in normalized_exts):
                size = fpath.stat().st_size
                entry["ckpt_count"] += 1
                entry["ckpt_bytes"] += size
                total_ckpt_count += 1
                total_ckpt_bytes += size

        has_subdirs = len(dirnames) > 0
        has_artifacts = bool(entry["metric_files"] or entry["ckpt_count"] > 0)
        # Include leaf directories even when empty so missing runs remain visible.
        if has_artifacts or (not has_subdirs and rel != Path(".")):
            entry["classification"] = classify_bucket(
                entry["valid_metrics"],
                entry["invalid_metrics"],
                entry["ckpt_count"],
            )
            buckets[rel_label] = entry

    records = list(buckets.values())
    counts_by_class: dict[str, int] = {}
    for rec in records:
        cls = rec["classification"]
        counts_by_class[cls] = counts_by_class.get(cls, 0) + 1

    return {
        "root": str(root_resolved),
        "scanned_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "metric_patterns": list(metric_patterns),
        "checkpoint_extensions": list(normalized_exts),
        "summary": {
            "directories_listed": len(records),
            "total_metric_files": total_metric_files,
            "corrupt_metric_files": len(corrupt_files),
            "total_checkpoints": total_ckpt_count,
            "total_checkpoint_bytes": total_ckpt_bytes,
            "total_checkpoint_human": format_bytes(total_ckpt_bytes),
            "classification_counts": counts_by_class,
        },
        "directories": records,
        "corrupt_files": corrupt_files,
    }


def render_markdown(report: dict[str, Any]) -> str:
    """Format the inventory scan dictionary into a clean Markdown report."""
    s = report["summary"]
    lines = [
        "# Repository Inventory Audit",
        "",
        f"- **Root**: `{report['root']}`",
        f"- **Scanned (UTC)**: `{report['scanned_at_utc']}`",
        f"- **Directories Listed**: `{s['directories_listed']}`",
        f"- **Metric Files Found**: `{s['total_metric_files']}` (Corrupt/Invalid: `{s['corrupt_metric_files']}`)",
        f"- **Checkpoints Found**: `{s['total_checkpoints']}` ({s['total_checkpoint_human']})",
        "",
        "## Classification Breakdown",
        "",
    ]
    for cls, count in sorted(s["classification_counts"].items()):
        lines.append(f"- **{cls}**: `{count}`")

    lines.extend([
        "",
        "## Directory Details",
        "",
        "| Directory | Bucket | Valid JSON | Corrupt JSON | Checkpoints | Checkpoint Size | Sample Keys |",
        "|---|---|---|---|---:|---:|---|",
    ])
    for rec in report["directories"]:
        sample_keys: list[str] = []
        for mf in rec["metric_files"]:
            if mf["valid"] and mf["top_keys"]:
                sample_keys.extend(mf["top_keys"])
                break
        keys_str = ", ".join(sample_keys[:5]) if sample_keys else "—"
        lines.append(
            f"| `{rec['directory']}` | {rec['classification']} | {rec['valid_metrics']} | "
            f"{rec['invalid_metrics']} | {rec['ckpt_count']} | {format_bytes(rec['ckpt_bytes'])} | `{keys_str}` |"
        )

    if report["corrupt_files"]:
        lines.extend(["", "## Corrupt or Unreadable Metric Files", ""])
        for cf in report["corrupt_files"]:
            lines.append(f"- `{cf['rel_path']}`: {cf['error']}")

    lines.append("")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Read-only audit of experiment metrics and checkpoint footprints (stdlib only)."
    )
    parser.add_argument("--root", required=True, help="Root experiment directory to scan (read-only).")
    parser.add_argument("--output", help="Optional file path to write the Markdown report.")
    parser.add_argument("--json-out", help="Optional file path to write the structured JSON report.")
    parser.add_argument(
        "--metric-pattern",
        action="append",
        help="Glob pattern(s) for metric files (repeatable or comma-separated).",
    )
    parser.add_argument(
        "--ckpt-ext",
        action="append",
        help="Checkpoint file extension(s) (repeatable or comma-separated).",
    )
    parser.add_argument("--max-depth", type=int, default=None, help="Maximum directory depth to descend.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    root = Path(args.root)
    if not root.is_dir():
        print(f"Error: --root is not an existing directory: {root}", file=sys.stderr)
        return 2

    metric_patterns = parse_csv_list(args.metric_pattern, DEFAULT_METRIC_PATTERNS)
    ckpt_exts = parse_csv_list(args.ckpt_ext, DEFAULT_CKPT_EXTS)

    report = scan_repository(root, metric_patterns, ckpt_exts, args.max_depth)
    md = render_markdown(report)

    if args.json_out:
        json_path = Path(args.json_out)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(md, encoding="utf-8")
    else:
        print(md)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
