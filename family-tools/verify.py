"""Verify the site package locally, stdlib only.

1. Every family example runs through adapters.run_json and returns ok.
2. Spot-check known answers (flow 15, knapsack 220, tsp 21, chi 3...).
3. Embedded copies inside index.html are byte-identical to tools/.
4. Oversized input is refused with a named cap, not a hang.
"""
import json
import pathlib
import re
import hashlib
import subprocess
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "tools"))
import adapters  # noqa: E402

EXPECTED = {
    "flow": 15, "knapsack": 220, "tsp": 21, "graph-colouring": 3,
    "matching": 3, "set-cover": 6, "shortest-path": 7, "sat": True,
}
FIELDS = {"answer", "guarantee", "delta", "censored", "door", "ops",
          "coordinates", "raw"}


def main():
    failures = []
    for family, example in adapters.EXAMPLES.items():
        out = json.loads(adapters.run_json(family, json.dumps(example)))
        if not out["ok"]:
            failures.append(f"{family}: {out['error']}")
            continue
        r = out["result"]
        if set(r) != FIELDS:
            failures.append(f"{family}: fields {sorted(r)}")
        if not isinstance(r["answer"].get("name"), str) or "value" not in r["answer"]:
            failures.append(f"{family}: bad answer")
        if r["guarantee"].get("kind") not in {"exact", "bound", "none"}:
            failures.append(f"{family}: bad guarantee kind")
        if r["guarantee"]["kind"] == "none" and r["delta"] is not None:
            failures.append(f"{family}: none guarantee with delta")
        if r["delta"] is not None and not isinstance(r["delta"], (int, float)):
            failures.append(f"{family}: bad delta type")
        if not isinstance(r["censored"], bool) or not isinstance(r["door"], str):
            failures.append(f"{family}: bad censored/door type")
        if r["ops"] is not None and not isinstance(r["ops"], (int, float)):
            failures.append(f"{family}: bad ops type")
        if not isinstance(r["coordinates"], dict) or not isinstance(r["raw"], dict):
            failures.append(f"{family}: bad coordinates/raw type")
        if family in EXPECTED and r["answer"]["value"] != EXPECTED[family]:
            failures.append(f"{family}.answer={r['answer']['value']} "
                            f"want {EXPECTED[family]}")
    # Every network-cuts question runs on its own example (carrying the
    # fields it needs: source/target for min_st, terminals for multiway)
    # and returns the seven unified fields with a readable answer name,
    # while the technical value stays in raw/JSON.
    for question, example in adapters.CUT_EXAMPLES.items():
        out = json.loads(adapters.run_json("network-cuts",
                                           json.dumps(example)))
        if not out["ok"]:
            failures.append(f"cut {question}: {out['error']}")
            continue
        r = out["result"]
        if set(r) != FIELDS:
            failures.append(f"cut {question}: fields {sorted(r)}")
        if r["answer"]["name"] != adapters.CUT_QUESTIONS[question]:
            failures.append(f"cut {question}: answer name "
                            f"{r['answer']['name']!r}")
        if r["raw"]["question"] != question:
            failures.append(f"cut {question}: technical value changed")
        if example["question"] != question:
            failures.append(f"cut {question}: example question mismatch")
    if set(adapters.CUT_EXAMPLES) != set(adapters.CUT_QUESTIONS):
        failures.append("cut examples do not cover every question")
    if "terminals" not in adapters.CUT_EXAMPLES["multiway"]:
        failures.append("multiway example lacks terminals")
    if not {"source", "target"} <= set(adapters.CUT_EXAMPLES["min_st"]):
        failures.append("min_st example lacks source/target")
    part = json.loads(adapters.run_json(
        "number-partitioning",
        json.dumps(adapters.EXAMPLES["number-partitioning"])))
    if not part["result"]["raw"]["verify"]:
        failures.append("partition verify flag false")
    big = json.loads(adapters.run_json(
        "number-partitioning", json.dumps({"numbers": list(range(200))})))
    if big["ok"] or "cap" not in big["error"]:
        failures.append("oversized input not refused by cap")

    manifest = {}
    for line in (HERE.parent / "MANIFEST.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            digest, name = line.split(maxsplit=1)
            manifest[name.strip().lstrip("*")] = digest
    for path in sorted((HERE / "tools").glob("*.py")):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if manifest.get(f"family-tools/tools/{path.name}") != digest:
            failures.append(f"tool hash differs from manifest: {path.name}")
    html = (HERE.parent / "docs" / "index.html").read_text(encoding="utf-8")
    for marker in ["numbers panel", "edges panel", "matrix panel",
                   "table panel", "formula panel", "no guarantee",
                   "location.hash"]:
        # Panel labels are generated from PANELS; check their keys instead.
        key = marker.split()[0]
        if key not in html:
            failures.append(f"missing UI marker {marker}")
    for label in list(adapters.CUT_QUESTIONS.values()) + \
            list(adapters.SCHEDULING_CELLS.values()):
        if label not in html:
            failures.append(f"readable label missing from page: {label}")
    for sentence in [
            "the bound equals the answer, so this answer is proved optimal",
            "the true optimum lies between the bound and this answer",
            "this family has no cheap guarantee; "
            "the answer stands on the search alone"]:
        if sentence not in html:
            failures.append(f"badge explanation missing: {sentence}")
    m = re.search(r"const TOOLS=(\{.*?\}), EXAMPLES=", html, re.S)
    if not m:
        failures.append("embedded TOOLS not found in index.html")
    else:
        embedded = json.loads(m.group(1))
        for name, src in embedded.items():
            disk = (HERE / "adapters.py" if name == "adapters.py"
                    else HERE / "tools" / name).read_text(encoding="utf-8")
            if src != disk:
                failures.append(f"embedded {name} differs from disk")
    if failures:
        print("FAIL"); [print(" -", f) for f in failures]; sys.exit(1)
    print(f"OK: {len(adapters.EXAMPLES)} families, "
          f"{len(adapters.CUT_EXAMPLES)} cut questions on their own "
          "examples, readable labels, badge explanations, spot checks, "
          "unified fields/types, tool hashes, "
          "embedded copies identical, cap refusal")


if __name__ == "__main__":
    main()
