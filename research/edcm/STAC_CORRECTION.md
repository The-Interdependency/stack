# STAC linguistic GOLD — fixed external-source role comparison

**Standing:** descriptive, noncommercial cross-corpus research. This is an
independent source of compatible discourse labels, not an independently blinded,
independent-person, or generalized confirmatory replication.

## Work packet and admission

The question is whether the unchanged Molweni C-origin role subtraction transfers
to another publicly annotated source, and whether subtracting antecedent cosine
improves upon response cosine alone. No tuning, calibration, threshold selection,
new outcome label or native metric change occurs.

The source is the original [STAC linguistic archive, 2018-05-04](https://www.irit.fr/STAC/stac-linguistic-2018-05-04.zip),
developed in the ERC STAC project (grant 269427), documented by
Asher, Hunter, Morey, Benamara and Afantenos (2016),
[Discourse Structure and Dialogue Acts in Multiparty Dialogue: the STAC Corpus](https://aclanthology.org/L16-1432/).
Annotation semantics and role/offset distinctions are documented in the
[STAC annotation manual](https://www.cs.brandeis.edu/~cs140b/CS140b_docs/stac-annotation-manual.pdf).
The archive's bundled license is **CC BY-NC-SA 4.0**. This packet is limited to
noncommercial research and publishes no upstream text, extracted annotations,
speaker handles, source-derived row identifiers, or individual predictions.
The archive and its licenses remain independently retrievable from their owner.

The admitted official archive has SHA-256
`d652b42513e0e3fba4a9e0a2e5f510357134a61dcef6a7c3490d5f6ee4ed4630`.
Its README describes 45 original corpus games, but this archive physically
contains 41 game prefixes with GOLD files. Every available linguistic GOLD
subdocument is reconciled; this is not a claim about the unavailable games.
Raw text in all three annotation layers is byte-identical, all admitted offsets
are valid UTF-8/BMP scalar slices, and GOLD units agree with the GOLD discourse
Segment, Turn and Dialogue spans/identities. Two earlier unannotated unit
identities lack the later GOLD IDs; GOLD is the annotation authority.

Before scoring, inventory and bounded resource preflight found:

| Quantity | Count |
|---|---:|
| Available GOLD subdocuments / games | 265 / 41 |
| Native Segment / Dialogue units | 11,432 / 1,026 |
| Native relation occurrences | 11,143 |
| Native Correction / Comment relations | 211 / 1,872 |
| Eligible Correction / Comment edges | 52 / 853 |
| Eligible subdocuments / games | 210 / 39 |
| Games with eligible Correction edges | 24 |
| Scored endpoint occurrences | 1,525 |
| Endpoint Unicode scalars / maximum individual length | 24,471 / 100 |

Eligibility is frozen in the [protocol](STAC_CORRECTION_PROTOCOL.json): exactly
one native ordered pair, both direct Segment endpoints, forward nonoverlapping
offsets, one uniquely containing Turn for each, distinct known emitter strings,
one common Dialogue, and nonempty exact text. No Complex Discourse Unit
flattening, invented links, inferred speaker targets, text normalization or
lossy extraction. Other relations and exclusions reconcile. No eligible endpoint
is whitespace-only.

The source dependence unit is consequential. Thirty-nine games contain eligible
edges; linking **all available games** that share an exact source emitter string
(including bridge games without eligible edges) yields six total connected
components, five eligible, four containing corrections. One component contains
39 of the 52 corrections and 587 of the 853 comments. Emitter-string overlap is
a dependence proxy, not verified persistent persons or alias resolution. The
game-cluster interval is therefore conditional/descriptive; the separately
reported emitter-component sensitivity is sparse and dominated by one group.
Neither is independently held confirmatory inference.

## Frozen comparison and results

The final protocol and instrument were frozen before STAC native scoring on
2026-12-01 04:23:59 UTC. Protocol SHA-256:
`584e2af31983458a004dbf15d09654d71ac3ae5545be8c9a91acd0b17b62eb5c`.
The original Molweni results and STAC annotation inventory were known; no STAC
geometry, comparison scores or outcomes were inspected before the freeze.
PR #137 review later changed only the Molweni CLI output immutability path;
the post-outcome provenance repin in the current protocol is SHA-256
`ccf3c4e0c8d25251b40adaaf3929a3fa60ecf1f03bf4d4978b7c003c3602be4a`.
The original frozen bytes are retained at commit
`f8d30093fc966adf7ccb26afe25fc0eb6a6deb93`; the repair metadata binds their
original protocol and paired module identities. The scientific estimator,
selection, decision, margins and all observed results remain unchanged.

The exact released UCHC/UCNS/EDCM producers close and replay each observed
endpoint; the instrument imports the unchanged frozen Molweni score and paired
rank implementation. As in Molweni, `Correction` / `Comment` labels condition
the supplied edge; the comparison does not predict future responses or recover
discourse links. Both score columns use identical resample weights on complete
clusters, 2,000 replicates with PCG64 seed 272729. The existing controls are
descriptive. The provisional +0.02 practical AUC margin remains exactly the
same as in [the Molweni paired protocol](MOLWENI_INCREMENTAL_PROTOCOL.json).

| Readout | ROC AUC | 95% conditional game interval | 95% emitter-component sensitivity |
|---|---:|---:|---:|
| Role subtraction | 0.63243 | 0.56867–0.69049 | 0.49263–0.66139 |
| Response only | 0.69162 | 0.62475–0.75081 | 0.56340–0.72892 |
| Antecedent only | 0.51141 | 0.43537–0.58828 | 0.46935–0.66543 |
| Reversed role subtraction | 0.36757 | 0.30951–0.43133 | 0.33861–0.50737 |
| Maintained response-local C marker | 0.50000 | 0.50000–0.50000 | 0.50000–0.50000 |
| Response scalar length | 0.61566 | 0.56308–0.67731 | 0.52855–0.65582 |

| Paired contrast | Value |
|---|---:|
| Role subtraction minus response-only AUC | -0.059191541 |
| 95% game-cluster conditional paired interval | -0.109699700 to -0.012066696 |
| 95% emitter-component paired sensitivity | -0.128518322 to -0.015649221 |

All 2,000 resamples were defined in both paired analyses. For this fixed STAC
source, subtracting antecedent cosine reduces observed discrimination relative
to response-only scoring. Both diagnostic intervals reject a positive increment
and the provisional +0.02 practical gain. This is a negative external-source
contrast for the specific role-subtraction candidate; it does not falsify a
general EDCM C construct or every possible role/window relation. The sparse
component sensitivity for role-vs-chance itself spans 0.5. The length control
has substantial descriptive discrimination, so even response-only geometry
requires an incremental test against competing source-specific alternatives
before interpretation as construct validity. No post-outcome new fit is made.

The [aggregate receipt](evidence/stac-gold-correction-cross-corpus-v1.json) binds
the exact source, producer and code identities, every relation and eligible
endpoint inventory, source-position aggregate evidence chain, paired uncertainty
and interpretation boundary. Internal receipt SHA-256
`eefcc092a1d2814d95da3a073aaccd47a5b76944ae4650babc23e2b789670408`;
file SHA-256
`7fa482546c41d07a8e401852c31695778703ca579218ad08d6b7a9f2bf309ff5`.
The prior candidate receipt
`a8d1323a57c83a6a493533b7f8b3bc78c7c054c418dc7fd85a8f57db2587c076`
remains available at the same recorded review commit; regeneration to a new
destination followed by exact replay altered only the protocol, paired-module
and receipt digests.
A second native execution independently reproduced every report byte in the
same runtime. Both passes took under ten seconds; all 40 EDCM tests, both ratio
gates and the root Stack consistency gate passed. The earlier Molweni evidence
and negative MultiWOZ outcome remain unchanged.

## Usage

Use [README's](README.md) exact released-producer environment (Python 3.12.14,
NumPy 2.2.6, one OpenBLAS thread), and the prior Molweni incremental research
instrument as pinned by protocol. Obtain the licensed archive from its owner
outside Git. All source members remain read-only; no archive extraction is
required. Supply a new aggregate output path, never an existing file:

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -m pytest -q research/edcm/tests
python -m research.edcm.stac_correction --archive /path/stac-linguistic-2018-05-04.zip --inventory
python -m research.edcm.stac_correction --archive /path/stac-linguistic-2018-05-04.zip --output /tmp/stac-gold-result.json
python -m research.edcm.stac_correction --archive /path/stac-linguistic-2018-05-04.zip --verify /tmp/stac-gold-result.json
cmp /tmp/stac-gold-result.json research/edcm/evidence/stac-gold-correction-cross-corpus-v1.json
```

## hmmm

Generalized replication is blocked by public test custody, dependence across
game records, sparse independent emitter components, and source-specific
annotation semantics. An independently held compatible corpus with adequate
independent groups and frozen adjudication, sampling and stopping is required
for a confirmatory inference. No commercial use or license transfer, and no
canon selection or production activation. Do not tune either public test.

GPT generated from context and prompt by Erin Spencer.
