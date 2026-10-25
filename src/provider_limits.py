"""Shared local provider rate pacing and recorded usage; never blocks spending and never fails a call."""
from __future__ import annotations

import asyncio
import logging
import os
import sqlite3
import time
import uuid
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path

MICRO = Decimal(1000000)
log = logging.getLogger("uvicorn.error")
SCHEMA = """
    CREATE TABLE IF NOT EXISTS usage(id TEXT PRIMARY KEY, at REAL NOT NULL, provider TEXT NOT NULL,
        model TEXT NOT NULL, request_id TEXT, cost_micros INTEGER);
    CREATE TABLE IF NOT EXISTS calls(id TEXT PRIMARY KEY, provider TEXT, at REAL, until REAL);
"""


class LimitError(RuntimeError):
    pass


class ProviderLedger:
    """Per-instance pacing and usage record. Credit limits are operating instructions in AGENTS.md, not code stops.

    A SQLite file lets processes on one host share pacing. If it cannot be created or written
    (read-only or full file system), the ledger switches to an in-memory record for this
    process, logs one warning, and never raises into generation.
    """

    def __init__(self, path=None, *, clock=time.time):
        self.path = Path(path or os.getenv("PROVIDER_LEDGER", "artifacts/providers/usage.sqlite3"))
        self.clock = clock
        self.memory = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.db() as db:
                db.executescript(SCHEMA)
        except (sqlite3.Error, OSError) as error:
            self.degrade(error)

    def degrade(self, error):
        if self.memory is None:
            self.memory = sqlite3.connect(":memory:", check_same_thread=False)
            self.memory.executescript(SCHEMA)
            log.warning("provider usage ledger unavailable (%s); using an in-memory per-process record", type(error).__name__)

    @contextmanager
    def db(self):
        if self.memory is not None:
            with self.memory as db:
                yield db
        else:
            with sqlite3.connect(self.path, timeout=10) as db:
                yield db

    def safely(self, operation, fallback=None):
        """Run a ledger operation; a storage error degrades to memory and retries once, then gives up quietly."""
        for _ in range(2):
            try:
                return operation()
            except (sqlite3.Error, OSError) as error:
                if self.memory is not None:
                    return fallback
                self.degrade(error)
        return fallback

    def record(self, provider, model, request_id, cost):
        """Record a completed call; unknown cost stays null."""
        def write():
            with self.db() as db:
                db.execute("INSERT INTO usage VALUES (?, ?, ?, ?, ?, ?)", (uuid.uuid4().hex, self.clock(), provider, model,
                           request_id, None if cost is None else int(Decimal(cost) * MICRO)))
        self.safely(write)

    def try_permit(self, provider, *, lease=240):
        def claim():
            with self.db() as db:
                db.execute("BEGIN IMMEDIATE")
                now = self.clock()
                db.execute("DELETE FROM calls WHERE at<? AND until<?", (now-60, now))
                count = db.execute("SELECT COUNT(*) FROM calls WHERE provider=? AND at>?", (provider, now-60)).fetchone()[0]
                active = db.execute("SELECT COUNT(*) FROM calls WHERE provider=? AND until>?", (provider, now)).fetchone()[0]
                # NVIDIA allows 40 requests/minute; pacing avoids 429s rather than limiting spend.
                if provider == "nvidia" and (active >= 2 or count >= 40):
                    return None
                identity = uuid.uuid4().hex
                db.execute("INSERT INTO calls VALUES (?, ?, ?, ?)", (identity, provider, now, now+lease))
                return identity
        # Without a working ledger the call proceeds unpaced rather than failing.
        return self.safely(claim, fallback=uuid.uuid4().hex)

    async def permit(self, provider, *, lease=240):
        while True:
            identity = self.try_permit(provider, lease=lease)
            if identity:
                return identity
            await asyncio.sleep(0.25)

    def release(self, identity):
        def free():
            with self.db() as db:
                db.execute("UPDATE calls SET until=0 WHERE id=?", (identity,))
        self.safely(free)

    def status(self):
        def read():
            with self.db() as db:
                return db.execute("SELECT provider, COUNT(*), COALESCE(SUM(cost_micros),0), SUM(cost_micros IS NULL) "
                                  "FROM usage GROUP BY provider").fetchall()
        rows = self.safely(read, fallback=[]) or []
        return {provider: {"calls": calls, "estimated_usd": str(Decimal(cost)/MICRO), "unknown_cost_calls": unknown}
                for provider, calls, cost, unknown in rows}
