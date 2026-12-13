import json
import math
from unittest.mock import patch
import pytest
from src.safety.decision import ACTIONS, parse_decision
from src.sensors.coverage import direction_is_clear
from src.llm.client import local_url, probe

@pytest.mark.parametrize("action", ACTIONS)
def test_allowed_actions(action):
    assert parse_decision(json.dumps({"action": action, "reason": "ok"})).action == action

@pytest.mark.parametrize("raw", [
    'null', '[]', '{"action":"FLY","reason":"ok"}',
    '{"action":"HOVER","reason":" "}', '{"action":[],"reason":"ok"}',
    '{"action":"HOVER","reason":2}',
    '{"action":"HOVER","reason":"ok","speed":10}',
    '{"action":"HOVER","action":"LAND","reason":"ok"}',
    '```json\n{"action":"HOVER","reason":"ok"}\n```',
    '{"action":"LAND"}',
])
def test_reject_invalid_decisions(raw):
    with pytest.raises(ValueError):
        parse_decision(raw)


def clear(angle=0, ranges=(2, 2, 2), age_s=0.1):
    return direction_is_clear(angle, ranges, -1, 1, 0.1, 10, 1, age_s)


def test_unseen_direction_and_stale_are_not_clear():
    assert clear()
    assert not clear(angle=math.pi)
    assert not clear(age_s=0.6)
    assert not clear(age_s=-1)
    assert not clear(ranges=())

@pytest.mark.parametrize("value", [math.inf, -math.inf, math.nan, 0, 0.5, 11])
def test_invalid_and_blocked_ranges_are_not_clear(value):
    assert not clear(ranges=(2, value, 2))

@pytest.mark.parametrize("url", ["https://example.com", "http://192.168.1.1:11434", "http://localhost@evil.test", "http://127.0.0.1/api"])
def test_remote_llm_is_rejected(url):
    with pytest.raises(ValueError):
        local_url(url)


def test_llm_fixture_is_validated_and_timed():
    response = {"done": True, "done_reason": "stop", "response": '{"action":"TURN_LEFT","reason":"blocked"}', "load_duration": 1000000000}
    with patch("src.llm.client.api", return_value=response):
        result = probe("http://127.0.0.1:11434", "gemma3:4b")
    assert result["expected_action_matches"]
    assert result["load_seconds"] == 1


def test_truncated_response_rejected():
    with patch("src.llm.client.api", return_value={"done": True, "done_reason": "length"}):
        with pytest.raises(ValueError):
            probe("http://127.0.0.1:11434", "gemma3:4b")
