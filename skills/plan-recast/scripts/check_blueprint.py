"""Read one recast plan. This program has no execution or signing capability."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

MAX_BYTES = 1_000_000
SCHEMA = Path(__file__).resolve().parents[1] / "assets" / "blueprint.schema.json"
SCHEMA_DIGEST = "655bd1c4399b7b4373f45850485adf5dd91e59f5645c7e052c655c3ddcf1358d"
IDS = {f"G{i:02d}" for i in range(1, 15)}
KEYS = {"$schema", "$defs", "$ref", "title", "type", "const", "properties",
        "required", "additionalProperties", "items", "enum", "minLength",
        "maxLength", "pattern", "format", "minItems", "maxItems", "uniqueItems"}


class Invalid(ValueError):
    """Input cannot be checked without guessing."""


class Usage(argparse.ArgumentParser):
    def error(self, message):
        raise Invalid()


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise Invalid()
        obj[key] = value
    return obj


def reject(_):
    raise Invalid()


def decode(raw):
    # Even escaped lone surrogates must not enter canonical UTF-8.
    obj = json.loads(raw, object_pairs_hook=unique, parse_constant=reject)
    json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8")
    return obj


def load_plan(path):
    if path == "-":
        data = sys.stdin.buffer.read(MAX_BYTES + 1)
    else:
        file = Path(path)
        if not file.is_file() or file.stat().st_size > MAX_BYTES:
            raise Invalid()
        data = file.read_bytes()
    if len(data) > MAX_BYTES:
        raise Invalid()
    text = data.decode("utf-8").strip()
    if text.startswith(("{", "[")):
        return decode(text)
    lines = text.splitlines()
    fences = [i for i, line in enumerate(lines) if line.lstrip().startswith(("```", "~~~"))]
    if len(fences) != 2:
        raise Invalid()
    start, end = fences
    if lines[start] != "```json" or lines[end] != "```":
        raise Invalid()
    return decode("\n".join(lines[start + 1:end]))


def moment(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def conforms(v, spec, defs):
    """Only the keywords used by our bundled schema. No remote resolution."""
    if spec.keys() - KEYS:
        raise Invalid()
    if "$ref" in spec:
        ref = spec["$ref"]
        if set(spec) != {"$ref"} or not re.fullmatch(r"#/\$defs/[a-z]+", ref):
            raise Invalid()
        return conforms(v, defs[ref.split("/")[-1]], defs)
    if "const" in spec and v != spec["const"]:
        return False
    if "enum" in spec and v not in spec["enum"]:
        return False
    typ = spec.get("type")
    if not typ:
        return "const" in spec or "enum" in spec
    if typ == ["string", "null"] and v is None:
        return True
    if typ in ("string", ["string", "null"]):
        if not isinstance(v, str) or not spec.get("minLength", 0) <= len(v) <= spec.get("maxLength", MAX_BYTES):
            return False
        if (spec.get("minLength") and not v.strip()) or any(ord(c) < 32 for c in v):
            return False
        if "pattern" in spec and not re.fullmatch(spec["pattern"], v):
            return False
        if "format" in spec:
            if spec["format"] != "date-time":
                raise Invalid()
            try:
                moment(v)
            except ValueError:
                return False
        return True
    if typ == "array":
        if not isinstance(v, list) or not spec["minItems"] <= len(v) <= spec["maxItems"]:
            return False
        if not all(conforms(item, spec["items"], defs) for item in v):
            return False
        return not spec.get("uniqueItems") or len(set(v)) == len(v)
    if typ == "object":
        if spec["additionalProperties"] or set(spec["required"]) != spec["properties"].keys():
            raise Invalid()
        return (isinstance(v, dict) and v.keys() == spec["properties"].keys()
                and all(conforms(v[k], field, defs) for k, field in spec["properties"].items()))
    raise Invalid()


def fact_hash(plan, action):
    facts = {k: v for k, v in plan.items() if k != "actions"}
    facts["action"] = {k: v for k, v in action.items() if k not in ("digest", "state")}
    payload = json.dumps(facts, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def issue(result, rule, where, reason, code=1):
    result["issues"].append({"rule": rule, "at": where, "reason": reason})
    if result["exit"] == 0 or code == 1:
        result["exit"] = code


def review(plan, result, requested):
    raw = SCHEMA.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SCHEMA_DIGEST:
        raise Invalid()
    schema = decode(raw.decode("utf-8"))
    if not conforms(plan, schema, schema["$defs"]) or set(plan["gates"]) != IDS:
        issue(result, "B01", "plan", "Expected the closed 1.0 contract and all 14 gate IDs.")
        return
    scope = plan["scope"]
    now = datetime.now(timezone.utc)
    start = moment(scope["started_at"])
    if start > now:
        issue(result, "B02", "scope", "Run starts in the future.")
    for group in ("promises", "evidence", "actions"):
        if len({r["id"] for r in plan[group]}) != len(plan[group]):
            issue(result, "B03", group, "Duplicate record ID.")
    proofs = {p["id"]: p for p in plan["evidence"]}
    measured = set()
    for i, p in enumerate(plan["evidence"]):
        at = f"evidence[{i}]"
        if p["kind"] == "missing":
            if any(p[k] is not None for k in ("source", "observed_at", "valid_until")):
                issue(result, "B04", at, "A gap cannot contain an observation.")
            continue
        if not all(p[k] for k in ("source", "observed_at", "valid_until")):
            issue(result, "B05", at, "Missing pointer or time interval.", 2)
            continue
        observed, expiry = moment(p["observed_at"]), moment(p["valid_until"])
        if observed > now or observed >= expiry:
            issue(result, "B06", at, "Invalid observation interval.")
        if p["kind"] == "current" and (observed < start or p["run"] != scope["run"]):
            issue(result, "B07", at, "Observation is from another run.")
        if p["kind"] == "prior" and (p["run"] == scope["run"] or observed >= start):
            issue(result, "B08", at, "Prior evidence must predate this run.")
        if p["kind"] in {"current", "prior"}:
            if not p["artifact_sha256"] or any(p[k] != scope[k] for k in
                                               ("revision", "input_sha256", "artifact_sha256")):
                issue(result, "B09", at, "Measurement has no artifact or mismatched fingerprints.")
            elif expiry <= now:
                issue(result, "B10", at, "Measurement expired.", 2)
            else:
                measured.add(p["id"])
    for i, p in enumerate(plan["promises"]):
        at = f"promises[{i}]"
        delivery, effect = p["delivered_by"], p["measured_by"]
        if p["delivery"] in {"done", "partial"}:
            if delivery not in measured:
                issue(result, "B11", at, "Delivery needs measured evidence.")
        elif delivery is not None:
            issue(result, "B12", at, "Undelivered item cites delivery.")
        if p["effect"] == "unknown":
            if effect is not None:
                issue(result, "B13", at, "Unknown effect cannot cite a result.")
        elif effect not in measured or delivery not in measured:
            issue(result, "B14", at, "Effect requires delivery and an observed outcome.")
        elif proofs[effect]["source"] == proofs[delivery]["source"]:
            issue(result, "B15", at, "Cite the outcome separately from delivery.")
    for gate, g in plan["gates"].items():
        p = proofs.get(g["proof"])
        if p is None:
            issue(result, "B16", gate, "Unknown evidence reference.", 2)
            continue
        if g["status"] != "pass" and not g["reason"].strip():
            issue(result, "B17", gate, "Explain the exception, gap or failure.")
        if g["status"] == "pass" and p["id"] not in measured:
            issue(result, "B18", gate, "A pass requires a current or reusable measurement.")
        if g["level"] == "host" and g["status"] == "pass" and p["kind"] != "current":
            issue(result, "B19", gate, "Host enforcement needs a current observation.")
    found = False
    for i, action in enumerate(plan["actions"]):
        at = f"actions[{i}]"
        digest = fact_hash(plan, action)
        requested_here = action["id"] == requested
        found |= requested_here
        ready = action["state"] == "verify"
        if action["revision"] != scope["revision"]:
            issue(result, "B20", at, "Action refers to a different revision.")
        if action["digest"] is not None and action["digest"] != digest:
            issue(result, "B21", at, "Facts changed. Discard the old request.")
        states = {plan["gates"][k]["status"] for k in action["requires"]}
        if ready or requested_here:
            if "G14" not in action["requires"]:
                issue(result, "B28", at, "External review must include the authorization boundary.")
            if "fail" in states or "na" in states:
                issue(result, "B22", at, "Required gate failed or was waived.")
            if "unknown" in states:
                issue(result, "B23", at, "Required evidence is incomplete.", 2)
            if not (action["authority_ref"] and action["expires_at"] and action["digest"]):
                issue(result, "B24", at, "Incomplete request binding.", 2)
            elif moment(action["expires_at"]) <= now:
                issue(result, "B25", at, "Request expired.")
        if requested_here:
            issue(result, "B26", at, "External authorization cannot be verified offline.", 2)
        result["actions"].append({"at": at, "facts_sha256": digest,
                                  "review": "external-check-required" if ready else "hold"})
    if requested and not found:
        issue(result, "B27", "actions", "Action not found.", 2)


def main():
    parser = Usage(description=__doc__)
    parser.add_argument("plan", help="JSON, a Markdown view or - for standard input")
    parser.add_argument("--action", help="Inspect one action for missing execution evidence")
    parser.add_argument("--json", action="store_true")
    result = {"exit": 0, "scope": "contract only", "issues": [], "actions": []}
    try:
        args = parser.parse_args()
        review(load_plan(args.plan), result, args.action)
    except (ValueError, OSError, KeyError, TypeError, RecursionError, OverflowError):
        issue(result, "B00", "input", "Cannot read a unique UTF-8 plan or supported schema.", 2)
    if result["exit"]:
        result["actions"] = []
    if "--json" in sys.argv:
        print(json.dumps(result, sort_keys=True))
    else:
        print("Plan contract", result["exit"], "(no execution permission)")
        for problem in result["issues"]:
            print(*problem.values())
        for row in result["actions"]:
            print(row["at"], row["review"], row["facts_sha256"])
    return result["exit"]


if __name__ == "__main__":
    sys.exit(main())
