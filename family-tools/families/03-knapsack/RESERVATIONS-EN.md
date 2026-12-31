# Reservations — last, symmetric

The equation is neither 100% wrong nor claimed 100% right here. Try
first; if part of it is wrong, keep the partial error with the
researcher's comment naming the flawed line, and return it.

- The witness grid is generated instances from six declared families at
  n ≤ 80, W ≤ 100000, f ∈ {0.2, 0.5, 0.8}, 6 per cell. Real instances
  with structure outside these families (spanner, profit-ceiling,
  multiple constraints, bounded/multi-dimensional knapsack) are outside
  the declared scope; the tool still returns a certified δ_cert there,
  but the closure map does not claim their coordinates.
- δmax = 0.01 governs the headline. At tighter δmax the certificate
  door narrows (descriptively δ_cert ≤ 0.001 on 65.7% of rows, = 0 on
  52.6%); that boundary movement is measured, not declared as a
  prediction, and a tighter line needs its own declaration.
- Operation counts are declared per door (DP cell, MITM subset, B&B node,
  greedy step), not wall-clock. A B&B node and a DP cell are not equal
  seconds; the budget comparison is in operations, as declared.
- The B&B node prediction 2^(core/2) lost its declared line (P7,
  Spearman 0.410). The router's success rests partly on the certificate
  running first and on a generous budget; with a much smaller budget the
  miscalibration would bite, by an amount this grid does not measure.
- P4 and P6 lost as declared; their halves that held are named in the
  report and do not rescue the predictions.
- The exact reference is censored on 10/972 rows (strongly-correlated,
  n=80, W=100000): true δ there is unknown, only bounded by δ_cert.
  censored_fraction 0.0103 stands beside every δ claim.
- The greedy 1-swap improvement is skipped for n > 2000 in the tool
  (declared in code); the certificate remains valid, possibly wider.
- Nothing here is a claim about P versus NP. Knapsack exactness closing
  on one axis while a certified answer stays open at a declared δmax is
  a measurement inside this family, in this scope.

Try it on your instances, discuss it with scientists and trusted
sources, and return with what you find — especially the first line that
fails.
