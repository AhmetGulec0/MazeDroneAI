"""Real local LLM probe with a clearly labelled synthetic prompt."""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.llm.client import api, local_url, probe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default="gemma3:4b", choices=["gemma3:4b", "gemma3:1b"])
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parents[1] / "results/llm.json")
    args = parser.parse_args()
    report = {"timestamp": datetime.now(timezone.utc).isoformat(), "model": args.model,
              "sensor_input": "SYNTHETIC_CONTRACT_PROBE", "flight_commands_sent": False}
    code = 1
    try:
        local_url(args.url)
        report["server"] = api(args.url, "/api/version", timeout=5)
        models = api(args.url, "/api/tags", timeout=5)["models"]
        entry = next((m for m in models if m.get("name") == args.model), None)
        if entry is None:
            raise RuntimeError(f"Model missing: run ollama pull {args.model}")
        report["model_digest"] = entry["digest"]
        pinned = json.loads((Path(__file__).resolve().parents[1] / "config/versions.json").read_text(encoding="utf-8"))["model_digest"]
        if args.model == "gemma3:4b" and entry["digest"].removeprefix("sha256:") != pinned:
            raise RuntimeError("Model digest differs from pinned registry baseline; review versions.json")
        report["first_request"] = probe(args.url, args.model, args.timeout)
        report["warm_request"] = probe(args.url, args.model, args.timeout)
        report["running_models"] = api(args.url, "/api/ps", timeout=5)
        report["status"] = "PASS" if all(report[k]["expected_action_matches"] for k in ("first_request", "warm_request")) else "FAIL"
        code = 0 if report["status"] == "PASS" else 1
    except Exception as exc:
        report.update(status="FAIL", error=str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return code

if __name__ == "__main__":
    raise SystemExit(main())
