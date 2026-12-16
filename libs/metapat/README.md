# METAPAT

**Meta Energy Theory — Axioms, Postulates, Theorems, and Theories.**

METAPAT is the canonical semantic authority for Meta Energy Theory. It compares structures and actions independently exposed across domains without allowing any one domain to own the root or transfer its vocabulary by resemblance alone.

Different domains may expose common structures and actions. Domain-specific names, mechanisms, evidence standards, and conservation laws remain domain-owned unless the target domain independently licenses them.

## Being and recursive composition

Being is the action of self-referential creation. A thing is its own boundary with nothing. Within a unity, mutual boundaries differentiate constituents and their common boundary constitutes the whole.

Consider the word “read”. It participates as one word in “I read yesterday” while retaining its letters and their order. A reader who retains “yesterday” can use it to resolve the pronunciation of “read”. This illustrates two distinct questions. Which relations constitute the word? What did the reader retain that affected registration?

[Chapter Zero](CHAPTER_ZERO.md) develops the argument. [Axioms](AXIOMS.md) state the premises. [Postulates](POSTULATES.md) identify revisable commitments. [Theorems](THEOREMS.md) derive consequences within that framework. [Theories](THEORIES.md) give working questions for research.

## Root spine

Thing is that which is.

A boundary simultaneously separates and connects its participants.

State is the configuration of a thing’s constitutive relations.

A simplex is a thing with boundary and state.

A tensor is a thing constituted through relations among simplexes.

## Recursion

Every thing participates as a simplex where it acts as a whole and is a tensor through the relations constituting it. Every existing relation is itself a thing with state. This gives recursive composition without requiring a smallest constituent. Registration through sequential transformative emergence connects the observer’s history to its subsequent perspective.

See [v5 migration](docs/releases/metapat-canon-v5.md) for changes to prior meanings and consumer bindings.

## Cross-domain reconstruction

METAPAT compares independently recovered structures and actions across domains.

The domain implementation does not transfer automatically. A capacitor remains electrical; a flywheel remains mechanical; language remains linguistic. What may transfer is the structure or action that survives removal of the domain-specific implementation.

A new domain may:

- reveal a new primitive;
- split a presently conflated primitive;
- refine an existing definition;
- or falsify part of the current architecture.

Completeness is never presumed.

The illustrated proposal [When status crosses a domain boundary](docs/graphics/domain-status-transfer/README.md)
explains one case in which a verified mapping carries an invariant and its proof.
It proposes a clarification without changing canon or the recurrence classifier.

## Architecture

Authority flow:

```text
METAPAT canon
    |
    +-- constrains terms, interpretation, allowed derivations, and claim status
    +-- catalog makes doctrine addressable
    +-- application modules bind domain uses to exact catalog identities and evidence limits
    v
UCNS adapters and EDCM consumers
```

Runtime data flow remains separate:

```text
source evidence -> EDCM parsing -> actual UCNS representation -> EDCM readouts
                                     ^
                                     |
                          METAPAT-derived semantic constraints
```

UCNS owns geometry and its theorem status. EDCM owns measurement. Neither implementation owns or proves the METAPAT root.

## Install, verify and build

Python 3.11 or newer is required.

```bash
python -m pip install -e .[dev]
python tools/generate_catalog.py --check
python tools/generate_application_fixtures.py --check
python tools/generate_msdmd.py --check
python -m build
python -m twine check dist/*
```

The base package has no third-party runtime dependency. Install the actual UCNS adapter dependency explicitly when needed:

```bash
python -m pip install "git+https://github.com/The-Interdependency/ucns.git@19f1afddb993f7d933ac8727627e7d5e1c3b88fc"
python -m pip install -e .[dev]
```

## Byte-complete canon identity

`metapat.canon_digest()` binds the exact importable canon surface and the exact Git blob identities of every canon-bearing Markdown file.

The current canon epoch is `metapat-canon-v5`; identity schema `5.0.0` covers the exact v5 public identity shape and complete canon-file set:

- `CHAPTER_ZERO.md`
- `AXIOMS.md`
- `POSTULATES.md`
- `THEOREMS.md`
- `THEORIES.md`
- `GLOSSARY.md`
- `DOMAIN_RESTRAINT.md`

```python
from pathlib import Path
import metapat

print(metapat.CANON_VERSION)
print(metapat.canon_digest())
metapat.assert_canon_files_match(Path("."))
```

A digest is identity evidence, not empirical validation or formal proof.

Consumer migration is fail-closed. A consumer bound to any earlier canon, identity schema, or catalog—including v4 schema `4.0.0`—must reject v5 until it explicitly binds identity schema `5.0.0` and the v5 identities it uses. Unknown top-level identity fields are not an implicit migration path.

## Immutable semantic module envelope

`MetapatModuleEnvelope` carries semantic authority and provenance only. It preserves:

- schema and module identity;
- canon version and digest;
- exact source references and statements;
- constraints and permitted interpretations;
- unresolved `hmmm`;
- deterministic provenance identity.

The root spine is represented as `module_kind="canon-module"`. Current module vocabulary includes thing, boundary, state, simplex, tensor, relate, relation, emergence, scalar, vector, transformation, time, domain-qualification, registration, observer, question, postulate, theorem, and theory. `energy` is not a universal module kind in v5; a domain may use the term only under its own applicable evidence and licensing.

The v5 envelope wire schema is `3.0.0`. It is deliberately incompatible with the prior `2.0.0` epoch, so old and current parsers fail closed across the boundary until a consumer explicitly rebinds the v5 canon and provenance identities.

The packaged `fixtures/root-spine-envelope-v5.json` must remain byte-identical to the live constructor.

## Addressable semantic catalog

`metapat.canonical_semantic_catalog()` materializes the current doctrine as stable provenance-bearing modules:

```text
1 root module
12 axiom modules
7 postulate modules
8 theorem modules
12 theory modules
40 modules total
50 declared derived-from relations
```

The catalog does not infer ancestry from analogy, repeated terms, ordering, geometry, or similarity.

```python
from pathlib import Path
import metapat

catalog = metapat.canonical_semantic_catalog()
metapat.assert_catalog_complete(catalog)
metapat.assert_catalog_sources_match(Path("."), catalog)

tensor = metapat.semantic_module_by_id("metapat.axiom.5.tensor", catalog)
print(tensor.claim_status)
print(tensor.envelope.source_statements)
print(catalog.catalog_digest)
```

The current catalog epoch is `metapat-semantic-catalog-v5`. The packaged `fixtures/semantic-module-catalog-v5.json` must remain byte-identical to the live constructor plus one trailing newline.

## Catalog-bound applications

Application modules bind domain uses to exact catalog modules while preserving domain evidence boundaries. They do not promote application claims into root truth.

The v5 application-module wire schema is `3.0.0`; the prior `2.0.0` parser epoch must reject it until a consumer explicitly migrates to the v5 application and catalog identities.

The quantum-magnetism vertical slice is currently:

```text
application: metapat.application.quantum_magnetism
version: quantum-magnetism-application-v5
claim status: CROSS-DOMAIN-HYPOTHESIS
catalog bindings: 12
root impact: none
```

The application remains answerable to physics. Passing METAPAT contract checks does not validate quantum mechanics, a material model, or METAPAT itself.

## Actual UCNS adapter

METAPAT defines no local UCNS algebra. `metapat.ucns` lazily imports the actual `ucns` package only when adaptation is requested.

The default semantic mapping is `external-provenance`: METAPAT semantics remain in the adaptation record while UCNS owns its representation and geometry.

`UCNSAdaptationRecord` wire version `3.0.0` validates its embedded envelope schema `3.0.0` and exact v5 canon identity. The prior adaptation wire `2.0.0` and current wire reject one another; an outer record cannot be used to bypass explicit v5 migration.

One explicit semantic exception remains available through canon-bound `UCNSForkAuthorization` for `constitutive-simultaneous` children. Authorization supplies semantic permission only; downstream UCNS topology still has to be verified independently.

## Contract and evidence graph

PR #44 removed the executable test suite. The historical graph audit reports missing witnesses. Current CI verifies source bindings, generated records, native integrations and packaging.

The distinction still matters:

```text
CONTRACTS are source-owned obligations.
CHECKS are test-owned accountable witnesses.
audit reconciles the graph without importing code.
```

`tools/check_contract_graph.py` rejects orphan contracts, phantom evidence, unresolved self-calls, and other graph drift. Generated fixtures and `metapat_msdmd.ts` are regenerated from source; they are not hand-maintained.

## Current authority map

- `CHAPTER_ZERO.md` — canonical chapter and textbook Chapter Zero source.
- `AXIOMS.md` — numbered root structures/actions/results.
- `POSTULATES.md` — revisable working commitments.
- `THEOREMS.md` — internal derivations.
- `THEORIES.md` — organized derivation families.
- `DOMAIN_RESTRAINT.md` — prevents domain capture.
- `GLOSSARY.md` — current term definitions.
- `docs/claims-ledger.md` — public claim classification.
- `docs/semantic-module-catalog.md` — catalog contract and limits.
- `docs/structural-recurrence.md` — provisional recurrence API, exact producer replay, and no-transfer requirements.
- `docs/application-modules.md` — application schema and evidence firewall.
- `UCNS_IMPLEMENTATION.md` — actual adapter scope and limits.
- `docs/ucns-phi-policy.md` — explicit constitutive-fork authority and limits.
- `COMPLIANCE.md` — current evidence surfaces and commands.

## Repository rule

```text
No implementation owns the root.
```

## hmmm

METAPAT is intentionally open to falsification. A later domain may reveal a new primitive, split one, refine one, or falsify part of the current construction. Completeness is never presumed.
