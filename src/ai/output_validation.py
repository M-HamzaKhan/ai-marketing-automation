"""Check the model's reply before anything is saved. These checks do not replace human review."""
import json
import re

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from src.ai.prompts import ALLOWED_FIELDS, LIMITS

FORBIDDEN = {
    "a number, percentage or amount": r"[0-9%$€£]",
    "a guarantee": r"\bguarantee",
    "a claim of agreement or approval":
        r"\b(you (have )?(agreed|applied)|pre-?approved|pre-?selected|you('ve| have) been (approved|selected))",
    "a link or email address": r"https?://|www\.|\S+@\S+",
    "a sensitive financial detail": r"\b(your balance|your loans?|debt|overdraft|in default)\b",
}


def _text(name: str):
    return Field(min_length=1, max_length=LIMITS[name])


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    segment_summary: str = _text("segment_summary")
    recommended_message_angle: str = _text("recommended_message_angle")
    draft_subject: str = _text("draft_subject")
    draft_message: str = _text("draft_message")
    personalization_fields_used: list[str] = Field(max_length=5)
    cautions: list[str] = Field(min_length=1, max_length=8)


class InvalidOutput(ValueError):
    pass


def parse_gemini_response(response: dict) -> Draft:
    try:
        candidate = response["candidates"][0]
        if candidate.get("finishReason", "STOP") != "STOP":
            raise InvalidOutput(f"Model stopped early: {candidate['finishReason']}")
        text = "".join(p.get("text", "") for p in candidate["content"]["parts"]
                       if not p.get("thought"))
    except (KeyError, IndexError, TypeError, AttributeError):
        raise InvalidOutput("The response has no text candidate")
    try:
        draft = Draft.model_validate(json.loads(text))
    except json.JSONDecodeError:
        raise InvalidOutput("The reply is not valid JSON")
    except ValidationError as error:
        problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors())
        raise InvalidOutput(problems)
    if extra := set(draft.personalization_fields_used) - set(ALLOWED_FIELDS):
        raise InvalidOutput(f"Fields not allowed for personalisation: {sorted(extra)}")
    message = f"{draft.draft_subject}\n{draft.draft_message}"
    found = [label for label, pattern in FORBIDDEN.items()
             if re.search(pattern, message, re.IGNORECASE)]
    if found:
        raise InvalidOutput("The draft contains " + ", ".join(found))
    return draft
