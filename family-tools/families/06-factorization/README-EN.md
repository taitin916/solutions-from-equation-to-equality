# Integer factorization family — closure map and working solution

**Ali Sheikh — co-authored Humanity**

One tool for the whole family. `factor_tool.py` routes every integer
to the door its structure opens — primality, perfect power, trial
division, Fermat (close factors), Pollard p−1 (smooth p−1), Pollard
rho (general) — and certifies the answer by multiplication and
primality of every factor. Where a declared budget ends first, it
returns the factors found, the censored remainder, and
δ = log(remainder) / log(|n|), never a silent approximation.

Run it:

    python3 factor_tool.py 1000000016000000063
    python3 verify.py

`verify.py` is the witness: declared cells, frozen declaration
(`DECLARATION-EN.md` section 1), ground truth by
construction, sieve, or brute force. `CLOSURE-MAP-EN.md` is the map,
`REPORT-EN.md` / `REPORT-AR.md` the result, TRY-AND-AVOID the
methods to use and to avoid, RESERVATIONS last. No dependencies
beyond the Python standard library. Nothing here was published;
the package is local.

قصوري أنني لا أستطيع أن أجرب هذا عنك، فجرّبه بنفسك.
