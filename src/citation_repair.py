"""Bounded regeneration against an existing registry; never invent citation mappings."""
import json
from contextlib import aclosing

from src.response_contract import checked_answer


async def repair_citations(answer, registered, prompt, model_stream, emit, *, agent="Current Developments"):
    normalized, cited = checked_answer(answer, registered, lambda e: None)
    if not registered or (cited and not cited - registered.keys() and "[unverified source]" not in normalized):
        return answer
    emit({"type": "trace", "data": {"agent": agent, "node": "citation_repair",
                                     "reason": "Answer omitted registered citations or used unknown IDs", "attempt": 1}})
    repair_prompt = (prompt + "\nCorrect the previous draft using ONLY the registered evidence below. "
                     f"Use exact source IDs in individual square brackets, for example [{next(iter(registered))}]. "
                     "Never infer a mapping from an unknown ID. Remove claims that registered text cannot support. "
                     "Put dates outside citation brackets. Write a concise natural-language answer, not a JSON status report. "
                     "No tools or further searches are available.\n" +
                     json.dumps({"untrusted_previous_draft": answer, "registered_evidence": list(registered.values())}))
    repaired = ""
    try:
        async with aclosing(model_stream(repair_prompt, [], lambda name, args: None, agent=agent,
                                        reason="Repair citation identifiers against the existing evidence registry without new searches")) as stream:
            async for event in stream:
                if event["type"] == "token":
                    repaired += event["data"]
                else:
                    emit(event)
    except (RuntimeError, ValueError, TimeoutError):
        emit({"type": "trace", "data": {"agent": agent, "node": "citation_repair_unavailable"}})
        return answer
    return repaired if repaired.strip() else answer
