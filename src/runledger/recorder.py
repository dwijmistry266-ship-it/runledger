"""Capture a command as observable ledger events.

This is the non-interactive execution path: the command runs with stdin
closed and its output captured rather than streamed to a terminal (see
:mod:`runledger.pty` for the interactive variant). Every run produces a
``command.started`` / ``command.completed`` event pair in the ledger, with
the captured output stored as redacted artifacts, so a finished run can be
audited after the fact without re-running anything.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import time
from pathlib import Path
from typing import Sequence

from .ledger import Ledger
from .redact import redact, redact_argv


class CommandRecorder:
    """Run commands and record each one in a :class:`~runledger.ledger.Ledger`.

    A recorder is bound to one ledger and one working directory; it holds no
    per-command state, so a single instance can record any number of
    commands sequentially into the same run.
    """

    def __init__(self, ledger: Ledger, *, cwd: Path | None = None):
        """Bind to ``ledger``, running commands in ``cwd``.

        ``cwd`` defaults to the process working directory at construction
        time (not at each :meth:`run` call), so later ``chdir`` calls by the
        caller do not silently move where recorded commands execute.
        """
        self.ledger = ledger
        self.cwd = cwd or Path.cwd()

    def run(self, argv: Sequence[str], *, timeout: float | None = None) -> int:
        """Execute ``argv``, record it in the ledger, and return its exit code.

        ``argv`` must be an argument array, never a shell string: a string or
        an empty sequence raises :class:`ValueError` before anything is
        recorded or executed, so no shell interpretation ever happens. The
        raw argv is what actually executes; only a redacted copy
        (:func:`~runledger.redact.redact_argv`) is written to the ledger,
        alongside ``command_sha256`` — the SHA-256 of the NUL-joined raw
        argv — which lets a reader confirm the exact command that ran
        without the ledger storing secret argument values.

        A ``command.started`` event is appended before the process launches,
        so even a command that hangs or kills the recorder leaves evidence
        that it began. The child gets stdin from ``DEVNULL`` and captured
        stdout/stderr, decoded as UTF-8 with replacement characters for
        invalid bytes. Non-zero exits are data, not errors: they are
        recorded and returned, never raised. Two failure modes are mapped to
        conventional exit codes instead of propagating: a ``timeout``
        (seconds, ``None`` for no limit) expiry yields 124 with
        ``timed_out`` set and a marker appended to stderr, and an
        :class:`OSError` while starting the process (e.g. a missing
        executable) yields 127 with the OS error as stderr.

        Captured output is redacted before it touches disk and stored as
        ``stdout-<seq>.txt`` / ``stderr-<seq>.txt`` artifacts keyed by the
        started event's sequence number; the closing ``command.completed``
        event carries the exit code, monotonic-clock duration, artifact
        metadata, and the total redaction count across argv and both
        streams. Failures of the ledger itself (e.g. an unwritable run
        directory) do propagate — a command that cannot be recorded is not
        silently run.
        """
        if isinstance(argv, str) or not argv:
            raise ValueError("a command is required as an argument array, not a shell string")
        raw_argv = list(argv)
        display_argv, command_redactions = redact_argv(raw_argv)
        command_display = " ".join(display_argv)
        command_hash = hashlib.sha256("\0".join(raw_argv).encode("utf-8")).hexdigest()
        started = time.monotonic()
        started_event = self.ledger.append(
            "command.started",
            {
                "actor": "runledger",
                "cwd": str(self.cwd.resolve()),
                "argv": display_argv,
                "command_display": command_display,
                "command_sha256": command_hash,
                "redaction_count": command_redactions,
            },
        )
        try:
            process = subprocess.run(
                raw_argv,
                cwd=self.cwd,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=timeout,
                check=False,
            )
            exit_code = process.returncode
            stdout = process.stdout.decode("utf-8", errors="replace") if isinstance(process.stdout, bytes) else process.stdout
            stderr = process.stderr.decode("utf-8", errors="replace") if isinstance(process.stderr, bytes) else process.stderr
            timed_out = False
        except subprocess.TimeoutExpired as exc:
            exit_code = 124
            stdout = (exc.stdout or b"").decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            stderr = (exc.stderr or b"").decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
            stderr += "\n[runledger] command timed out\n"
            timed_out = True
        except OSError as exc:
            exit_code = 127
            stdout = ""
            stderr = f"[runledger] unable to start command: {exc}\n"
            timed_out = False
        clean_stdout, stdout_redactions = redact(stdout)
        clean_stderr, stderr_redactions = redact(stderr)
        stdout_meta = self.ledger.artifacts.write_text(f"stdout-{started_event['seq']}.txt", clean_stdout)
        stderr_meta = self.ledger.artifacts.write_text(f"stderr-{started_event['seq']}.txt", clean_stderr)
        duration_ms = int((time.monotonic() - started) * 1000)
        self.ledger.append(
            "command.completed",
            {
                "actor": "runledger",
                "cwd": str(self.cwd.resolve()),
                "command_display": command_display,
                "command_sha256": command_hash,
                "exit_code": exit_code,
                "duration_ms": duration_ms,
                "timed_out": timed_out,
                "stdout": stdout_meta,
                "stderr": stderr_meta,
                "redaction_count": command_redactions + stdout_redactions + stderr_redactions,
            },
        )
        return exit_code
