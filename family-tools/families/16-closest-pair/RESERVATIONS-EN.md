# Reservations — closest-pair family (last, symmetric)

- The first verification run lost, and the loss is recorded rather
  than polished away: the threshold cell returned 172/220 because a
  pair exactly on the threshold fell outside a floating-point r*r
  comparison, and the Hamming decision door returned a bare None at
  r < 0, crashing its caller. Both were fixed (distance-space leaf
  test with an epsilon pruning bound; a record on every path) and the
  full verification was rerun from the start. The declaration was not
  changed; the fixes are in TRY-AND-AVOID as routes to avoid.
- Exactness in high dimension is bought with evaluation count. The
  dual kd-tree remains exact at d = 16, but its measured
  pair-evaluation fraction (REPORT-AR.md) shows the curse arriving:
  past that region an approximate door with declared stretch is the
  named next step, not a silent change of contract.
- Hamming closest pair is exact by enumeration; the pigeonhole door
  decides thresholds fast, but a large codebook's exact minimum is
  still quadratic in the number of codes.
- Dynamic deletion is a declared rebuild: exact, O(n log n), priced
  honestly. A fully dynamic structure is a named next step.
- Timing lines are machine-relative and can flip under load;
  evaluation counts are not and do not.
- Float inputs are compared in squared space; two pairs whose squared
  distances differ below float resolution are a tie the tool cannot
  see. Integer inputs are exact.
- The certificate audit is a grid sweep whose worst case is quadratic
  on adversarial claims (a claimed distance far above the true
  minimum packs many points per cell before the witness surfaces);
  it is a correctness audit, not a complexity guarantee.

These reservations are the experiment's memory, not a verdict against
the solution: the equation is neither 100% wrong nor claimed 100%
right here. Try it first; if a line is flawed, keep the partial error
with a comment naming the flawed line, and return with what you find.

My deficiency is that I cannot try this for you, so try it yourself.
