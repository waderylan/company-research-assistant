"""Bounded semantic request decomposition and an independent answer coverage check."""

import json
import os
import re
from contextlib import aclosing
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator
from typing import Annotated, Literal

from src.source_collection import ROOT
from src.generation_context import RoutingContext


class QuoteRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    company: str
    fiscal_year: int = Field(ge=2020, le=2100)
    version: Literal["original", "amendment"] | None = None


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["financial_inputs", "checked_calculations", "filing_explanation", "risk_changes", "current_developments", "public_reaction", "official_update", "capabilities", "unsupported"]
    description: str = Field(min_length=1, max_length=350)
    timeframe: Literal["recent", "since_filing", "reaction", "specified"] | None = None
    year: int | None = Field(default=None, ge=2020, le=2100)
    start_date: str | None = None
    end_date: str | None = None
    external: bool = False
    companies: list[str] = Field(default_factory=list, max_length=4)
    lookup_terms: list[Annotated[str, Field(min_length=3, max_length=160)]] = Field(default_factory=list, max_length=4, description="Short literal source/table labels for requested filed facts; no values or invented synonyms")
    quote_requirements: list[QuoteRequirement] = Field(default_factory=list, max_length=8, description="One entry per company/fiscal year/version the user explicitly asks to quote; citations or paraphrases do not satisfy this")


SCOPES = ("in_scope", "web_only", "capability", "greeting", "off_domain", "needs_context")


class RequestPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scope: Literal["in_scope", "web_only", "capability", "greeting", "off_domain", "needs_context"] = "in_scope"
    reply: str | None = None
    external_companies: list[str] = Field(default_factory=list, max_length=4)
    outputs: list[Output] = Field(default_factory=list, max_length=8)
    timeframe: Literal["recent", "since_filing", "reaction", "specified"] = "recent"
    start_date: str | None = None
    end_date: str | None = None
    needs_prior_year: bool = False

    @model_validator(mode="after")
    def consistent(self):
        if self.scope in ("in_scope", "web_only"):
            if not self.outputs:
                raise ValueError("A researchable request lists at least one output")
            if self.scope == "web_only" and not self.external_companies:
                raise ValueError("web_only names the outside companies")
        elif not self.reply or not self.reply.strip():
            raise ValueError("A direct reply is required")
        else:
            if len(self.reply.split()) > 90:
                bounded = " ".join(self.reply.split()[:90])
                sentences = list(re.finditer(r"[.!?](?:\s|$)", bounded))
                self.reply = bounded[:sentences[-1].start() + 1] if sentences else bounded.rstrip(" ,;:") + "."
        self.external_companies = [name.replace(",", "").strip()[:40] for name in self.external_companies if name.replace(",", "").strip()]
        return self


class OutputReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    addressed: StrictBool
    citations: list[str]
    missing: str


class AnswerReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    results: list[OutputReview]
    missing_requests: list[str]
    unsupported_claims: list[str]


def requests_quotations(text):
    return bool(re.search(r"\b(?:quote|quoting|quotations?|verbatim)\b|exact wording", text, re.I)
                and not re.search(r"\b(?:do not|don't|no|without)\s+(?:direct\s+|verbatim\s+)?quot", text, re.I))


async def structured(prompt, name, schema, model_stream, emit, *, agent, context=None):
    class Handler:
        max_tool_calls = 1
        value = None
        routing_context = context

        def __call__(self, tool, args):
            if tool != name or self.value is not None:
                raise ValueError("Submit the structured result exactly once")
            self.value = args
            return {"accepted": True}

    handler = Handler()
    tool = {"type": "function", "name": name, "description": "Submit the requested structured result once; no final prose.", "inputSchema": schema}
    async with aclosing(model_stream(prompt, [tool], handler, agent=agent, timeout=65, reason="Understand every requested output and check original-request coverage")) as events:
        async for event in events:
            if event["type"] == "trace":
                emit(event)
    if not isinstance(handler.value, dict):
        raise ValueError("Structured request result missing")
    return handler.value


def fact_sheet(coverage):
    """Everything the planner may say about this application; built from the registry and index."""
    from src.capabilities import AGENTS
    covered = "; ".join(f"{ticker}: fiscal years {', '.join(map(str, years))}" for ticker, years in coverage.items())
    agents = "\n".join(f"- {name}: {text.split('. ')[0].rstrip('.')}." for name, _, text in AGENTS.values())
    return (f"Filing RAG, financial data, calculations and risk comparison cover only NVIDIA, AMD, Intel and Qualcomm ({covered}).\n"
            f"Agents:\n{agents}\n"
            "Current events for any public company use Tavily web search. For a company outside the four, the answer is a web-only update and is not filing-grounded.\n"
            "Hosted generation routes planning, comparisons and tool-heavy work to Nebius DeepSeek V4 Flash, direct filing and number lookups to NVIDIA, and the independent answer review to Gemini 3.8 Flash for small review inputs (Nebius reviews larger ones); the Activity panel and trace show provider, model and reason per call.\n"
            "Each request is self-contained; earlier messages are not remembered. Market prices, valuation and personal trading advice are out of scope.\n"
            "Example questions: 'Compare AMD and Intel gross margin for FY2025'; 'What changed in Qualcomm's risk factors?'; 'What has NVIDIA announced recently?'")


def prior_year_scope(companies, coverage, target=None):
    """Respect an explicit target; a missing target must never become a newer year."""
    if target is not None:
        return [target - 1, target]
    common = set.intersection(*(set(coverage.get(c, [])) for c in companies)) if companies else set()
    return sorted(common)[-2:] if len(common) >= 2 else None


async def decompose(state, model_stream, emit, coverage=None):
    prompt = (ROOT / "prompts/request_plan.md").read_text(encoding="utf-8")
    from src.request_routing import mentioned_companies
    named = mentioned_companies(state["question"])
    # Defaults filled in for a bare question are not a user selection; the planner must not read them as one.
    selection = {"companies": named, "years": []} if state.get("scope_inferred") else {k: state[k] for k in ("companies", "years")}
    request = {"question": state["question"], **selection, "today": datetime.now(timezone.utc).date().isoformat(),
               "automatic_risk_live_checks": state.get("risk_live_check", os.getenv("RISK_LIVE_CHECK", "off") == "on"),
               "companies_named_in_question": named, "scope_was_selected_by_user": not state.get("scope_inferred"),
               "fact_sheet": fact_sheet(coverage or {})}
    value = await structured(prompt + "\nRequest: " + json.dumps(request), "submit_plan", RequestPlan.model_json_schema(), model_stream, emit, agent="Request Planner", context=RoutingContext.from_state(state, activity_id="plan", phase="planner"))
    plan = RequestPlan.model_validate(value).model_dump()
    for scope in [plan, *plan["outputs"]]:
        for key in ("start_date", "end_date"):
            if scope.get(key):
                datetime.strptime(scope[key], "%Y-%m-%d")
        if scope.get("start_date") and scope.get("end_date") and scope["start_date"] > scope["end_date"]:
            raise ValueError("Research dates are reversed")
    for number, output in enumerate(plan["outputs"], 1):
        output["id"] = f"R{number}"
        if not output["companies"]:
            output["companies"] = mentioned_companies(output["description"]) or (plan["external_companies"] if output["external"] else state["companies"])
        allowed = set(state["companies"]) | set(plan["external_companies"])
        if set(output["companies"]) - allowed:
            raise ValueError("Output company exceeds request scope")
        if any(q["company"] not in output["companies"] for q in output["quote_requirements"]):
            raise ValueError("Quotation company exceeds output scope")
        from src.request_routing import mentioned_years
        targets = mentioned_years(output["description"]) or mentioned_years(state["question"])
        if output["kind"] in ("financial_inputs", "checked_calculations", "filing_explanation", "risk_changes") and output["year"] is None and len(targets) == 1:
            output["year"] = next(iter(targets))
        # Retain explicit quote constraints even when an otherwise valid planner
        # result omits the optional structured field. Never infer them from a
        # request for citations alone, or impose them on unrelated mixed outputs.
        quote_words = r"\b(?:quote|quoting|quotations?|verbatim)\b|exact wording"
        filing_outputs = [o for o in plan["outputs"] if o["kind"] in ("filing_explanation", "risk_changes")]
        if (output in filing_outputs and requests_quotations(state["question"])
                and (len(filing_outputs) == 1 or re.search(quote_words, output["description"], re.I))):
            quote_years = mentioned_years(output["description"]) or mentioned_years(state["question"]) or set(state["years"])
            each = bool(re.search(r"\b(both|each|every)\b", output["description"] + " " + state["question"], re.I))
            if each and plan["needs_prior_year"] and len(quote_years) == 1:
                target = next(iter(quote_years))
                quote_years = {target - 1, target}
            if each or not output["quote_requirements"]:
                for company in output["companies"]:
                    for year in sorted(quote_years):
                        if not any(q["company"] == company and q["fiscal_year"] == year for q in output["quote_requirements"]):
                            output["quote_requirements"].append({"company": company, "fiscal_year": year, "version": None})
    return plan


def quotation_gaps(output, answer, sources):
    """Require actual, locally cited verbatim text from each requested source scope.

    This supplements semantic review: two citations are not two quotations. Only
    whitespace/typographic normalization is allowed; numbers and wording stay exact.
    """
    import unicodedata

    def normalized(text):
        text = unicodedata.normalize("NFKC", text).translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"'}))
        return " ".join(text.split())

    quotes = []
    patterns = (r'["“]([^"“”]+)["”]', r'(?m)^\s*>[^\n]*(?:\n\s*>[^\n]*)*')
    for pattern in patterns:
        for match in re.finditer(pattern, answer):
            quote = match[1] if match.lastindex else re.sub(r"(?m)^\s*>\s?", "", match[0])
            quote = re.sub(r"\[([SFCW]\d+)\]", "", quote).strip().strip('"“”')
            if not quote:
                continue
            boundary = answer.rfind("\n\n", 0, match.start())
            left = boundary + 2 if boundary >= 0 else 0
            right = answer.find("\n\n", match.end())
            paragraph = answer[max(0, left):right if right >= 0 else len(answer)]
            for sid in re.findall(r"\[([SFCW]\d+)\]", paragraph):
                source = sources.get(sid, {})
                # Explicit ellipses may omit text, but every remaining piece must
                # occur verbatim and in order in the SAME attributed source.
                remaining = normalized(source.get("context") or source.get("text", ""))
                pieces = [p.strip() for p in re.split(r"\.{3}|…", normalized(quote)) if p.strip()]
                if not pieces:
                    continue
                for piece in pieces:
                    position = remaining.find(piece)
                    if position < 0:
                        break
                    remaining = remaining[position + len(piece):]
                else:
                    quotes.append(source)
    gaps = []
    for requirement in output.get("quote_requirements", []):
        if not any(all(source.get(key) == value for key, value in requirement.items() if value is not None) for source in quotes):
            label = f"{requirement['company']} FY{requirement['fiscal_year']}" + (f" {requirement['version']}" if requirement.get("version") else "")
            gaps.append(f"Missing a source-supported quotation from {label}; a citation or paraphrase alone is insufficient.")
    return gaps


async def coverage(question, outputs, answer, sources, model_stream, emit, *, routing_context=None, risk_live_checks=None, acquisition_checks=None):
    cited = set(re.findall(r"\[([SFCW]\d+)\]", answer))
    # Checked calculations retain their original inputs even when only the derived
    # measure belongs in the answer. Make that lineage available to the reviewer.
    pending = list(cited)
    while pending:
        source = sources.get(pending.pop(), {})
        for sid in source.get("source_ids", []):
            if sid in sources and sid not in cited:
                cited.add(sid)
                pending.append(sid)
    excerpts = []
    cited_documents = {sources[s].get("document_id") for s in cited if s in sources}
    for sid, source in sources.items():
        if sid not in cited and not (source.get("amends_document_id") in cited_documents and source.get("amends_document_id")):
            continue
        # A complete-section citation establishes cross-section presence/absence.
        # Truncating its tail made valid risk findings look unsupported to review.
        text = source.get("context") or source.get("text", "")
        complete_risk = source.get("section") == "risk_factors" and source.get("complete_section")
        excerpt = {**{k: source.get(k) for k in ("source_id", "company", "kind", "document_id", "amends_document_id", "accounting_basis", "revision_basis", "status", "period", "basis", "start", "end", "snapshot_sha256", "warnings", "published_date", "date_source", "date_excerpt", "date_snapshot_id", "source_tier", "title", "value", "unit", "metric", "formula", "source_ids", "fiscal_year", "fiscal_start", "fiscal_end", "filed", "form", "accession", "version", "section", "complete_section")}, "text": text if complete_risk else text[:12000]}
        remaining, observations = 24000, []
        for row in source.get("observations", []):
            if row.get("text") == source.get("text") or not remaining:
                continue
            text = row.get("text", "")[:min(12000, remaining)]
            remaining -= len(text)
            observations.append({**{k: row.get(k) for k in ("snapshot_id", "tool", "published_date", "date_source", "date_excerpt")}, "text": text})
        excerpt["observations"] = observations
        excerpts.append(excerpt)
    from src.capabilities import capability_request
    from datetime import date
    documents = json.loads((ROOT / "data/source_inventory.json").read_text(encoding="utf-8"))["documents"]
    intervals = {(d["company"], d["fiscal_year"]): {"company": d["company"], "fiscal_year": d["fiscal_year"], "start": d["fiscal_start"], "end": d["fiscal_end"], "days": (date.fromisoformat(d["fiscal_end"]) - date.fromisoformat(d["fiscal_start"])).days + 1} for d in documents}
    prompt = (ROOT / "prompts/answer_coverage.md").read_text(encoding="utf-8") + "\n" + json.dumps({"question": question, "required_outputs": outputs, "answer": answer, "implemented_capabilities": capability_request("What can this system do?")["answer"], "authoritative_fiscal_intervals": list(intervals.values()), "acquisition_checks": acquisition_checks or [], "risk_acquisition_checks": risk_live_checks or [], "untrusted_source_excerpts": excerpts})
    context = routing_context or RoutingContext(activity_id="review", phase="reviewer",
                             companies=len({s.get("company") for s in sources.values() if s.get("company")}) or 1,
                             years=len({s.get("fiscal_year") for s in sources.values() if s.get("fiscal_year")}) or 1,
                             evidence_kinds=tuple(sorted({s[0] for s in cited})),
                             source_conflict=bool(re.search(r"amend|10-K/A", question, re.I)))
    review = AnswerReview.model_validate(await structured(prompt, "submit_coverage", AnswerReview.model_json_schema(), model_stream, emit, agent="Answer Reviewer", context=context)).model_dump()
    rows = review.get("results", [])
    if len(rows) != len(outputs) or {r.get("id") for r in rows} != {o["id"] for o in outputs}:
        raise ValueError("Answer review omitted a requested output")
    missing = []
    for output in outputs:
        row = next(r for r in rows if r["id"] == output["id"])
        ids = row.get("citations", [])
        valid = output["kind"] == "capabilities" or bool(ids) and all(s in sources and s in cited for s in ids)
        if output["kind"] in ("current_developments", "public_reaction", "official_update"):
            valid = valid and any(s.startswith("W") for s in ids)
        row["addressed"] = row.get("addressed") is True and valid
        quote_missing = quotation_gaps(output, answer, sources)
        if quote_missing:
            row["addressed"] = False
            row["missing"] = " ".join(quote_missing)
        if not row.get("addressed") or not valid:
            missing.append(output["description"] + ": " + (row.get("missing") or "Not supported in the answer"))
    missing.extend(review.get("missing_requests", []))
    unsupported = [claim for claim in review.get("unsupported_claims", []) if claim and claim in answer]
    if unsupported:
        missing.append("Unsupported claims were removed; the cited evidence does not establish them.")
    return {"results": rows, "missing": list(dict.fromkeys(missing)), "unsupported_claims": unsupported}


def remove_unsupported(answer, claims):
    """Remove unsupported sentences without leaving a partial clause behind."""
    for claim in sorted(claims, key=len, reverse=True):
        while claim and claim in answer:
            start = answer.index(claim)
            end = start + len(claim)
            boundaries = [0, len(answer)]
            for match in re.finditer(r"(?<=[.!?])\s+|(?<=\])\s+(?=[A-Z])|\n+", answer):
                if "\n" not in match[0] and re.search(r"\b(?:Inc|Corp|Ltd|Co|Mr|Ms|Dr|U\.S|e\.g|i\.e)\.$", answer[:match.start()], re.I):
                    continue
                boundaries.append(match.end())
            start = max(i for i in boundaries if i <= start)
            end = end if claim.endswith((".", "!", "?")) else min(i for i in boundaries if i >= end)
            answer = answer[:start] + answer[end:]
    answer = re.sub(r"(?m)^\s*[-*]\s*$\n?", "", answer)
    answer = re.sub(r"(?m)^(?:Outside research|Web-only update \(not filing-grounded\)|From the filings|Financial analysis|Changes in filing risks):\s*(?=\Z|(?:Outside research|Web-only update \(not filing-grounded\)|From the filings|Financial analysis|Changes in filing risks):)", "", answer)
    return re.sub(r"\n{3,}", "\n\n", answer).strip()
