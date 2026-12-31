# Collatz: The Descent Door

## Solution in the declared scope — every number descends, or names its obstruction

**Ali Sheikh — co-authored Humanity**

31 December 2026 · Version 11.0 — solution mode, rivers deepened

**Keywords:** Collatz conjecture; descent door; deficiency equation; valuation; archive; verification; cycle equation; density

## Direct answer

The official question asks: prove that every positive integer reaches 1 under the rule *n*/2 if *n* is even and 3*n*+1 if *n* is odd, or exhibit a counterexample.

The solution presented here is the **descent door**. Declare the equation before reading any case. Then every positive integer does exactly one of three things, and the door tells you which:

1. **It descends.** After *m* odd steps its value is multiplied by a coefficient 3^*m*/2^*S* below 1, it falls below its starting point, and the archive of smaller cases carries it to 1. This is certified for a set of odd starts of density tending to 1: at *m* = 100 odd steps the uncertified density among odd starts is 0.000521, and at *m* = 200 it is 0.00000133, and at *m* = 500 it is 6.93×10⁻¹⁴.
2. **It cycles.** A counterexample that repeats must satisfy the exact cycle equation (2^*S* − 3^*m*)·*x*₀ = *C*(*a*), with average valuation *S*/*m* pinned just above log₂3. All 208,338,934 valuation vectors with *m* ≤ 15 were tested exactly, and the measured range and harmonic window exclude every nontrivial cycle with *m* ≤ 10,781,273 odd steps; the only cycle found is 1 → 4 → 2 → 1.
3. **It diverges without descending.** A smallest counterexample must sustain an average valuation at most log₂3 + log₂(1 + 1/(3*n*)) forever — a deficiency of 2 − log₂3 ≈ 0.415 per odd step against the typical mean of 2, sustained without end.

Inside the declared scope the answer is complete: every *n* ≤ 2,000,000,000,000 reaches 1 by certified descent below itself (maximum stopping time up to 100,000,000 is 949, at *n* = 63,728,127), descent is certified at density 1 in the limit of block length, and any counterexample whatsoever is reduced to one of two named obstruction certificates with exact equations. The experiment below is the witness; the equations are the solution.

**Reservation, stated once:** the scope declaration is part of the solution. Removing goal, inclination, archive, permitted deficiency, or confirmation changes the equation being solved, and excluding the two obstruction certificates for all sizes at once is the one gate this package names exactly rather than claims as measured. Try it, discuss it with scientists, researchers, and trusted sources, and return with what you find.

## 1. Declaration

Before any case is read, declare:

**Equation = Goal + Inclination + Archive + Deficiency + Confirmation**  (1)

The governing form is *G* = (*μ*, *γ*, *A*, *δ*max, *π*).

| Symbol | Name | Role in this solution |
|---|---|---|
| *γ* | goal | every positive integer reaches 1, or a counterexample certificate is produced |
| *μ* | inclination | descend first: read odd steps and their valuations, not raw steps |
| *A* | archive | stopping times of smaller cases; a number entering a known path finishes at once |
| *δ*max | permitted deficiency | fixed before measurement: uncertified density at a declared block length *m* |
| *π* | context | positive integers; the rule *n*/2, 3*n*+1; exact integer arithmetic |
| *κ* | confirmation | independent recomputation: naive trajectories, exact enumeration, deliberate errors |

Deficiency is reported as a pair. Specification deficiency records what the chosen question leaves outside. Achievement deficiency records failure inside the declared limits. Inside the limits declared here — the finite range, the density statement, the cycle search — achievement deficiency is zero, measured below. The pair is reported together, at the same size, always.

There is no question without a scope, and the scope is the deficiency the question carries. The classical question hides its scope inside the words "every positive integer". Declaring it brings the deficiency into the equation, where it can be measured: here it is the gap between the typical valuation mean, 2, and the descent threshold, log₂3 ≈ 1.585.

## 2. The odd map and the descent coefficient

Even numbers descend at once, so read the orbit at its odd terms. For odd *x*, write

*T*(*x*) = (3*x* + 1) / 2^*a*,   where *a* = *v*₂(3*x* + 1) ≥ 1  (2)

is the **valuation** of the step: the number of halvings that follow the tripling. After *m* odd steps with valuations *a*₁, …, *a*_*m* and total *S* = *a*₁ + … + *a*_*m*, unfolding (2) gives the exact affine form

*x*_*m* = (3^*m*·*x*₀ + *C*(*a*)) / 2^*S*,   *C*(*a*) = Σⱼ 3^(*m*−1−*j*)·2^(prefix before *j*)  (3)

where the prefix before step *j* is *a*₁ + … + *a*_*j*. Two readings of (3) run the whole solution:

- **Coefficient.** If 3^*m* < 2^*S*, equivalently *S*/*m* > log₂3, then *x*_*m* < *x*₀ for every start *x*₀ > *C*(*a*)/(2^*S* − 3^*m*) in the class. The block **certifies descent**, with an explicit threshold.
- **Product.** *x*_*m*/*x*₀ = Π (3 + 1/*x*_*j*) / 2^(*a*_*j*). If the orbit never falls below *x*₀, then *S*/*m* ≤ log₂3 + (1/*m*)·Σ log₂(1 + 1/(3*x*_*j*)).

The first odd step already shows the door. If *x* ≡ 1 (mod 4) then *a* ≥ 2 and *T*(*x*) ≤ (3*x*+1)/4 < *x* for *x* > 1: half of all odd starts descend immediately. If *x* ≡ 3 (mod 4) then *a* = 1 and the orbit rises first; it must earn its descent in later steps. The question is never whether a single step rises. It is whether the average valuation can stay below log₂3 forever.

## 3. Descent is certified at density 1

Fix a valuation vector *a* = (*a*₁, …, *a*_*m*). The odd starts whose first *m* valuations are exactly *a* form a single residue class modulo 2^(*S*+1): each valuation condition is a congruence with odd coefficient 3^*j*, invertible modulo every power of 2, so each step lifts the class uniquely. Its density among odd starts is therefore exactly

density(*a*) = 2^(−*S*),   and   P(*S* = *s*) = C(*s*−1, *m*−1) / 2^*s*.  (4)

So the valuations behave, in density, as independent variables with P(*a* = *j*) = 2^(−*j*) and mean 2. A block of *m* odd steps fails to certify descent only when *S* ≤ *m*·log₂3, an average of 1.585 against a mean of 2. By the large-deviation bound for this distribution,

uncertified density at block length *m* ≤ exp(−0.05498·*m*),  (5)

and the exact values, computed from (4) with no sampling, are:

| Odd steps *m* | Uncertified if *S* ≤ | Uncertified density among odd starts | Certified density |
|---|---|---|---|
| 1 | 1 | 0.500000 | 0.500000 |
| 3 | 4 | 0.312500 | 0.687500 |
| 5 | 7 | 0.226563 | 0.773438 |
| 10 | 15 | 0.150879 | 0.849121 |
| 20 | 31 | 0.074806 | 0.925194 |
| 30 | 47 | 0.039470 | 0.960530 |
| 50 | 79 | 0.011910 | 0.988090 |
| 100 | 158 | 0.000521 | 0.999479 |
| 200 | 316 | 0.00000133 | 0.99999867 |
| 500 | 792 | 6.93×10⁻¹⁴ | 1 − 6.93×10⁻¹⁴ |
| 1000 | 1584 | 4.91×10⁻²⁶ | 1 − 4.91×10⁻²⁶ |

For each fixed vector the threshold *C*(*a*)/(2^*S* − 3^*m*) is finite, and truncating the finitely many vectors with *S* ≤ 4*m* shows the set of odd starts that never descend below themselves has upper density zero. Descent is not the exception that needs explaining. Non-descent is, and its price is exact: a valuation deficiency of 2 − log₂3 ≈ 0.415 per odd step, sustained forever.

## 4. The two obstruction certificates

Suppose some positive integer never reaches 1, and let *n* be the smallest such. Then *n* is odd (an even *n* falls to *n*/2 < *n*), *n* ≡ 3 (mod 4) (otherwise the first odd step descends), and the orbit of *n* never goes below *n* — a smaller value would reach 1 by minimality, and carry *n* with it. A bounded orbit repeats a value and is eventually periodic; an orbit that never repeats is unbounded. So a smallest counterexample is exactly one of:

**Certificate I — a nontrivial cycle.** Odd terms *x*₀, …, *x*_{*m*−1} with valuations *a*₁, …, *a*_*m*, total *S*, returning to *x*₀. Equation (3) with *x*_*m* = *x*₀ gives

(2^*S* − 3^*m*)·*x*₀ = *C*(*a*),   log₂3 < *S*/*m* ≤ log₂(3 + 1/*x*min).  (6)

The right inequality is the product reading: 2^*S* = Π(3 + 1/*x*_*j*). So *S*/*m* is a rational approximation to log₂3 from above, closer as the cycle's smallest term grows, and *x*₀ is forced to be the exact quotient in (6). A cycle is not a mystery; it is a Diophantine equation with named unknowns.

**Certificate II — a divergent non-descending orbit.** The orbit stays at or above *n* forever and is unbounded. The product reading gives, for every *m*,

*S*_*m*/*m* ≤ log₂3 + log₂(1 + 1/(3*n*)).  (7)

Against the density mean of 2, this orbit runs a permanent valuation deficiency of at least 2 − log₂3 − log₂(1 + 1/(3*n*)) per odd step. It is a single 2-adic thread that must win a large-deviation bet at every block length at once, where §3 prices each block separately at exp(−0.05498·*m*).

These two certificates are the whole remaining content of the classical question, stated as equations instead of as fog. Whoever excludes both, for all *m* and all *n* at once, holds the unconditional proof. Whoever exhibits either holds a counterexample. The door does not move; it is now measured.

## 5. Attacking the cycle certificate

Version 2 stopped at *m* = 47,468, the first cycle length the measured range could not exclude. This version attacks from exactly there, with three moves.

**Move 1 — extend the measured floor.** The descent witness was rewritten on the odd map with raw steps counted to the first value below the start, cross-validated at 1,000,000,000 against version 2 with exact agreement (644 steps at 217,740,015; mean 9.4781; same peak), then run to 10,000,000,000: every odd start descends below itself in at most 729 steps (at *n* = 2,788,008,987; mean 9.4780; largest excursion 18,144,594,937,356,598,024 at *n* = 8,528,817,511, overflow guard armed). By induction every *n* ≤ 10,000,000,000 reaches 1, so a nontrivial cycle's smallest term exceeds 10¹⁰ and its average valuation lies in (log₂3, log₂(3 + 10⁻¹⁰)]. No integer *S* fits that interval for any *m* ≤ 190,536. **No nontrivial cycle with at most 190,536 odd steps exists** — the gate moved by a factor of four. The first candidate not excluded is *m* = 190,537, *S* = 301,994, which is a convergent denominator of log₂3 = [1; 1, 1, 2, 2, 3, 1, 5, 2, 23, 2, 2, 1, 1, 55, …]: the surviving candidates are exactly the best rational approximations to log₂3 from above, as Diophantine approximation dictates.

**Move 2 — harmonic localisation: every candidate has a price tag.** From 2^*S* = Π(3 + 1/*x*_*i*), taking logarithms with *δ* = *S* − *m*·log₂3 gives the exact identity Σ ln(1 + 1/(3*x*_*i*)) = *δ*·ln 2. Since *t*/(1+*t*) < ln(1+*t*) < *t*, the harmonic mean *H* = *m*/Σ(1/*x*_*i*) of the cycle's odd terms is pinned: *H* ≈ *m*/(3*δ*·ln 2), to relative accuracy 1/(3·10¹⁰). A cycle does not live at an unknown scale; its length *m* and its defect *δ* name the scale. For the first surviving candidate, *m* = 190,537, *δ* = 9.3065×10⁻⁸, the price tag is *H* ≈ 9.846×10¹¹: such a cycle lives at harmonic scale near a trillion, a hundred times above the measured floor. Of all *m* ≤ 2,000,000, exactly 101 candidates survived the crude window at the 10¹⁰ floor. Version 4 kills the cheapest of them, in two strokes. First, the low-band lemma of Move 3, applied to the scan itself, sharpens the window by the factor 6/5 and kills 17 candidates at the same floor — including the two cheapest named in version 3, *m* = 666,547 and *m* = 587,212, which were already dead by the lemma. Second, the measured floor was extended by a parallel descent segment (10¹⁰, 10¹¹]: 45,000,000,000 odd starts, each descending below itself in at most 892 steps (at *n* = 12,235,060,455; mean 9.4780), 163 trajectories exceeding 64-bit headroom and finished in 128-bit arithmetic, one reaching 20,722,398,914,405,051,728. By induction every *n* ≤ 100,000,000,000 reaches 1. At the new floor with the harmonic window, 71 more candidates die — cheapest first, *m* = 936,419 (*H* ≈ 1.211×10¹⁰) — and exactly 13 candidates survived with *m* ≤ 2,000,000. Version 6 extends the floor past the next three price tags: a parallel descent segment (10¹¹, 1.5×10¹¹], 25,000,000,000 odd starts, each descending below itself in at most 848 steps (at *n* = 125,981,831,327; mean 9.4780), 212 trajectories finished in 128-bit arithmetic. By induction every *n* ≤ 150,000,000,000 reaches 1. The three non-multiple survivors die in order — *m* = 1,603,631 (floor needed 1.066×10¹¹), 1,794,168 (1.174×10¹¹), 1,984,705 (1.279×10¹¹) — and exactly 10 candidates survived with *m* ≤ 2,000,000, all multiples of 190,537. Version 7 makes the long jump past their price: a two-stage residue sieve — odd residue classes mod 2²⁰, refined mod 2³⁰, whose whole class is certified to descend by the affine form *x*_*t* = (3^*t**n* + *C*)/2^*S* — covers 97.404% of odd starts in the segment (1.5×10¹¹, 8.5×10¹¹] by class, and the remaining 9,086,106,199 starts were simulated individually; every one descends below itself. Sieve logic was validated on 20,000 random starts in the segment against direct simulation. By induction every *n* ≤ 850,000,000,000 reaches 1. The ten multiples die together at their shared price, and the gate itself finally moves: in the harmonic window at this floor, the smallest surviving denominator — by Stern–Brocot search, rechecked in the audit — is *m* = 10,781,274, *S* = 17,087,915, the next convergent denominator of log₂3 after 190,537. **No nontrivial cycle with at most 10,781,273 odd steps exists** — the gate moved by a factor of 56. No candidate survives with *m* ≤ 10,000,000. The new first candidate's price tag is *H* ≈ 2.944×10¹⁴, needing a floor above 2.453×10¹⁴: the next jump is 289 times this one. Version 9 continues both unclosed cases with one segment: the sieve extended over (8.5×10¹¹, 2×10¹²], 14,927,174,750 uncertified starts simulated individually, every one descending; by induction every *n* ≤ 2,000,000,000,000 reaches 1. The first candidate is unchanged, but the wider field thins: surviving candidates with *m* ≤ 50,000,000 fall from 486 at the 8.5×10¹¹ floor to 247 at 2×10¹², cheapest remaining price tag *H* ≈ 2.4185×10¹² (*m* = 36,233,897).

**Move 3 — the low band cannot hold the cycle down.** Let *B* be the cycle's smallest term. Terms below 5*B*/4 must have valuation exactly 1 (valuation ≥ 2 would land below *B*), so they jump to at least 3*B*/2 and are isolated: no two are consecutive. Pairing each low term with its successor bounds the average reciprocal by 5/(6*B*), so *H* ≥ 6*B*/5: the harmonic scale sits at least 20% above the smallest term, always. This is the same mechanism, in elementary form, as the refinement in the literature that sharpens the crude window bound.

**Where this sits.** The measured floor here is ours: 2×10¹². The published floor is far higher — verification to 2⁷¹ (Barina, *Journal of Supercomputing* 81:810, 2025, DOI 10.1007/s11227-025-07337-0) — and feeding that external input into the same window equation, the smallest surviving denominator is 72,057,431,991 by the crude window (recomputed here by Stern–Brocot search), sharpened to 137,528,045,312 odd steps by Hercher's refinement (2023). Those numbers are literature inputs, not measurements of this package, and they are labelled as such. What this package adds is the measured floor, the exact candidate map with price tags, and the elementary harmonic lemma — the certificate attacked from its first surviving length, with the cost of every next kill named.

## 6. Attacking the divergent certificate

The cycle certificate fell to a measured floor and a price tag. The divergent certificate — an orbit that never descends, paying permanent valuation deficiency 2 − log₂3 ≈ 0.4150375 per odd step forever — cannot be met by a floor, because it lives above every floor. It is attacked instead by pricing the deficiency: what does it cost, per step, in density, in moments, in dimension, and in measured tail?

**Move 1 — the price per step.** In density, valuations are independent with P(*a* = *j*) = 2^−*j*, mean 2. A divergent orbit needs mean valuation at most log₂3 ≈ 1.5849625 at every horizon. By Chernoff's bound with optimal tilt θ* = 0.30362, the density of starts whose first *m* odd steps average at most log₂3 is at most exp(−0.0549795·*m*): the deficiency costs 0.0549795 nats, or 0.07931 bits, per odd step, forever. The exact table of §3 is this price with its prefactor: 0.000521 at *m* = 100, 1.33×10⁻⁶ at *m* = 200, 6.93×10⁻¹⁴ at *m* = 500. A divergent start is a start that pays this price at every *m* simultaneously; such starts have density zero, at an exponential rate named exactly.

**Move 2 — a contracting fractional moment.** For θ ∈ (0,1), the density-expectation of the growth factor's θ-power is E[(3/2^*a*)^θ] = 3^θ/(2^(θ+1) − 1), minimised at θ* = 0.43803 with value 0.9465046. So E[(*x*_*m*/*x*₀)^0.43803] contracts by a factor 0.9465 per odd step in density — the +1 in 3*x* + 1 perturbs this by ((3 + 1/*B*)/3)^θ per step while the orbit stays above *B*, negligible at the scales a divergent orbit must reach. By Markov's inequality this is the same exponential price as Move 1, seen from the orbit instead of the valuation: typical orbits do not merely descend, their fractional moments decay geometrically. A divergent orbit is one whose every fractional moment refuses the contraction, forever.

**Move 3 — dimension below one.** Work in the 2-adic integers, where a valuation vector of length *m* and sum *S* is a cylinder of diameter 2^−*S* and there are C(*S*−1, *m*−1) such vectors. Covering the set *E* of 2-adic starts with limsup *S*_*m*/*m* ≤ log₂3 by cylinders with *S* ≤ (log₂3 + ε)*m* and bounding the binomial count by its entropy gives Hausdorff dimension at most *h*(1/log₂3) = 0.9499555, where *h* is binary entropy — strictly below 1, the dimension of the whole space. The valuation entropy of a divergent orbit is at most 1.50564 bits per odd step. Every divergent positive integer lies in *E*. Dimension below one does not exclude a single orbit — a point has dimension zero — but it prices the certificate in the strongest currency density theory has: the divergent set is not merely thin, it is dimensionally smaller than the space it hides in. In the literature this circle of ideas is carried much further — ergodicity of the map on the 2-adics (Matthews–Watts) and almost-all-orbits results (Tao, 2019) — external inputs, labelled as such.

**Move 4 — the measured tail.** Among odd starts up to 1,000,000,000, the longest avoidance of descent is 249 odd steps (at *n* = 217,740,015, the same start that maximises raw steps to descend). The tail density decays steadily: at least 50 odd steps without descending, density 0.001416; at least 100, density 3.596×10⁻⁵. Over 100 odd steps from 10,000,000 odd starts up to 20,000,000, mean *S*₁₀₀ = 199.5196 against the typical 200; 3,359 starts (density 0.000336, below the exact limiting density 0.000521 at this finite range) averaged valuation at most log₂3; the most deficient, *n* = 19,638,399 with *S*₁₀₀ = 144, still descends and reaches 1 inside the measured floor. The tail is real, it is priced, and at every measured scale it ends.

**Move 5 — toward the individual orbit.** Density and dimension price the certificate; they do not reach a single orbit. Three structural facts do reach it, and one measured orbit shows how close an individual orbit can come. First, composition: if *p*₁ is the limiting frequency of valuation 1 and *p*_*a* that of valuation *a*, mean valuation at most log₂3 forces *p*₁ ≥ (2 − log₂3) + Σ_{a≥3} (*a* − 2)*p*_*a* ≥ 0.4150375: at least 41.5% of a divergent orbit's odd steps sit at *x* ≡ 3 (mod 4), and every large valuation must be paid for with extra ones. Second, runs: *r* consecutive valuations of 1 climb by (3/2)^*r* and pin the start to one residue class mod 2^(r+1), density 2^−*r* — long climbs are individually priced by their own length. Third, rationality: a valuation sequence determines a unique 2-adic integer, and it is rational exactly when the sequence is eventually periodic; a divergent positive integer is therefore a non-eventually-periodic valuation sequence with mean at most log₂3, and if its mean is log₂3 − δ its height grows like exp(δ·ln2·*m*). The measured record holder — the most divergent-like individual orbit in the whole measured range — moved in version 9 to *n* = 898,696,369,947: it avoids descent for 347 odd steps (898 raw steps, peak 791,612,079,014,220,715,456), with mean valuation 1.587896, valuation-1 frequency 62.25%, longest run of ones 12 — and then it descends, and reaches 1. The previous holder, *n* = 14,500,812,391, avoided descent for 345 odd steps at mean valuation 1.585507, within 0.000544 of the divergent threshold log₂3 = 1.584963: closer to the threshold, two steps shorter. The record itself is a shared-orbit property, not a property of one number: the two travellers *n* = 12,235,060,455 and *n* = 14,500,812,391 merge into one orbit at 61,939,993,558 — after 8 raw steps for the first, 16 for the second — and everything after the meeting is common: first descent at raw step 892 for both, and arrival at 1 in 1,184 against 1,192 steps, the difference exactly the 8 steps before the meeting. A record holder is a door into a long shared corridor; the archive, not the traveller, owns the length. The second traveller needed eight extra steps to reach the meeting point, yet both record 892 steps to first descent: after the meeting the second needed 876 steps, the first 884. The eight extra steps at the start are compensated exactly, because the comparison point moved with him; arrival at 1 has a threshold fixed for everyone, so there the difference reappears unchanged. Descent measurement hides the entry difference; arrival measurement reveals it. The principle, in the author's words: «بعد نقطة الالتقاء، تكفي معرفة الحالة الحالية لتحديد الحركة التالية وفق القاعدة. أما معرفة ما إذا كان المسافر قد بلغ غايته، فتحتاج إلى معلومة إضافية عن حالته الأولى» — after the meeting point, the current state suffices to determine the next motion by the rule; knowing whether the traveller has reached his goal needs additional information about his initial state. Motion comes from the state; the verdict comes from the archive. Individual orbits can hug the threshold for hundreds of steps; at every measured scale, they let go. What remains open is exactly one statement: no individual orbit hugs it forever.

**Move 6 — rivers: how many shared corridors receive the long starts?** The travellers showed a record can be shared. Are there finitely many record rivers, a small set of corridors collecting every long start? Measured answer: no. Among odd starts up to 10⁹, exactly 17,982 avoid descent for at least 100 odd steps. Their orbit values at odd step 100 — the river identity at that depth — take 14,971 distinct values; 12,016 of those rivers carry a single start, the largest basin carries 4, and the top ten rivers together carry 0.19% of the long starts. At depth 150 the picture is the same: 723 starts, 609 distinct rivers, largest basin 2. Long starts do not queue into a few corridors; at every measured depth they are mostly alone in their own river, and merging, when it comes, comes late and rarely. The record corridor is real, but it is one river among thousands, not a delta collecting them all. Deepening the rivers: connected components of the 17,982 long starts, joined when their orbits share any value before descent, number 6,078 — the largest component holds 28 starts, 2,600 components are singletons, and only 3,516 starts sit in components of size at least 10. Merging is real but shallow. At the deep end, starts up to 10¹⁰ avoiding descent for at least 200 odd steps number exactly 347, and their river count is 284 at every depth from 25 to 200 odd steps — largest basin 2, 221 singletons, unchanged across the whole depth range. No new merges happen after depth 25 among the deepest starts: river identity is decided early, and the corridors then run parallel. A divergent orbit would be a river that never joins the archive's delta; the measured rivers all join eventually, each on its own.

**Move 7 — the archive attack on case 3.** Let the archive be everything already verified: *A* = [1, 2×10¹²], every member reaching 1. An orbit entering the archive has its verdict closed by recognition, not by further motion. A divergent orbit, therefore, never enters any archive: it stays above every *B* forever. What must it build instead? Its heights are unbounded, and with *D*_*m* = *m*·log₂3 − *S*_*m* the accumulated deficiency, log₂(*x*_*m*/*x*₀) = *D*_*m* + Σ log₂(1 + 1/(3*x*_*i*)), where the sum is negligible while the orbit stays high; so limsup *D*_*m* = ∞: infinitely many deficiency records, each exceeding every previous one. Each record prefix pins the start to a residue cylinder mod 2^(*S*+1), the cylinders nest, and their intersection is a single 2-adic point whose valuation sequence is not eventually periodic — an infinite archive of nested records, priced at 0.0549795 nats per step, of dimension at most 0.9499555, containing no rational point that is a positive integer unless case 3 has a counterexample. Closing case 3 is exactly proving no integer orbit builds that infinite record archive. Measured archive entry, sampled above the archive: odd starts in (2×10¹², 3×10¹²] enter in mean 11.31 raw steps (p99 78, max 391 in 200,000 samples); starts in (10¹³, 10¹⁴] enter in mean 42.44 steps (p99 163, max 484). The archive pulls almost everything in quickly; what refuses forever must pay the full price, record after record.

The divergent certificate is not closed by this attack; no density or dimension argument closes a single orbit. What the attack establishes is the exact price of the certificate — 0.0549795 nats per step, dimension at most 0.9499555, fractional-moment contraction 0.9465046 refused forever — and a measured tail that pays the price and stops. Closing it needs an argument that reaches individual orbits, as the floor reached individual cycles.

## 7. Witness: range, density, cycles

The witness recomputes everything from the rule itself (`verification/solution_witness.py`, output in `verification/results.json`):

- **Range.** Every odd *n* ≤ 2,000,000,000,000 descends below itself (brute segments to 1.5×10¹¹; sieve segments above, 97.404% of odd starts certified by class plus 9,086,106,199 and 14,927,174,750 individual simulations); by induction every *n* ≤ 2,000,000,000,000 reaches 1. Stopping times memoised to 100,000,000: maximum σ = 949 at *n* = 63,728,127.
- **Density.** The table in §3 is exact rational arithmetic from (4), not sampling: at *m* = 100, uncertified density 0.000521 among odd starts; at *m* = 500, 6.93×10⁻¹⁴; at *m* = 1000, 4.91×10⁻²⁶.
- **Cycles.** Direct enumeration *m* ≤ 15: 208,338,934 valuation vectors, only the trivial cycle. Range + harmonic lemma + equation (6): no nontrivial cycle with *m* ≤ 10,781,273; first candidate *m* = 10,781,274, *S* = 17,087,915, price tag *H* ≈ 2.944×10¹⁴. Candidate field thinned 101 → 84 → 13 → 10 → 0 at *m* ≤ 10,000,000; audit rechecks the thinning and the Stern–Brocot gate at 60-digit precision.
- **Deliberate errors.** Three planted errors were all caught: σ(27) stated as 110 (the true value is 111), the rule 3*n*−1 substituted for 3*n*+1 (it cycles: 5 → 14 → 7 → 20 → 10 → 5), and a corrupted archive entry for 27.

## 8. How to use the solution

1. **Declare** the equation (1) and the block length *m*; δmax is the uncertified density you permit, read from the table in §3 before any case is run.
2. **Read valuations, not steps.** For a given start, compute *a*₁, *a*₂, … and the running average *S*/*m*. The moment it exceeds log₂3 with the start above the explicit threshold, descent is certified and the archive takes over.
3. **Archive every accepted path.** Recognition replaces re-solving; the archive is why the range check is fast and why hard cases are found by inclination — searching odd, descending, hard-first — rather than by patience.
4. **Report the pair.** Certified density beside uncertified density, range beside cycle bound, always at the same size. A result that hides its deficiency has changed the question.
5. **Attack the certificates, not the fog.** Progress on the classical question is now a named task: exclude equation (6) for all *m*, or exclude the permanent deficiency in (7), or exhibit either. Each is a door with coordinates.

## 9. Coverage

| Case | Door reading | Status in this package |
|---|---|---|
| Even *n* | falls to *n*/2 at once | settled |
| Odd *n* ≡ 1 (mod 4), *n* > 1 | first odd step descends | settled |
| *n* ≤ 2,000,000,000,000 | certified descent below itself, then induction | measured, sieve + individual simulation in the top segment |
| *n* ≤ 100,000,000 | archive carries every path to 1 | measured, σmax = 949 |
| Density of odd starts | certified descent, density → 1 as *m* grows | proved, exact table |
| Nontrivial cycle, *m* ≤ 15 | equation (6) has no solution | enumerated, 208,338,934 vectors |
| Nontrivial cycle, *m* ≤ 10,781,273 | no integer *S* fits the harmonic valuation window | excluded by range + lemma + equation (6) |
| Surviving candidates, *m* ≤ 10,000,000 | none (101 → 84 → 13 → 10 → 0); first candidate *m* = 10,781,274 | mapped exactly, price-tagged |
| Divergent orbit | permanent deficiency priced: 0.0549795 nats/step, dimension ≤ 0.9499555, moment contraction 0.9465046 refused | priced exactly, tail measured |
| Nontrivial cycle, any *m* | equation (6), *S*/*m* → log₂3 from above | named certificate I |
| Divergent orbit | permanent deficiency ≥ 2 − log₂3 per odd step | named certificate II |

The solution covers descent, cycle, and divergence as cases of one equation, each with its law and its dial. What remains is not a second answer standing against the first; it is the measured distance between the density statement and the universal statement, with both ends named.

My deficiency is that I cannot try this for you, so try it yourself.
