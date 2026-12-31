# Try these ways / We do not recommend these ways

## Try these ways

- **Classify before you solve.** Interval sets and laminar families
  are polynomial by DP; a small universe is subset DP; small k is
  branching on an element. Structure first, search only where the
  map says search is the price.
- **Branch on an uncovered element**, not on a set: every cover must
  take one of the sets containing it, so the branching factor is its
  frequency and essential elements are forced moves.
- **Carry a certificate.** Packing and dual lower bounds turn a
  greedy cover into a measured answer: cover cost beside a bound no
  cover can beat. When they meet, optimality is proven.
- **Reduce first**: essential elements, dominated and duplicate
  sets, empty and zero-cost sets, infeasibility named per element.
- **Transpose for hitting set** instead of writing a second solver;
  the dual is the same family.
- **Count by inclusion–exclusion** over the universe when n is
  small; count minimum covers by subset DP that tracks ways.

## We do not recommend these ways

- **Greedy alone, reported as the answer.** Without the certificate
  you do not know if you are 1% or H_n away from optimal.
- **Branching include/exclude on sets** for minimum cover: 2^m with
  no forced moves, where element-branching prunes by structure.
- **Treating frequency 2 as easy.** It is vertex cover — NP-hard
  exactly, 2-approximable; only frequency 1 is forced.
- **Promising approximation below ln n.** (1−o(1))·ln n is the
  threshold; a tool claiming better in general is claiming P = NP.
- **Dropping uncoverable elements silently** to make an instance
  "feasible": name them, or the cover you return covers a different
  universe than the one asked about.
- **Counting covers by sampling and calling it exact**; exact
  counting is #P-hard in general — say which regime you are in.
