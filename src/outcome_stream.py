"""Stream only answer text from a combined worker completion, never tool JSON."""

from pydantic import TypeAdapter, ValidationError

PARTIAL_OBJECT = TypeAdapter(dict)


class OutcomeStream:
    def __init__(self, conversation):
        self.conversation = conversation
        self.text = ""
        self.call = None

    def update(self, delta):
        if not self.conversation.combined_outcome or delta["name"] != "report_outcome":
            return ""
        if self.call is not None and self.call != delta["index"]:
            return ""
        try:
            value = PARTIAL_OBJECT.validate_json(delta["arguments"], experimental_allow_partial="trailing-strings")
        except ValidationError:
            return ""
        answer = value.get("answer")
        if (not isinstance(answer, str) or not answer.strip()
                or not self.conversation.validators["report_outcome"].is_valid(value)
                or (value.get("status") == "complete") != (not value.get("missing"))):
            return ""
        if not answer.startswith(self.text):
            raise RuntimeError("Streamed completion changed its answer prefix")
        self.call = delta["index"]
        extra = answer[len(self.text):]
        self.text = answer
        return extra
