# Flow family — closure map and one working tool

The whole flow family in one tool: every single-commodity cell has
a polynomial door and a certificate that proves the answer on the
spot (cut, cover, potentials, Gomory-Hu tree), and the hard-shore
cells are named with their theorems, never silently approximated.

- `CLOSURE-MAP-EN.md` — the closure map: every cell, status, door.
- `REPORT-AR.md` / `REPORT-EN.md` — report and numbers.
- `DECLARATION-EN.md` — declaration frozen
  before any run, and its lock.
- `flow_tool.py` — the tool. Run it directly for a small demo, or
  import: `max_flow`, `min_cost_flow`, `circulation`,
  `bipartite_matching`, `disjoint_paths`, `gomory_hu`,
  `max_flow_general`, `sensitivity`, `route`.
- `verify.py` — independent brute-force verification; writes
  `results.csv` and `results.json`.
- `TRY-AND-AVOID-AR.md` / `TRY-AND-AVOID-EN.md` — try these /
  we do not recommend these.
- `RESERVATIONS-AR.md` / `RESERVATIONS-EN.md` — reservations, last.
- `MANIFEST.txt` — SHA-256 hashes for every file.

Try it on your own networks and return with what you find.
