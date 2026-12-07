# Sources and ownership

Stack owns the data joins, model inputs, experimental protocol, and verdicts in this directory. The starting [Stack revision](https://github.com/The-Interdependency/stack/tree/e4d952a7beacc2adf59d6a9fa9df6d7e1b2a0bab) contains the previous [physics consumer fixture](../scale-action-physics-fixture.md). The evaluated nuclide properties come from the AMDC data identified by the acquisition code.

| Source consulted | What carries into this experiment |
|---|---|
| [EPAC atomic representation](https://github.com/The-Interdependency/epac/blob/39a1014394e9e1c413d66abebdc785011f5e7f18/epac_atomic.py) | For a proton count from 1 through 118, the one-based prime ordinal gives the EPAC element identifier. The first, eighth and last such identifiers are 2, 19 and 647. |
| [EPAC nuclear harmonic candidates](https://github.com/The-Interdependency/epac/blob/39a1014394e9e1c413d66abebdc785011f5e7f18/subatomic/nuclear_harmonic_candidates.py) | Prior bounded research used nucleon counts, neutron/proton ratios and binding comparisons in named nuclei. The present holdout uses the evaluated tables independently. |
| [UCNS authority in Stack](https://github.com/The-Interdependency/stack/blob/e4d952a7beacc2adf59d6a9fa9df6d7e1b2a0bab/STACK_MANIFEST.md#participants) | UCNS owns its carrier geometry. Stack computes ordinary modular residues here. |
| [Current skill-lib](https://github.com/The-Interdependency/skill-lib/tree/a981848cd9545511ec91afe26d14a222341e62cd) | Evidence and statistical workflow. The experiment records local assumptions, external input identities and falsifiers. |

Stack defines the neutron and mass ordinal comparisons and the neutral-particle product for this experiment. EPAC's published package remains pinned separately by the [release lock](../../../integration/epac/release-lock.json).

## Check agreement with the EPAC source

In an EPAC checkout at the revision linked above, run the following to verify all 118 addresses and the identity of their source file. The table digest covers the decimal values joined with commas, encoded as ASCII without a newline.

```sh
python - <<'PY'
from hashlib import sha256
from pathlib import Path
from epac_atomic import atomic_number_ordinal_prime

assert sha256(Path("epac_atomic.py").read_bytes()).hexdigest() == "6503b752193aadc86815adace3212ca1ce55bca804827b62df52580e06bfcb51"
addresses = ",".join(str(atomic_number_ordinal_prime(z)) for z in range(1, 119))
assert sha256(addresses.encode("ascii")).hexdigest() == "4c88f6185fdf8e3dc68a7ac776c4892f5596ab33fb6fa78222fd8e47fe10a3f7"
PY
```
