"""Unified JSON adapter over the 13 family tools.

One entry point: run(family, payload) -> JSON-ready dict.
Same file runs locally (verify.py) and in the browser (Pyodide worker),
so what a visitor runs is byte-identical to what was tested.
Input caps keep a browser tab from hanging on an oversized instance;
the tools themselves are unchanged copies in tools/.
"""
import importlib
import json
import math
from fractions import Fraction

TOOLS = {
    "subset-sum": "subset_sum", "sat": "sat", "knapsack": "knapsack",
    "shortest-path": "shortest_path", "flow": "flow",
    "factorization": "factorization", "matching": "matching",
    "tsp": "tsp", "set-cover": "set_cover", "scheduling": "scheduling",
    "network-cuts": "network_cuts", "graph-colouring": "graph_colouring",
    "number-partitioning": "partition",
}

EXAMPLES = {
    "subset-sum": {"weights": [3, 7, 11, 19, 29, 41, 53, 67], "target": 72},
    "sat": {"cnf": [[1, 2], [-1, 3], [-2, -3], [1, -3]]},
    "knapsack": {"items": [[10, 60], [20, 100], [30, 120]], "capacity": 50},
    "shortest-path": {"n": 5, "edges": [[0, 1, 2], [0, 2, 5], [1, 2, 1],
                                        [1, 3, 4], [2, 3, 1], [3, 4, 3],
                                        [2, 4, 7]], "source": 0, "target": 4},
    "flow": {"n": 4, "edges": [[0, 1, 10], [0, 2, 5], [1, 2, 15],
                               [1, 3, 10], [2, 3, 10]], "source": 0,
             "sink": 3},
    "factorization": {"n": 360360},
    "matching": {"n_left": 3, "n_right": 3,
                 "edges": [[0, 0], [0, 1], [1, 1], [2, 1], [2, 2]]},
    "tsp": {"dist": [[0, 2, 9, 10], [1, 0, 6, 4], [15, 7, 0, 8],
                     [6, 3, 12, 0]]},
    "set-cover": {"universe": [1, 2, 3, 4, 5],
                  "sets": [[1, 2, 3], [2, 4], [3, 4, 5], [1, 5]],
                  "costs": [3, 2, 3, 2]},
    "scheduling": {"cell": "1||sum wC",
                   "jobs": [{"p": 3, "w": 2, "d": 5}, {"p": 2, "w": 1, "d": 4},
                            {"p": 4, "w": 3, "d": 9}, {"p": 1, "w": 1, "d": 3}]},
    "network-cuts": {"n": 5, "question": "max_cut",
                     "edges": [[0, 1, 3], [1, 2, 2], [2, 3, 4], [3, 4, 1],
                               [0, 4, 2], [1, 3, 5]]},
    "graph-colouring": {"n": 5, "edges": [[0, 1], [1, 2], [2, 0], [2, 3],
                                         [3, 4]]},
    "number-partitioning": {"numbers": [7, 3, 11, 5, 13, 2, 9]},
}

CAPS = {"list": 400, "edges": 2000, "matrix": 60, "n": 2000}

# Readable display names; the technical values stay as they are in JSON.
CUT_QUESTIONS = {
    "min_st": "minimum s-t cut",
    "global_min": "global minimum cut",
    "max_cut": "maximum cut",
    "min_bisection": "minimum bisection",
    "multiway": "multiway cut",
    "sparsest": "sparsest cut",
}

_CUT_EDGES = [[0, 1, 3], [1, 2, 2], [2, 3, 4], [3, 4, 1],
              [0, 4, 2], [1, 3, 5]]
# One working example per cut question, carrying the fields it needs.
CUT_EXAMPLES = {
    "min_st": {"n": 5, "question": "min_st", "edges": _CUT_EDGES,
               "source": 0, "target": 4},
    "global_min": {"n": 5, "question": "global_min", "edges": _CUT_EDGES},
    "max_cut": {"n": 5, "question": "max_cut", "edges": _CUT_EDGES},
    "min_bisection": {"n": 6, "question": "min_bisection",
                      "edges": _CUT_EDGES + [[4, 5, 3], [2, 5, 1]]},
    "multiway": {"n": 5, "question": "multiway", "edges": _CUT_EDGES,
                 "terminals": [0, 2, 4]},
    "sparsest": {"n": 5, "question": "sparsest", "edges": _CUT_EDGES},
}

# Graham cells that run on the job table (p, w, d per job).
SCHEDULING_CELLS = {
    "1||sumC": "1||sumC — one machine, total completion time",
    "1||sum wC": "1||sum wC — one machine, weighted completion time",
    "1||Lmax": "1||Lmax — one machine, maximum lateness",
    "1||sumU": "1||sumU — one machine, number of late jobs",
    "1|prec|Lmax": "1|prec|Lmax — precedence, maximum lateness",
    "1|rj,prmp|sumC": "1|rj,prmp|sumC — release dates, preemptive, total completion time",
    "1|rj,prmp|Lmax": "1|rj,prmp|Lmax — release dates, preemptive, maximum lateness",
    "1||sum wU": "1||sum wU — one machine, weighted late jobs",
    "1||sum wT": "1||sum wT — one machine, weighted tardiness",
    "1|rj|sumC": "1|rj|sumC — release dates, total completion time",
    "1|rj|Lmax": "1|rj|Lmax — release dates, maximum lateness",
    "1|prec|sumC": "1|prec|sumC — precedence, total completion time",
    "P||sumC": "P||sumC — parallel machines, total completion time",
    "P|prmp|Cmax": "P|prmp|Cmax — parallel machines, preemptive makespan",
    "P||Cmax": "P||Cmax — parallel machines, makespan",
    "P|intree,pj=1|Cmax": "P|intree,pj=1|Cmax — in-tree precedence, unit jobs, makespan",
    "P|outtree,pj=1|Cmax": "P|outtree,pj=1|Cmax — out-tree precedence, unit jobs, makespan",
}


def _clean(x):
    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, (set, frozenset)):
        return sorted(_clean(v) for v in x)
    if isinstance(x, Fraction):
        return float(x)
    if isinstance(x, float) and (math.isinf(x) or math.isnan(x)):
        return str(x)
    return x


def _cap(seq, limit, name):
    if len(seq) > limit:
        raise ValueError(f"{name}: {len(seq)} over browser cap {limit}; "
                         "run the tool locally for larger instances")
    return seq


def run(family, payload):
    if family not in TOOLS:
        raise ValueError(f"unknown family {family!r}")
    if not isinstance(payload, dict):
        raise ValueError("input must be a JSON object")
    tool = importlib.import_module(TOOLS[family])
    p = payload

    if family == "subset-sum":
        w = _cap(p["weights"], 40, "weights")
        return _clean(tool.analyze(w, p["target"]))
    if family == "sat":
        cnf = _cap([list(c) for c in p["cnf"]], 500, "clauses")
        model, route = tool.solve(cnf)
        return {"satisfiable": model is not None, "route": route,
                "model": _clean(model), "count": tool.count(cnf)}
    if family == "knapsack":
        items = [tuple(i) for i in _cap(p["items"], CAPS["list"], "items")]
        return _clean(tool.solve(items, p["capacity"]))
    if family == "shortest-path":
        edges = [tuple(e) for e in _cap(p["edges"], CAPS["edges"], "edges")]
        g = tool.Graph(p["n"], edges, directed=p.get("directed", True))
        r = g.single_source(p.get("source", 0))
        out = {"algorithm": r["algorithm"], "dist": _clean(r["dist"]),
               "settled": r["settled"], "relaxations": r["relaxations"]}
        if p.get("target") is not None:
            out["target_distance"] = _clean(r["dist"][p["target"]])
        return out
    if family == "flow":
        edges = [tuple(e) for e in _cap(p["edges"], CAPS["edges"], "edges")]
        return _clean(tool.max_flow(p["n"], edges, p["source"], p["sink"]))
    if family == "factorization":
        n = int(p["n"])
        if abs(n) > 10 ** 30:
            raise ValueError("n over browser cap 10^30; run locally")
        return _clean(tool.factor(n))
    if family == "matching":
        edges = [tuple(e) for e in _cap(p["edges"], CAPS["edges"], "edges")]
        return _clean(tool.bipartite_max(p["n_left"], p["n_right"], edges))
    if family == "tsp":
        dist = _cap(p["dist"], 24, "cities")
        return _clean(tool.solve(dist))
    if family == "set-cover":
        _cap(p["universe"], 64, "universe")
        _cap(p["sets"], 400, "sets")
        sc = tool.SetCover(p["universe"], p["sets"], p.get("costs"))
        return _clean(sc.min_cost())
    if family == "scheduling":
        _cap(p.get("jobs", []), CAPS["list"], "jobs")
        return _clean(tool.solve(p["cell"], p))
    if family == "network-cuts":
        edges = [tuple(e) for e in _cap(p["edges"], CAPS["edges"], "edges")]
        return _clean(tool.solve(p["n"], edges, p["question"],
                                 s=p.get("source", 0), t=p.get("target"),
                                 terminals=p.get("terminals")))
    if family == "graph-colouring":
        edges = [tuple(e) for e in _cap(p["edges"], CAPS["edges"], "edges")]
        return _clean(tool.solve_family(p["n"], edges))
    if family == "number-partitioning":
        numbers = _cap(p["numbers"], 80, "numbers")
        result = tool.solve(numbers)
        return {"result": _clean(result),
                "verify": bool(tool.verify(numbers, result))}
    raise ValueError(family)  # unreachable


def run_json(family, text):
    try:
        return json.dumps({"ok": True, "result": run(family, json.loads(text))})
    except Exception as e:  # surfaced to the page, never swallowed
        return json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"})

# --- Unified output -------------------------------------------------------
_raw_run = run

def _u(name, value, kind, guarantee, delta, censored, door, ops, coordinates, raw):
    if kind == "exact":
        delta = 0.0
    if kind == "none":
        guarantee, delta = None, None
    return {"answer": {"name": name, "value": value},
            "guarantee": {"kind": kind, "value": guarantee},
            "delta": delta, "censored": bool(censored), "door": str(door),
            "ops": ops, "coordinates": coordinates, "raw": raw}

def _rel(answer, guarantee):
    return abs(answer - guarantee) / max(1.0, abs(guarantee))

def run(family, payload):
    raw = _raw_run(family, payload); p = payload
    if family == "subset-sum":
        return _u("exact subset count", raw["exact"], "bound", raw["ceiling"],
                  _rel(raw["exact"], raw["ceiling"]), False, raw["door"],
                  raw["effort_exact"], {"n": raw["n"], "target": raw["target"],
                  "predicted": raw["predicted"], "existence_prob": raw["existence_prob"]}, raw)
    if family == "sat":
        return _u("satisfiable", raw["satisfiable"], "exact", raw["satisfiable"], 0,
                  False, raw["route"], None,
                  {"clauses": len(p["cnf"]), "model_count": raw["count"]}, raw)
    if family == "knapsack":
        kind = "exact" if raw["value"] == raw["upper_bound"] else "bound"
        return _u("maximum value", raw["value"], kind, raw["upper_bound"],
                  raw["delta_cert"], raw["censored"], raw["door"], raw["ops"],
                  raw["coordinates"], raw)
    if family == "shortest-path":
        value = raw.get("target_distance", raw["dist"])
        return _u("shortest distance", value, "exact", value, 0, False,
                  raw["algorithm"], raw["relaxations"],
                  {"n": p["n"], "edges": len(p["edges"]),
                   "source": p.get("source", 0), "target": p.get("target")}, raw)
    if family == "flow":
        return _u("max flow", raw["value"], "exact", raw["cut_capacity"], 0,
                  False, "max-flow min-cut", len(p["edges"]),
                  {"n": p["n"], "edges": len(p["edges"]), "source": p["source"],
                   "sink": p["sink"]}, raw)
    if family == "factorization":
        kind = "exact" if raw["complete"] else "bound"
        doors = ",".join(sorted({d["door"] for d in raw["doors"]})) or "primality"
        return _u("factorization", raw["factors"], kind, raw["remaining"],
                  raw["delta"], raw["censored"], doors, sum(raw["ops"].values()),
                  {"n": raw["n"], "status": raw["status"]}, raw)
    if family == "matching":
        cover = len(raw["cover_left"]) + len(raw["cover_right"])
        return _u("maximum matching size", raw["size"], "exact", cover, 0,
                  False, "Kőnig cover", len(p["edges"]),
                  {"n_left": p["n_left"], "n_right": p["n_right"],
                   "edges": len(p["edges"])}, raw)
    if family == "tsp":
        kind = "exact" if raw["length"] == raw["lower_bound"] else "bound"
        return _u("tour length", raw["length"], kind, raw["lower_bound"],
                  raw["delta_cert"], raw["censored"], raw["door"], raw["ops"],
                  raw["coordinates"], raw)
    if family == "set-cover":
        kind = "exact" if raw["cost"] == raw["lower_bound"] else "bound"
        return _u("minimum cover cost", raw["cost"], kind, raw["lower_bound"],
                  _rel(raw["cost"], raw["lower_bound"]), False, raw["route"],
                  raw["nodes"], {"universe": len(p["universe"]),
                  "sets": len(p["sets"])}, raw)
    if family == "scheduling":
        kind = "exact" if raw["objective"] == raw["lower_bound"] else "bound"
        return _u("objective", raw["objective"], kind, raw["lower_bound"],
                  raw["delta_cert"], raw["censored_exact"], raw["door"],
                  raw["operations"], {"cell": raw["cell"], "jobs": len(p["jobs"])}, raw)
    if family == "network-cuts":
        kind = "exact" if raw["value"] == raw["bound"] else "bound"
        return _u(CUT_QUESTIONS.get(raw["question"], raw["question"]),
                  raw["value"], kind, raw["bound"],
                  raw["delta_cert"], raw["censored"], raw["door"],
                  raw["operations"], raw["coordinates"], raw)
    if family == "graph-colouring":
        kind = "exact" if raw["chi"] == raw["lower"] else "bound"
        return _u("chromatic number", raw["chi"], kind, raw["lower"],
                  raw["delta_cert"], raw["censored"], raw["route"], None,
                  {"n": p["n"], "edges": len(p["edges"])}, raw)
    if family == "number-partitioning":
        r = raw["result"]
        kind = "exact" if r["difference"] == r["lower_bound"] else "bound"
        return _u("partition difference", r["difference"], kind, r["lower_bound"],
                  r["delta_cert"], r["censored"], r["door"], r["ops"],
                  r["coordinates"], raw)
    raise ValueError(family)
