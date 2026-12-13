"""Local Ollama API; synthetic contract probe, never a sensor measurement."""
import json
import time
from urllib.request import Request, build_opener, ProxyHandler
from urllib.parse import urlparse
from dataclasses import asdict
from src.safety.decision import SCHEMA, parse_decision


def local_url(url):
    p = urlparse(url)
    if p.scheme != "http" or p.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("Only loopback Ollama HTTP endpoints are permitted")
    if p.username or p.password or p.query or p.fragment or p.path not in ("", "/"):
        raise ValueError("Expected a bare local API base URL")
    return url.rstrip("/")


def api(base, path, payload=None, timeout=120):
    url = local_url(base) + path
    body = None if payload is None else json.dumps(payload).encode()
    request = Request(url, data=body, headers={"Content-Type": "application/json"})
    # Do not send a local prompt via proxy configuration.
    with build_opener(ProxyHandler({})).open(request, timeout=timeout) as response:
        return json.load(response)


def probe(base, model, timeout=120):
    started = time.perf_counter()
    response = api(base, "/api/generate", {
        "model": model, "stream": False, "format": SCHEMA,
        "prompt": "Synthetic contract test, no live sensor data. Front blocked, left clear. "
                  "Choose TURN_LEFT and give a brief reason. Return only JSON matching: " + json.dumps(SCHEMA),
        "options": {"temperature": 0, "seed": 42, "num_ctx": 2048, "num_predict": 128},
        "keep_alive": "2m",
    }, timeout)
    elapsed = time.perf_counter() - started
    if response.get("done") is not True or response.get("done_reason") == "length":
        raise ValueError("Incomplete or truncated LLM response")
    decision = parse_decision(response["response"])
    return {"decision": asdict(decision), "wall_seconds": elapsed,
            "load_seconds": response.get("load_duration", 0) / 1e9,
            "total_seconds": response.get("total_duration", 0) / 1e9,
            "eval_count": response.get("eval_count"),
            "eval_seconds": response.get("eval_duration", 0) / 1e9,
            "expected_action_matches": decision.action == "TURN_LEFT"}
