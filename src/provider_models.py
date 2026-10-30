"""Pinned identifiers and verified limits for the serving endpoints and the Gemini reviewer."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

NVIDIA_SUPER = "nvidia/nemotron-3.5-super-vl-120b-a12b"
NEBIUS_DEEPSEEK = "deepseek-ai/DeepSeek-V4.1-Flash-1017"
GEMINI = "gemini-3.8-flash"


@dataclass(frozen=True)
class Limits:
    context: int
    planner_output: int
    output: int
    input_price: Decimal = Decimal(0)
    output_price: Decimal = Decimal(0)


def gemini_prices(today=None):
    """Per-token Gemini 3.8 Flash prices: $0.75/$3.75 per 1M through 2026-12-31, $1.50/$7.50 from 2027-01-01."""
    introductory = (today or date.today()) < date(2027, 1, 1)
    return (Decimal("0.00000075"), Decimal("0.00000375")) if introductory else (Decimal("0.0000015"), Decimal("0.0000075"))


def limits(model, today=None):
    """Limits with today's prices; Gemini's price changes on 2027-01-01 even inside a long-lived process."""
    found = LIMITS[model]
    if model == GEMINI:
        from dataclasses import replace
        from datetime import datetime, timezone
        return replace(found, **dict(zip(("input_price", "output_price"), gemini_prices(today or datetime.now(timezone.utc).date()))))
    return found


LIMITS = {
    NVIDIA_SUPER: Limits(1048576, 2048, 4096),
    # Hidden reasoning tokens count toward completion limits and output cost; generous
    # headroom prevents truncated reasoning (finish_reason=length) on large contexts.
    NEBIUS_DEEPSEEK: Limits(1024000, 16384, 32768, Decimal("0.00000014"), Decimal("0.00000028")),
    # Gemini reviews only; its hidden thinking is billed as output but excluded from completion_tokens.
    GEMINI: Limits(1048576, 8192, 8192, *gemini_prices()),
}
