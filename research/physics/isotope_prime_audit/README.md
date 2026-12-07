# Do prime features improve predictions of radioactivity?

None of the five arithmetic feature families, individually or together, achieved the prespecified improvement over the physical baseline on this held-out sample. All 18 tests met the protocol's falsification criterion for a material improvement.

The [protocol](protocol.md) was committed at `e69457feb19ad6800b841bf44c5b8ea007660043` before estimating the scores. It reserves one element from each block of four atomic numbers, so every isotope of a selected element stays out of training. Thirty elements were reserved and 27 had eligible cases for each endpoint. Each represented element has equal weight.

## Results

Held-out losses are lower when predictions improve. Stability uses binary Brier loss, decay mode uses multiclass Brier loss, and half-life uses mean absolute error in log10 seconds.

| Inputs | Stability (641 nuclei) | Decay mode (532) | Half-life (577) |
|---|---:|---:|---:|
| Training marginal or median | 0.07913 | 0.65109 | 2.99429 |
| Physical baseline | 0.02934 | 0.11777 | 1.47969 |
| + prime factors of Z, N and A | 0.03316 | 0.13191 | 1.62459 |
| + prime ordinals and differences | 0.02977 | 0.12047 | 1.47782 |
| + base-27 remainders and angles | 0.03588 | 0.13510 | 1.52032 |
| + base-360 remainders and angles | 0.03031 | 0.12445 | 1.50307 |
| + log particle prime-product | 0.02970 | 0.11887 | 1.46824 |
| + all five families | 0.03588 | 0.13816 | 1.58738 |

The product had the largest observed half-life improvement, 0.01145 log10 seconds. Its multiplicity-adjusted paired interval spans −0.04633 to +0.07290. The material-gain criterion was +0.10. The largest adjusted upper bounds among all six comparisons were 0.00242 for stability and 0.00654 for decay mode, below their respective 0.005 and 0.010 margins. The [complete results](results.json) include each matched control, shuffled-target losses, sample counts and all adjusted intervals.

## What the inputs represent

- The baseline uses Z, N, A, proton and neutron parity, a pairing term, distances to closed proton and neutron shells, N/Z, asymmetry, Coulomb and surface terms, and evaluated binding energy per nucleon. It is one specified regression/classification baseline.
- Factor features retain sorted prime factors with multiplicity, count primes and distinct factors, and distinguish 0 and 1. Ordinal features include the one-based element address p(Z), analogous addresses p(N) and p(A), and two differences. N=0 has a separate zero sentinel.
- The residue models use raw remainders plus sine and cosine of the residue angle. Every A in the source table is below 359. Neither the base-359 comparison nor base 360 wraps any count. Their raw remainders duplicate Z, N and A. The comparison measures their angular transformations and the effect of repeating predictors.
- For neutral atoms, the exact integer product is 2^Z × 3^Z × 5^N. Its log, used to fit the models, is Z ln(6) + N ln(5). Reassigning the electron and neutron primes changes that projection. The model tests the value of this particular numerical representation for prediction.

## Replay

From this directory with Python 3.12, install the pinned numerical dependencies and run:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python replay.py
```

The default replay uses the committed cohort offline after dependencies are installed. To reconstruct the same cohort from the two original evaluated tables and repeat all fits, supply a cache directory:

```sh
python replay.py --cache /tmp/ame2020-cache
```

The replay checks source and protocol identities, group membership, endpoint counts, losses, intervals and decisions. The reference runtime appears in the JSON receipt. A floating-point tolerance of 1e-10 covers small numerical differences. See [evaluated sources, exclusions and checksums](data_sources.md) and [Stack, EPAC and UCNS ownership](authority.md).

## hmmm

The experiment estimates interpolation among elements in the 2020 evaluation, conditional on available binding energies. Evaluated masses can incorporate information from decay measurements. Prospective prediction would require freezing all inputs at an earlier evaluation date and using subsequently established outcomes. Only one spontaneous-fission case and zero double-beta cases reached the mode holdout. Class-specific performance for these modes remains unresolved.
