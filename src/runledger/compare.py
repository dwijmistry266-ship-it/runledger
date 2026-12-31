"""Compare two recorded runs without interpreting model reasoning.

``build_comparison`` reduces each run to observable facts — status, command
count, total duration, failed-command count, and the set of paths its
``git_after`` snapshot reports as changed — and diffs the two path sets.
The result is stamped with the frozen ``runledger.compare.v1`` schema and
rendered as canonical JSON or a Markdown table. Nothing here judges model
quality or proves either run safe: a comparison reports differences, and
the Markdown rendering says so explicitly.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .ledger import canonical_json
from .report import build_summary


def _paths(summary: dict[str, Any]) -> set[str]:
    """Extract the changed-path set from one run summary's git snapshot.

    Reads ``summary["git_after"]["status"]`` — the ``git status
    --porcelain=v1`` lines captured after the run — and returns the set of
    affected paths. Each line loses its 3-character status prefix (two
    status chars plus the separator space); rename/copy lines (``old ->
    new``) resolve to the destination path, since that is the path that
    exists after the run.

    Malformed input never raises: a missing ``git_after`` or a null status
    list yields an empty set, non-string entries are skipped, and lines too
    short to carry a path are kept verbatim (e.g. ``"XY"``) or dropped when
    stripping leaves nothing (a bare ``" M "`` prefix). Duplicates collapse
    because the result is a set.
    """
    snapshot = summary.get("git_after") or {}
    values: set[str] = set()
    for raw in snapshot.get("status", []) or []:
        if not isinstance(raw, str):
            continue  # ignore malformed entries instead of crashing on len(raw)
        value = raw[3:] if len(raw) >= 3 else raw
        if " -> " in value:
            value = value.split(" -> ", 1)[1]
        if value:
            values.add(value)
    return values


def build_comparison(run_a: Path, run_b: Path) -> dict[str, Any]:
    """Diff two run directories and return the comparison document.

    Each side is summarized with :func:`report.build_summary`, then reduced
    to its run id, status, command count, total ``duration_ms`` (commands
    without one contribute 0), and failed-command count (a command counts as
    failed when its ``exit_code`` is anything other than 0 — including a
    missing one, which ``build_summary`` leaves as ``None``). The
    changed-path sets from both runs are diffed into ``only_a``,
    ``only_b``, and ``common``, each sorted for determinism.

    The returned dict carries the frozen ``runledger.compare.v1`` schema
    identifier and is safe to serialize as-is; it contains only observable
    facts about the two runs.
    """
    first = build_summary(run_a)
    second = build_summary(run_b)
    paths_a = _paths(first)
    paths_b = _paths(second)
    return {
        "schema": "runledger.compare.v1",
        "run_a": {
            "id": first["run_id"],
            "status": first["status"],
            "commands": len(first["commands"]),
            "duration_ms": sum(command.get("duration_ms", 0) for command in first["commands"]),
            "failed_commands": sum(command.get("exit_code") != 0 for command in first["commands"]),
        },
        "run_b": {
            "id": second["run_id"],
            "status": second["status"],
            "commands": len(second["commands"]),
            "duration_ms": sum(command.get("duration_ms", 0) for command in second["commands"]),
            "failed_commands": sum(command.get("exit_code") != 0 for command in second["commands"]),
        },
        "paths": {
            "only_a": sorted(paths_a - paths_b),
            "only_b": sorted(paths_b - paths_a),
            "common": sorted(paths_a & paths_b),
        },
    }


def render_json(run_a: Path, run_b: Path) -> str:
    """Render the comparison of two runs as canonical JSON plus a newline.

    Deterministic by construction: :func:`build_comparison` sorts the path
    lists and :func:`ledger.canonical_json` emits sorted keys with fixed
    separators, so identical runs always produce identical bytes.
    """
    return canonical_json(build_comparison(run_a, run_b)) + "\n"


def render_markdown(run_a: Path, run_b: Path) -> str:
    """Render the comparison of two runs as a Markdown table and path lists.

    The table shows status, command count, total duration, and failed-command
    count side by side; the path section lists what changed in only one run
    and what both runs share, printing ``none`` for any empty list. The
    closing line states the module's limit explicitly: the comparison reports
    observable differences and does not infer model quality or prove either
    run safe.
    """
    comparison = build_comparison(run_a, run_b)
    left = comparison["run_a"]
    right = comparison["run_b"]
    lines = [
        f"# RunLedger comparison: `{left['id']}` vs `{right['id']}`",
        "",
        "| Metric | Run A | Run B |",
        "|---|---:|---:|",
        f"| Status | `{left['status']}` | `{right['status']}` |",
        f"| Commands | {left['commands']} | {right['commands']} |",
        f"| Duration | {left['duration_ms']} ms | {right['duration_ms']} ms |",
        f"| Failed commands | {left['failed_commands']} | {right['failed_commands']} |",
        "",
        "## Changed-path differences",
        "",
        f"- Only in `{left['id']}`: {', '.join(comparison['paths']['only_a']) or 'none'}",
        f"- Only in `{right['id']}`: {', '.join(comparison['paths']['only_b']) or 'none'}",
        f"- Common paths: {', '.join(comparison['paths']['common']) or 'none'}",
        "",
        "This comparison reports observable differences; it does not infer model quality or prove that either run is safe.",
        "",
    ]
    return "\n".join(lines)
