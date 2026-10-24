"""Bounded source-entailment review; deterministic removals use original offsets.

Quote validation establishes provenance, not entailment. The reviewer still decides
whether a real excerpt supports the whole claim, including its qualifications.
"""

import json
import re
from dataclasses import asdict, dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from src.request_plan import structured
from src.source_collection import ROOT


class Quote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_id: str = Field(min_length=1)
    text: str = Field(min_length=1)


class Check(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit_id: str
    verdict: Literal["supported", "unsupported", "nonfactual"]
    quotes: list[Quote]
    reason: str = Field(min_length=1, max_length=600)


class GroundingReview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    checks: list[Check]


class GroundingProtocolError(ValueError):
    """Controlled diagnostic that never includes provider response text."""


def trusted_request_context(sources, *, research_windows=None, outputs=()):
    return {
        'research_windows': research_windows or {},
        'requested_outputs': [{k:o.get(k) for k in ('id','kind','timeframe','year')} for o in outputs],
        'structural_headings': ['Financial analysis:', 'From the filings:', 'Outside research:',
            'Changes in filing risks:', 'Requested research windows:', 'Original-report financial observations:',
            'Verified observations and calculations:', 'Unresolved outputs:'],
        'calculation_contract': {
            'difference': 'A dollar difference subtracts amounts in the same currency; it is not a margin.',
            'margin': 'Profit margin = compatible profit / revenue * 100; its unit is percent.',
            'fiscal_years': 'Fiscal-year labels follow actual issuer reporting dates, not necessarily January through December.'},
        'published_artifacts': {sid: {'bundle_id':s.get('bundle_id'), 'inspection_url':s.get('inspection_url')}
            for sid,s in sources.items() if sid.startswith('C')},
    }


@dataclass(frozen=True)
class AnswerUnit:
    unit_id: str
    start: int
    end: int
    text: str
    kind: str


_CITATION = re.compile(r"\[([SFCW]\d+)\]")
_END = re.compile(r'''[.!?]["'”’)]*(?:[ \t]*\[[SFCW]\d+\])*''')


def answer_units(answer):
    """Keep Markdown rows/headings atomic; split prose conservatively.

    Short capitalized tokens and dotted initials are potential abbreviations.
    Keeping those inside a sentence avoids splitting company names or U.S. text.
    No model-authored substring is used to locate a removal.
    """
    units, offset, fenced = [], 0, False
    lines = answer.splitlines(keepends=True)
    for index, line in enumerate(lines):
        raw = line.rstrip("\r\n")
        left, right = len(raw) - len(raw.lstrip()), len(raw.rstrip())
        body = raw[left:right]
        if not body:
            offset += len(line)
            continue
        kind = "prose"
        if body.startswith("```") or fenced:
            kind = "code"
            if body.startswith("```"):
                fenced = not fenced
        elif body.startswith("|"):
            cells = body.strip("|").split("|")
            separator = all(re.fullmatch(r"\s*:?-{3,}:?\s*", cell) for cell in cells)
            next_line = lines[index + 1].strip() if index + 1 < len(lines) else ""
            next_cells = next_line.strip("|").split("|")
            header = next_line.startswith("|") and all(re.fullmatch(r"\s*:?-{3,}:?\s*", cell) for cell in next_cells)
            kind = "table_separator" if separator else "table_header" if header else "table_row"
        elif (re.match(r"#{1,6}\s", body) or body.rstrip("*").endswith(":")
              or re.fullmatch(r"(?:\*\*[^*\n]+\*\*|__[^_\n]+__)", body)):
            kind = "heading"
        starts = [left]
        if kind == "prose":
            for match in _END.finditer(raw, left, right):
                end = match.end()
                if end == right or not raw[end].isspace():
                    continue
                following = raw[end:right].lstrip()
                if not following or following[0].islower():
                    continue
                if match[0].startswith("."):
                    token = re.search(r"([\w.]+)\.$", raw[:match.start() + 1])
                    token = token[1] if token else ""
                    if "." in token or token[:1].isupper() and len(token) <= 4:
                        continue
                starts.append(end + len(raw[end:right]) - len(following))
        for start, end in zip(starts, starts[1:] + [right]):
            end = len(raw[:end].rstrip())
            units.append(AnswerUnit(f"U{len(units) + 1:04d}", offset + start,
                                    offset + end, raw[start:end], kind))
        offset += len(line)
    return units


def remove_units(answer, units, removed_ids):
    for unit in reversed(units):
        if unit.unit_id in removed_ids:
            answer = answer[:unit.start] + answer[unit.end:]
    # Remove empty list prefixes, but never search or rewrite factual text.
    answer = re.sub(r"(?m)^[ \t]*[-*][ \t]*$\n?", "", answer)
    answer = re.sub(r"(?m)^[ \t]+$", "", answer)
    return re.sub(r"\n{3,}", "\n\n", answer).strip()


def _normalized(value):
    return " ".join(value.split())


_METADATA = (
    "company", "kind", "published_date", "date_source", "date_excerpt",
    "date_snapshot_id", "source_tier", "title", "value", "unit", "metric",
    "label", "formula", "source_ids", "inputs", "fiscal_year", "fiscal_start",
    "fiscal_end", "filed", "form", "accession", "version", "section",
    "complete_section", "bundle_id", "inspection_url", "url",
    "output_ids",
    "start", "end", "period", "basis", "accounting_basis", "revision_basis",
    "status", "warnings", "evidence_kind", "provenance",
)


def _evidence(answer, sources, trusted_context):
    """Flatten source whitespace for copying without changing the source registry.

    Complete sections retain every word. Excerpt budgets apply after whitespace
    normalization, and quotes still require an exact whitespace-normalized match.
    """
    cited = set(_CITATION.findall(answer))
    pending = list(cited)
    while pending:
        for sid in sources.get(pending.pop(), {}).get("source_ids", []):
            if sid in sources and sid not in cited:
                cited.add(sid)
                pending.append(sid)
    records, limits = [], []
    for sid, source in sources.items():
        if sid not in cited:
            continue
        record = {k: source[k] for k in _METADATA if k in source}
        record["source_id"] = sid
        text = _normalized(source.get("text", ""))
        complete = source.get("section") == "risk_factors" and source.get("complete_section")
        record["text"] = text if complete else text[:30000]
        if record["text"] != text:
            limits.append(f"{sid}: source text truncated to 30000 characters")
        observations, remaining = [], 60000
        for row in source.get("observations", []):
            observed = _normalized(row.get("text", ""))
            if observed == text:
                continue
            excerpt = observed if complete else observed[:min(30000, remaining)]
            if excerpt != observed:
                limits.append(f"{sid}: immutable observation text truncated")
            remaining = max(0, remaining - len(excerpt))
            observations.append({**{k: row[k] for k in ("snapshot_id", "tool", "published_date", "date_source", "date_excerpt") if k in row}, "text": excerpt})
        record["observations"] = observations
        records.append(record)
    if trusted_context:
        records.append({"source_id": "REQUEST_CONTEXT", "trusted_request_context": trusted_context})
    if cited - sources.keys():
        limits.append("Unregistered cited sources: " + ", ".join(sorted(cited - sources.keys())))
    return records, limits


def _quote_corpus(record):
    """Use individual scalar values and serialized metadata, without joining texts.

    Joining snapshots could accidentally authenticate a quote never present in a
    single immutable observation. JSON also permits quoting numeric metadata.
    """
    values = [json.dumps(record, ensure_ascii=False), json.dumps(record, ensure_ascii=False, sort_keys=True)]
    def visit(value):
        if isinstance(value, str):
            values.append(value)
        elif isinstance(value, dict):
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)
    visit(record)
    return [_normalized(value) for value in values]


def _heading_text(text):
    return re.sub(r"^#{1,6}\s*", "", text.strip()).strip("*_ \t").rstrip(":").strip()


def _mechanical_failure(row, unit, corpora, structural_headings):
    if row.verdict == "supported":
        if not row.quotes:
            return "Supported factual unit has no exact source quote"
        if any(not _normalized(q.text) or q.source_id not in corpora or
               not any(_normalized(q.text) in value for value in corpora[q.source_id]) for q in row.quotes):
            return "Supporting quote or source ID does not match supplied immutable evidence; copy an exact contiguous quote without paraphrase or ellipsis"
    elif row.verdict == "nonfactual":
        if unit.kind == "heading" and _heading_text(unit.text) not in structural_headings:
            return "Model-authored heading requires factual support; it is not a trusted structural heading"
        if unit.kind == "table_row":
            return "Table body row requires factual support"
        if _CITATION.search(unit.text):
            return "Citation-bearing unit requires factual support"
    return None


def _validate_checks(raw, expected, by_id, corpora, structural_headings):
    """Keep valid checks and lock rejections even if neighboring rows are invalid."""
    accepted, failures = {}, {}
    rows = raw.get("checks", []) if isinstance(raw, dict) else []
    if not isinstance(rows, list):
        rows = []
    groups = {uid: [] for uid in expected}
    bad_protocol = not isinstance(raw, dict) or set(raw) != {"checks"}
    for row in rows:
        uid = row.get("unit_id") if isinstance(row, dict) else None
        if not isinstance(uid, str) or uid not in groups:
            bad_protocol = True
            continue
        groups[uid].append(row)
    for uid, candidates in groups.items():
        # A corrective response cannot overturn any rejection from the first call,
        # including a rejection submitted with malformed metadata or duplicate IDs.
        rejected = next((r for r in candidates if r.get("verdict") == "unsupported"), None)
        if rejected is not None:
            try:
                accepted[uid] = Check.model_validate(rejected)
            except Exception:
                accepted[uid] = Check(unit_id=uid, verdict="unsupported", quotes=[],
                                      reason="Reviewer rejected this unit; malformed rejection metadata was discarded")
            continue
        if bad_protocol:
            failures[uid] = "Grounding response must contain only checks for the requested unit IDs"
        elif len(candidates) != 1:
            failures[uid] = "Grounding review must check this unit ID exactly once"
        else:
            try:
                row = Check.model_validate(candidates[0])
            except Exception:
                failures[uid] = "Grounding check violates the required verdict, quotes, or reason schema"
                continue
            failure = _mechanical_failure(row, by_id[uid], corpora, structural_headings)
            if failure:
                failures[uid] = failure
            else:
                accepted[uid] = row
    return accepted, failures


async def review_grounding(question, answer, sources, model_stream, emit, *,
                           routing_context, trusted_context=None):
    """Return repaired answer and explicit verification state; never call live tools.

    ``trusted_context`` contains independently computed request windows, published
    artifact descriptions, or local procedural facts, never model-written claims.
    One corrective call may repair only mechanically invalid units. Rejections and
    valid unaffected checks remain fixed. Persistent failures remove affected units.
    """
    units = answer_units(answer)
    records, limits = _evidence(answer, sources, trusted_context)
    errors, checks, removed = [], [], []
    repair = {"attempted": False, "issues": {}, "recovered_ids": [], "failed_ids": []}
    try:
        if len(units) > 160 or len(answer) > 40000:
            raise GroundingProtocolError("Answer exceeds grounding review limit (160 units / 40000 characters)")
        if len(records) > 128 or len(json.dumps(records)) > 800000:
            raise GroundingProtocolError("Source evidence exceeds grounding review limit (128 sources / 800000 characters); complete risk evidence was not truncated")
        if not units:
            raise GroundingProtocolError("No answer units available for grounding review")
        payload = {"original_question": question, "answer_units": [asdict(u) for u in units],
                   "required_unit_ids": [u.unit_id for u in units],
                   "untrusted_sources": records, "evidence_limits": limits}
        prompt = (ROOT / "prompts/claim_grounding.md").read_text(encoding="utf-8")
        corpora = {row["source_id"]: _quote_corpus(row) for row in records}
        by_id = {u.unit_id: u for u in units}
        structural_headings = {_heading_text(text) for text in (trusted_context or {}).get("structural_headings", []) if isinstance(text, str)}
        async def submit(request_payload):
            return await structured(prompt + "\n" + json.dumps(request_payload, ensure_ascii=False),
                                    "submit_grounding", GroundingReview.model_json_schema(),
                                    model_stream, emit, agent="Grounding Reviewer", context=routing_context)
        try:
            raw = await submit(payload)
            accepted, failures = _validate_checks(raw, list(by_id), by_id, corpora, structural_headings)
        except Exception as exc:
            accepted = {}
            failures = {uid: "Grounding verification unavailable: " + type(exc).__name__ for uid in by_id}
        if failures:
            repair["attempted"] = True
            repair["issues"] = dict(failures)
            repair_payload = {**payload, "required_unit_ids": list(failures),
                              "correction_issues": failures,
                              "locked_unsupported_ids": [uid for uid, row in accepted.items() if row.verdict == "unsupported"]}
            try:
                raw = await submit(repair_payload)
                corrected, remaining = _validate_checks(raw, list(failures), by_id, corpora, structural_headings)
                accepted.update(corrected)
                repair["recovered_ids"] = [uid for uid in failures if uid in corrected]
                failures = remaining
            except Exception as exc:
                failures = {uid: "Corrective grounding verification unavailable: " + type(exc).__name__ for uid in failures}
            repair["failed_ids"] = list(failures)
        for unit in units:
            row, failure = accepted.get(unit.unit_id), failures.get(unit.unit_id)
            checks.append({**(row.model_dump() if row else {"unit_id": unit.unit_id, "reason": failure}),
                           "verified": failure is None and row is not None})
            if failure or row is None or row.verdict == "unsupported":
                removed.append({"unit_id": unit.unit_id, "text": unit.text,
                                "reason": failure or (row.reason if row else "Unit has no valid grounding review")})
            if failure:
                errors.append(unit.unit_id + ": " + failure)
    except Exception as exc:
        errors.append("Grounding verification unavailable: " + (str(exc) if isinstance(exc, GroundingProtocolError) else type(exc).__name__))
        removed = [{"unit_id": u.unit_id, "text": u.text,
                    "reason": "Unit has no complete valid grounding review"} for u in units]
    repaired = remove_units(answer, units, {r["unit_id"] for r in removed})
    complete = not (removed or errors or limits)
    trace = {"agent": "Grounding Reviewer", "node": "claim_grounding",
             "complete": complete, "checked_units": len(checks), "total_units": len(units),
             "removed_units": removed, "errors": errors, "limits": limits, "repair": repair}
    emit({"type": "trace", "data": trace})
    return {"answer": repaired, "complete": complete, "removed_units": removed,
            "checks": checks, "errors": errors, "limits": limits,
            "units": [asdict(u) for u in units], "trace": trace}
