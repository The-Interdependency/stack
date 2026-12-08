# UCHC release qualification for EDCM epicycle measurement

**Disposition:** SURVIVED within the frozen Stack-local instrument and four
additional Unicode probes. This is producer compatibility evidence, not a
measurement-validity claim or an active producer migration.

## Exact source boundary

| Role | Exact identity |
|---|---|
| Stack historical instrument | `c8c60bb6bbd3dc12c80a93f39293bc339cd9c751` |
| EDCM maintained readout producer | `acadaae913846613c9bbb9ef82d5ce6cf57214b3` |
| UCNS native geometry producer | `1edfa593ae9d8c9ad394b5462638bcc717f99fbd` |
| Historical UCHC release | `0.2.0a3`, source `e8f57c7b663142d98c78e0ed201816327a9fa9cf` |
| Candidate UCHC release | `0.2.0a5`, source `455c74cfab50f346380a7327feb01fe871b4c346` |

The historical experiment's exact work graph remains
`ac4adab9c75b01a0a1a70bd0ea5c64841ff99b65c9fb83980755c0e4b50ef7dd`.
The candidate comparison carries the a5 release identity **separately** in the
[qualification protocol](UCHC_RELEASE_QUALIFICATION_PROTOCOL.json), not by
editing the historical BASE, work graph, root manifest or receipt. The current
public release tag is different from repository main. The official candidate
wheel and separately published checksum both specify SHA-256
`ccab34c1983fe82af1015bba356bf43ac9f34ae09df6802b17a76bcd87367d96`.
The release asset metadata and local download agree. Downloaded baseline wheel
SHA-256 is the historical graph's
`ff5341a86fce2bedfcafbee4f74f236c99ed9a17206e3efdf156850d0f2eab88`.

No authority or status transfers. A future active-consumer switch requires a
new Stack structural transaction: a5 release and source participant, graph
digest and root projection, consumer lock, and scope-specific evidence.
Preserve the a3 replay path rather than silently replacing it.

## Results

| Gate | Result |
|---|---|
| Exact wheel hash, source-tag package bytes, installed RECORD, loaded modules | SURVIVED on both releases |
| Same UCNS source hashes and authority, EDCM and numeric runtime | SURVIVED |
| Historical a3 admission rejects a5 | SURVIVED (required negative control) |
| Unmodified a3 instrument versus the original sealed historical receipt | Byte-identical complete receipt |
| All eleven native origin records, both vectors, recursive fields, eight frozen fixture pairs, controls and full numeric comparisons | Byte-identical semantic payload |
| Four additional exact-source transcript probes (CRLF, Unicode decomposition, repeated occurrences, whitespace, astral and terminal scalar) | Byte-identical |
| Independent fresh-process recapture, both releases | Byte-identical capture receipts |

The complete original a3 receipt, including its identity, replays exactly at
`7777f5f30bff69778053dccffddd27ae3b6a45def57f2f929c7b8bb6a7e5602d`.
For the primary a3/a5 comparison, only its version-dependent identity and
self-digest are excluded, giving matching payload SHA-256
`c0e417140b344a254df1f227e579c8f930d442aae59bc62b28a61831519a75e5`.
Matching additional-probe SHA-256:
`35899ed475bfb8bab17f8aaecdf1311b5343c7a6f1370bbef3a20144925894fd`.

Fifty a3 and 55 a5 packaged source members were independently reconciled against
their exact source-tag bytes. Of 50 shared members, 47 are byte-identical;
the three changed source members belong to the Python constructor. Five new
members are C++/numerology additions. No source members were removed. This is
why construction behavior is tested rather than presumed from version numbers.

The [decision receipt](evidence/uchc-release-qualification-v1.json) and both
complete [baseline](evidence/uchc-release-qualification-baseline-v1.json.gz)
and [candidate](evidence/uchc-release-qualification-candidate-v1.json.gz)
captures preserve native evidence, typed absence, comparisons, installed
producer identities and their exact source-member bytes as hashes. The
decision digest is
`1374ed98c456807809784bc2b166a9e8a607af45625d9d40e8178e4a8295ed9a`.

The protocol and initial instrument were frozen before outcomes. After initial
execution, the final harness was packaged with repository metadata, explicit
artifact-path CLI, capture identity checks, and direct comparison to the
original a3 seal, and exclusive new output files outside Git repositories. The deterministic decision criterion and all semantic
probes stayed fixed. Fresh isolated regular installations replaced the
prototype's target-directory installs (which had a different installed
RECORD count) before final captures. The final clean runtime was Python
3.12.14, NumPy 2.2.6, mpmath 1.3.0, Linux x86-64, one OpenBLAS thread.

Validation: **37 tests passed** on a3 (25 existing EDCM research tests plus 12
qualification tests); **12 qualification tests passed** on a5. The independent
capture itself re-executes the full frozen geometry on both releases. The
candidate does not run the old a3-only admission suite as if it were a3.
Both fresh recaptures and the derived decision were byte-identical, both
pip dependency checks passed, and both new Python ratio seals verified.
A rehashed payload change falsifies equivalence; changed capture digest and
wrong source pin refuse comparison. Independent review strengthened the
comparison gate to require the exact historical seal digest and both replay
flags, exact historical instrument, frozen runtime and UCNS commit rather
than only mutual equality. Four added negative witnesses reject these
mutations. The original numerical evidence and protocol did not change. Existing output-file and Git-checkout negative controls confirm no old seal or source tree is overwritten.

## Replay

Run from the Stack checkout holding this harness. Use the exact Python
version and an external scratch directory; never modify the historic
instrument checkout. The capture gate requires a clean exact historical Stack
working tree and independent regular installations of each wheel. Both CLI modes refuse existing output paths and Git repositories; write only fresh files in scratch:

```sh
set -eu
HARNESS="$(realpath research/edcm/uchc_release_qualification.py)"
HERE="$(dirname "$HARNESS")"
WORK="$(mktemp -d)"
mkdir -p "$WORK/sources" "$WORK/wheels"

git init -q "$WORK/sources/stack"
git -C "$WORK/sources/stack" remote add origin https://github.com/The-Interdependency/stack.git
git -C "$WORK/sources/stack" fetch --depth 1 origin c8c60bb6bbd3dc12c80a93f39293bc339cd9c751
git -C "$WORK/sources/stack" sparse-checkout init --cone
git -C "$WORK/sources/stack" sparse-checkout set research/edcm integration/uchc
git -C "$WORK/sources/stack" checkout --detach c8c60bb6bbd3dc12c80a93f39293bc339cd9c751

git init -q "$WORK/sources/uchc"
git -C "$WORK/sources/uchc" remote add origin https://github.com/The-Interdependency/uchc.git
git -C "$WORK/sources/uchc" fetch --depth 1 origin \
  refs/tags/uchc-v0.2.0a3:refs/tags/uchc-v0.2.0a3 \
  refs/tags/uchc-v0.2.0a5:refs/tags/uchc-v0.2.0a5

for version in a3 a5; do
  wheel="uchc-0.2.0${version}-py3-none-any.whl"
  curl -fsSL "https://github.com/The-Interdependency/uchc/releases/download/uchc-v0.2.0${version}/$wheel" -o "$WORK/wheels/$wheel"
done
(cd "$WORK/wheels" && sha256sum -c <<'HASHES'
ff5341a86fce2bedfcafbee4f74f236c99ed9a17206e3efdf156850d0f2eab88  uchc-0.2.0a3-py3-none-any.whl
ccab34c1983fe82af1015bba356bf43ac9f34ae09df6802b17a76bcd87367d96  uchc-0.2.0a5-py3-none-any.whl
HASHES
)

for version in a3 a5; do
  python3.12 -m venv "$WORK/env-$version"
  "$WORK/env-$version/bin/python" -m pip install --no-deps \
    numpy==2.2.6 mpmath==1.3.0 pytest==8.3.5 iniconfig pluggy packaging \
    'edcm @ git+https://github.com/The-Interdependency/edcm.git@acadaae913846613c9bbb9ef82d5ce6cf57214b3' \
    'ucns @ git+https://github.com/The-Interdependency/ucns.git@1edfa593ae9d8c9ad394b5462638bcc717f99fbd' \
    "$WORK/wheels/uchc-0.2.0${version}-py3-none-any.whl"
  "$WORK/env-$version/bin/python" -m pip check
done

export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for role in baseline candidate; do
  if [ "$role" = baseline ]; then version=a3; else version=a5; fi
  PYTHONPATH="$WORK/sources/stack" "$WORK/env-$version/bin/python" "$HARNESS" \
    capture "$role" --artifact-root "$WORK" --output "$WORK/$role.json"
  PYTHONPATH="$WORK/sources/stack" "$WORK/env-$version/bin/python" "$HARNESS" \
    capture "$role" --artifact-root "$WORK" --output "$WORK/$role-repeat.json"
  cmp "$WORK/$role.json" "$WORK/$role-repeat.json"
done
"$WORK/env-a3/bin/python" "$HARNESS" compare "$WORK/baseline.json" \
  "$WORK/candidate.json" --output "$WORK/decision.json"
cmp "$WORK/decision.json" "$HERE/evidence/uchc-release-qualification-v1.json"
```

Run the pure qualification tests with either exact environment using
`python -m pytest -q research/edcm/tests/test_uchc_release_qualification.py`.
The old a3 instrument suite remains applicable to its own historical source
checkout and exact producer. A capture may fail due to a genuinely
incompatible release, an unavailable or changed source, or runtime/identity
drift; preserve the actual reason and distinguish FALSIFIED from BLOCKED.
Byte-identical receipt comparison is intentionally scoped to the exact
numeric runtime.

## hmmm

The a5 release is qualified for the eleven frozen English epicycle metric
origins and tested text geometry. Full-corpus a5 MultiWOZ and Molweni runs,
new language domains, and empirically validated metric calibration remain
separate obligations. There is no reason to relabel older evidence.
