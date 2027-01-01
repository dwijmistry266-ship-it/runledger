# Changelog

## Unreleased

### Changed

- `src/runledger/recorder.py`: documented the whole module (eighth module in the docstring/type-hint sweep — annotations were already complete, so no signature changes): the non-interactive capture contract (stdin closed, output captured, vs. the PTY path), `CommandRecorder`'s ledger/cwd binding (cwd frozen at construction), and `run`'s guarantees — shell strings rejected before anything is recorded, raw argv executed while only a redacted copy plus its NUL-joined SHA-256 reach the ledger, `command.started` appended before launch, non-zero exits returned rather than raised, timeout/missing-executable mapped to 124/127, and output redacted before being stored as sequence-keyed artifacts.
- `src/runledger/compare.py`: documented the whole module (seventh module in the docstring/type-hint sweep — annotations were already complete, so no signature changes): the no-model-quality-inference contract, `build_comparison`'s per-side reduction (status, command count, total duration, failed-command count where a missing `exit_code` counts as failed) and sorted `only_a`/`only_b`/`common` path diffs under the frozen `runledger.compare.v1` schema, `_paths`' porcelain-prefix stripping, rename-to-destination resolution, and never-raises handling of malformed status entries, plus `render_json`'s canonical-JSON determinism and `render_markdown`'s explicit no-inference disclaimer.
- `src/runledger/bundle.py`: documented the whole module (sixth module in the docstring/type-hint sweep — annotations were already complete, so no signature changes): deterministic-bundle semantics (fixed 2020-01-01 timestamp, `0o600` permissions, sorted members, canonical-JSON manifest), `build_bundle`'s self-skip when the output lives inside the run directory, the `BUNDLE_SCHEMA` frozen-identifier contract, `_safe_relative`'s zip-slip guard, and `verify_bundle`'s accumulate-all-errors reporting (missing/mismatched/unmanifested members) plus its never-raises-on-malformed-bundles guarantee.
- `src/runledger/git.py`: documented the whole module (fifth module in the docstring/type-hint sweep — annotations were already complete, so no signature changes): the read-only subprocess discipline, `GitSnapshot`'s frozen-record field semantics (`available=False` carries the error, blank head/branch/diff-stat normalize to `None`), `_run_git`'s never-raises behavior with forced `color.ui=false` and timeouts, `snapshot`'s degraded-state handling for non-repositories, and `diff`'s untracked-file rendering plus the exit-code asymmetry between plain `git diff` (0 even with differences) and `git diff --no-index` (1 on differences).
- `src/runledger/adapters.py`: documented the whole adapter contract (fourth module in the docstring/type-hint sweep — annotations were already complete, so no signature changes): `AdapterCommand`'s frozen-record semantics, the `CommandAdapter` protocol's purity/determinism contract, how `PromptArgumentAdapter`/`PromptFileAdapter` differ (task-as-argument vs task-as-relative-path, including the path-escape guard), `validate_adapter_command`'s pre-execution shell-safety rules (trailing argv element exempt), and what `conformance_check` requires of custom adapters.
- `src/runledger/contract.py`: every function and the `CheckResult` dataclass now have a docstring (third module in the docstring/type-hint sweep — annotations were already complete, so no signature changes); documents the check kinds, `pass`/`fail`/`unknown`/`not-run` statuses, the `expect` default, most-recent-invocation matching, forbidden-wins path policy semantics, and that `verify` persists `checks.json` plus a `verification.completed` ledger event.
- `src/runledger/ledger.py`: every function and method now has a docstring (second module in the docstring/type-hint sweep — annotations were already complete, so no signature changes); documents the fsync durability guarantee on `append`, the path-escape guard in `ArtifactStore`, and sequence/manifest behavior.
- `src/runledger/cli.py`: every subcommand handler and helper now has a docstring documenting what it prints and what exit code it returns; `_snapshot_payload` and `_write_run_metadata` gained the missing `GitSnapshot`-based type hints (no behavior change).

### Fixed

- `compare` no longer crashes when `git_after.status` contains malformed entries: non-string entries (numbers, null, objects) are skipped, and a `null` status list is treated as empty.

### Added

- `docs/FAQ.md`: newcomer answers to the 8 most common questions — what RunLedger is/isn't, where data goes, what `exec` does to a command, redaction limits, contract `verify` vs `recover`, reading crashed runs, `--isolated`, and CI/Action usage. README now links it first among the before-you-depend docs.

- `tests/test_compare.py`: 11 unit tests locking `compare` edge behavior — two empty run dirs, missing `run.json`/`run_id`/`git_after` fields, empty ledgers, malformed status entries (too short, empty, non-string), rename resolution to the destination path, deduplication and sorting of duplicate statuses, shared paths on identical runs, commands with missing `exit_code`/`duration_ms` (a missing `exit_code` counts as failed, consistent with the status logic), and `render_json`/`render_markdown` outputs.

- macOS CI hang/OOM in `run_pty`: after the child exits, macOS `select()` keeps reporting the PTY master readable while `os.read()` returns `b""` instead of raising `EIO` (Linux behavior). The drain loop now treats an empty read as EOF, fixing the unbounded memory growth that got the macOS test jobs SIGKILLed (exit code 137). Regression test `test_pty_drain_treats_empty_read_as_eof` emulates the macOS empty-read behavior.

## 1.0.0a0 — 2026-09-24

Prerelease of the 1.0 line. All schema identifiers (`runledger.event.v1`, `runledger.run.v1`, `runledger.checks.v1`, `runledger.report.v1`, `runledger.bundle.v1`, `runledger.recovery.v1`) are frozen per `docs/VERSIONING.md`; migration notes there confirm no migration is required from any alpha. The stable `1.0.0` tag is reserved until the adoption gate is met: at least one real external trial producing reproducible feedback or a documented bug fix.

### Added

- Platform matrix CI: the test suite runs on Ubuntu, macOS, and Windows across Python 3.11–3.13; suite commands use the running interpreter instead of a hardcoded `python3`.
- Bundle compatibility evidence: verification explicitly rejects unknown bundle schemas (tested); bundles verify across package versions sharing the schema identifier.
- Security review (`docs/SECURITY.md`): full-scope review with no blocking findings; residual risks documented.
- Documentation now matches the software: README describes shipped capabilities, `docs/event-schema.md` lists all event types, `docs/VERSIONING.md` defines the versioning policy.

## 0.5.0a0 — 2026-09-24

Fifth alpha milestone. The schema and command interface may change before a stable release.

### Added

- Contract-driven Action self-test: the self-test workflow and the local harness (`tests/test_action.sh`) now exercise the `contract` input, asserting that a failed contract produces SARIF findings (`runledger/required-command`) and a `failed` status.
- `fixtures/action-contract/task.json`: fixture contract for the Action's SARIF path.

## 0.4.0a0 — 2026-09-24

Fourth alpha milestone. The schema and command interface may change before a stable release.

### Added

- Adapter conformance on the event contract: the suite records commands built by both shipped adapters and asserts identical event vocabulary (types, order, payload key sets).
- `docs/ADAPTERS.md`: the adapter interface, the two supported CLI shapes, validation rules, and conformance semantics.

## 0.3.0a0 — 2026-09-24

Third alpha milestone. The schema and command interface may change before a stable release.

### Added

- Explicit safety limits: `CommandRecorder.run` and `run_pty` reject shell-string commands with `ValueError`; run manifests declare the machine-readable network boundary `"network": "unrestricted"`.
- Concurrent isolation evidence: two simultaneous `--isolated` runs keep separate worktrees and leave the caller's checkout untouched.
- Documented Docker/network position in `docs/SUPPORTED.md`: no network sandbox is provided or implied, and Docker-based execution is not provided.

## 0.2.0a0 — 2026-09-24

Second alpha milestone. The schema and command interface may change before a stable release.

### Added

- Interactive PTY fixtures: `run_pty` accepts optional stdin bytes so REPL-style sessions are genuinely interactive; typed input is recorded only as a byte count, never stored.
- Machine-readable artifact index: report summaries now include an `artifacts` array with path, SHA-256, and byte count for every file beneath `artifacts/` (additive field; `runledger.report.v1` unchanged).
- `docs/VERSIONING.md`: package, tag, and schema-identifier versioning policy with migration notes.

## 0.1.0a0 — 2026-08-26

Initial alpha milestone. The schema and command interface may change before a stable 0.1.0 release.

### Added

- Append-only JSONL event ledger for local command runs.
- Git before/after snapshots and binary-aware working-tree diff capture.
- Redacted stdout/stderr artifacts with per-command paths and SHA-256 metadata.
- JSON task contracts with path-policy, command-exit, and changed-line checks.
- Markdown, JSON, and self-contained offline HTML timeline reports.
- Manifest-backed deterministic ZIP proof bundles with tamper detection.
