"""Model-facing assigned requests; original questions remain available to review."""


def assigned_question(state: dict, *kinds: str) -> str:
    descriptions = [output["description"] for output in state.get("request_plan", {}).get("outputs", [])
                    if output["kind"] in kinds and output.get("description")]
    return "\n".join(descriptions) if descriptions else state["question"]


def retrieval_question(state: dict) -> str:
    """Keep exact-repeat retrieval stable without broadening mixed-worker tasks."""
    outputs = state.get("request_plan", {}).get("outputs", [])
    if outputs and all(output["kind"] in ("filing_explanation", "official_update") for output in outputs):
        return state.get("original_question", state["question"])
    return assigned_question(state, "filing_explanation", "official_update")
