"""One cancellable-waiter-safe initialization task per application instance."""

import asyncio
import logging
import time

import anyio

log = logging.getLogger("uvicorn.error")


class StartupError(RuntimeError):
    pass


class ResearchStartup:
    def __init__(self, app, build):
        self.app, self.build = app, build
        self.task = None
        self.started = None
        self.finished = None
        self.failed_at = None
        self.attempts = 0

    def status(self):
        state = "idle" if self.task is None else "loading"
        if self.finished is not None:
            state = "ready"
        elif self.failed_at is not None:
            state = "failed"
        return {"status": state, "attempts": self.attempts,
                "elapsed_ms": round(((self.finished or self.failed_at or time.monotonic()) - self.started) * 1000)
                if self.started is not None else 0}

    async def ensure(self):
        # No await between checking and publishing the shared task: concurrent
        # callers on this event loop always join the same initialization.
        if self.task is None or (self.failed_at is not None and time.monotonic() - self.failed_at >= 2):
            self.started, self.finished, self.failed_at = time.monotonic(), None, None
            self.attempts += 1
            self.task = asyncio.create_task(self._initialize())
            self.task.add_done_callback(lambda task: task.exception() if not task.cancelled() else None)
        # Disconnecting a browser cancels only its wait, never another request's startup.
        await asyncio.shield(self.task)

    async def _initialize(self):
        try:
            services = await anyio.to_thread.run_sync(self.build)
            for name, value in services.items():
                setattr(self.app.state, name, value)
            self.finished = time.monotonic()
            log.info("research engine ready: elapsed_ms=%s attempt=%s", self.status()["elapsed_ms"], self.attempts)
        except Exception as error:
            self.failed_at = time.monotonic()
            log.error("research engine initialization failed: %s", type(error).__name__)
            raise StartupError("Research engine could not start. Please retry shortly.") from None
