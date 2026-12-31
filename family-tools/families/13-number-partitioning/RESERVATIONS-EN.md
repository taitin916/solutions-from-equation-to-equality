# Reservations, last

Kept after the result. The equation is
neither claimed wholly right nor read as wholly wrong here: try the
tool first, and where a line fails, keep the partial error with the
comment naming the flawed line.

- The lower bound is congruence plus dominance. It is exact as a
  bound and weak as a certificate where no element dominates and
  the optimal difference sits far above the congruence residue, even
  when that gap is tiny relative to the total. A stronger
  bound — modular reachable-residue bounds, or a complete
  differencing (CKK) proof — is the named next step, not a silent
  upgrade to this package.
- Exact proof at n = 64 on the uniform phase ridge is censored at the
  declared node cap. The certified answer there is closed at the
  declared delta_max; the exact difference is not claimed.
- Counting and enumeration are exact only inside the DP or
  meet-in-the-middle budget; outside it the tool returns a censored
  count (None / empty list) rather than an estimate.
- k-way exactness rests on the same node cap; large k-way instances
  return LPT plus local search with its certificate gap stated.
- The FPTAS guarantee is additive (eps · total), not multiplicative
  on the difference itself; when the optimal difference is near zero
  that distinction is the whole question, and the exact doors are the
  right tool there.
- Instances are generated, not collected from a workload. A family
  drawn from real scheduling or balancing data could move every
  closure line; the map is a map of the declared families.
- Floats are converted exactly as binary fractions; decimal data with
  many places should be scaled to integers by the caller, as the
  tool states when denominators explode.

My deficiency is that I cannot try this for you, so try it yourself.
