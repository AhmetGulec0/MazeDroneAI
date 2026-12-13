"""Strict output contract. Parsing never sends flight commands."""
import json
from dataclasses import dataclass

ACTIONS = ("MOVE_FORWARD", "TURN_LEFT", "TURN_RIGHT", "TURN_AROUND", "HOVER", "LAND")
SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {"action": {"type": "string", "enum": list(ACTIONS)},
                   "reason": {"type": "string", "minLength": 1, "maxLength": 500}},
    "required": ["action", "reason"],
}

@dataclass(frozen=True)
class Decision:
    action: str
    reason: str


def parse_decision(raw: str) -> Decision:
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result
    value = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(value, dict) or set(value) != {"action", "reason"}:
        raise ValueError("Exactly action and reason are required")
    if not isinstance(value["action"], str) or value["action"] not in ACTIONS:
        raise ValueError("Unsupported action")
    reason = value["reason"]
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
        raise ValueError("reason must contain 1..500 characters")
    return Decision(value["action"], reason)
