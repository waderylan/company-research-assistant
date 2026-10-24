"""Explicit task context and deterministic cost/capability routing (policy m11-v3)."""
import os
from dataclasses import asdict, dataclass
from src import provider_models
from src.generation_context import RoutingContext
POLICY = "m11-v3"
# Gemini reviews inputs up to this many tokens (REVIEW_GEMINI_MAX_INPUT_TOKENS); larger reviews go to the cheaper Nebius model.
REVIEW_GEMINI_MAX_INPUT_TOKENS = 15000
BYTES_PER_TOKEN = 4  # input_bound is a UTF-8 byte bound; about four bytes per token estimates prompt size
LARGE_INPUT_BOUND = 64000
COMPLEX_OUTPUTS = ("risk_changes", "filing_explanation", "checked_calculations", "current_developments", "public_reaction", "official_update")


@dataclass(frozen=True)
class Route:
    provider: str
    model: str
    publisher: str
    rule: str
    reason: str
    context_limit: int

    def trace(self):
        return {**asdict(self), "policy": POLICY}


def review_cap():
    """Read at call time, after .env loading; an empty or invalid value keeps the default."""
    try:
        return max(1, int(os.getenv("REVIEW_GEMINI_MAX_INPUT_TOKENS") or REVIEW_GEMINI_MAX_INPUT_TOKENS))
    except ValueError:
        return REVIEW_GEMINI_MAX_INPUT_TOKENS


def route(context: RoutingContext, *, agent: str, input_bound: int) -> Route:
    """First matching row wins; each row names the dimension that decides it."""
    if context.phase == "planner" or agent == "Request Planner":
        return reasoning("structured_plan", "Capability: structured plans are faster on Nebius (measured 3.2 s against 55.8 s on Gemini); planning errors cascade to every worker")
    if agent == "Answer Reviewer" or context.phase == "reviewer":
        return review(input_bound)
    if agent == "Financial Data" or context.output in ("financial_inputs", "narrow_lookup"):
        if context.source_conflict or input_bound > LARGE_INPUT_BOUND:
            return reasoning("complex_evidence", "Capability: conflicting sources or a large input need the reasoning model")
        return fallback("Cost: the tools return the numbers; the free model formats source-linked rows")
    # A single-company, single-year filing explanation is Research's direct fact; the other outputs stay complex.
    complex_outputs = tuple(o for o in COMPLEX_OUTPUTS if o != "filing_explanation") if agent == "Filings Research" else COMPLEX_OUTPUTS
    complex_task = (context.companies > 1 or context.years > 1 or context.source_conflict or context.output in complex_outputs
                    or len(context.evidence_kinds) > 1 or input_bound > LARGE_INPUT_BOUND)
    if agent == "Filings Research" and not complex_task:
        return fallback("Cost: a direct single-company, single-year filing fact on the free model")
    return reasoning("complex_evidence", "Capability: comparison, mixed evidence, tool orchestration, risk alignment or large context")


def review(input_bound: int) -> Route:
    """Cost by input size plus independence: a different provider checks small reviews, Nebius takes large ones."""
    if os.getenv("REVIEW_PROVIDER", "gemini").strip().lower() == "nebius":
        return reasoning("review_nebius", "Review on Nebius: Gemini disabled by REVIEW_PROVIDER")
    if not os.getenv("GEMINI_API_KEY"):
        return reasoning("review_nebius", "Review on Nebius: Gemini key missing")
    if input_bound // BYTES_PER_TOKEN > review_cap():
        return reasoning("review_nebius", f"Review on Nebius: review input over Gemini cap ({review_cap():,} tokens); cheaper model for large inputs")
    return gemini("independent_review", f"Independent verification by a second provider; small review input (at most {review_cap():,} tokens) keeps Gemini cost bounded")


def reasoning(rule: str, reason: str) -> Route:
    model = provider_models.NEBIUS_DEEPSEEK
    return Route("nebius", model, "DeepSeek", rule, reason, provider_models.LIMITS[model].context)


def fallback(reason: str) -> Route:
    model = provider_models.NVIDIA_SUPER
    return Route("nvidia", model, "NVIDIA", "grounded_synthesis", reason, provider_models.LIMITS[model].context)


def gemini(rule: str, reason: str) -> Route:
    model = provider_models.GEMINI
    return Route("gemini", model, "Google", rule, reason, provider_models.LIMITS[model].context)
