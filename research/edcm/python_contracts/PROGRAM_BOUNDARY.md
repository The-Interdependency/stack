# Complete-program boundary migration

Area: EDCM, Stack-local execution qualification. This extends the existing
function profile with an explicit program profile. UCHC retains source recovery;
the Python evaluator owns admitted control flow; versioned library adapters own
their declared operations; EDCM compares observable outcomes.

## Task contract

- Baseline: Stack `85aeba0770a5ae3ab92f4b9229a49a88c9b76ee3`, clean checkout.
- Target: execute the complete, unchanged skill-lib rule scorer at
  `32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf`, including module startup, argv,
  file/stdin bytes, strict decoding, JSON callback, errors, output and exit.
- Baseline observation: `admit(source)` refuses the intact script with
  `module may only declare functions`; nine original owner tests pass.
- Success: independently declared program obligations pass on the original and
  equivalent variant, planted boundary defects fail the named obligations,
  admitted observations agree with CPython 3.12.16, and unsupported operations
  remain refusals even in untaken branches.
- Scope: this directory, new evidence under `research/edcm/evidence/`, and its
  existing qualification workflow. Producer source and historical receipts stay
  at their recorded identities.
- Verification: existing evaluator tests and qualification, complete-program
  tests, fresh-process deterministic report replay, independent review at the
  final candidate, and current GitHub checks.
- Rollback: revert the migration commit; the existing function entry point and
  historical v1/v2 evidence remain available.

## Implementation ownership and interfaces

`program_runtime.py` supplies `ProcessEnvironment`, `ProgramRuntime`, explicit
capability tokens, `FunctionRef`, and `ProgramExit`. It never opens caller-named
host files, imports caller-named host modules, or executes target Python.
Declared files and stdin are in-memory inputs. Native standard-library adapters
are explicit dependencies, not independently reconstructed Python libraries.

`program_admission.py` statically admits the entire program before any effect.
`program_semantics.py` supplies `execute_program(source, environment)` and
executes admitted source through the existing evaluator plus program operations.
It returns an observation with stdout/stderr bytes, termination, effect events,
and adapter provenance. `Unsupported` remains an evaluator refusal, never a
program ValueError or successful termination.

`program_runner.py` recovers source through UCHC, checks independent program
obligations, and qualifies only fixed reviewed programs natively. The public
program checker never delegates target-source execution to CPython. Application
stdout and the machine report are separate values.

`test_program_*.py` belongs to an independent checker. Cases cover native
comparison, nested duplicate fields, exact byte transport, help, status routes,
input errors, effect restrictions, resource refusals, and mutation sensitivity.

## Boundaries and resources

The interpreted lane has no host filesystem, process or network capabilities.
The trusted native qualification uses disposable resources and fixed source
identities; it is not an arbitrary-submission sandbox. Reads, writes, and exit
are observable effects. Unknown/delegated scope stays explicit.

Local Python is 3.12.16; the preflight found approximately 16 GiB disk and 9 GiB
available memory. Existing fixed suites and source replay can complete here.
No arbitrary runtime cutoff is introduced. Existing profile resource refusals
remain distinct from program behavior and failed obligations.

## Observed result

The complete-program qualification reports 120/120 exact CPython matches across
15 process cases and eight variants. The original and equivalent variant meet
all independent obligations; each of six seeded boundary defects fails its
named decisive obligation. The public byte-copy checker passes the original
and rejects the incorrect output-stream variant.

Two fresh CPython 3.12.16 processes with parent hash seeds 71 and 391 produced
the same 992,180-byte report, SHA-256
`4d1ee23d66faea91d4e40889a1cb32fc2b1c6fdbb95725d97890ce0e53fc2a28`.
The v3 archive preserves the full v2 report byte for byte after removing the
new program boundary and restoring the historical instrument identities.
The historical archives are unchanged. Stack consistency passes.

Replay from the Stack root with clean checkouts at the README's exact pins:

```sh
PYTHONDONTWRITEBYTECODE=1 python -m research.edcm.python_contracts qualify \
  --uchc "$UCHC_SOURCE_ROOT" --ucns "$UCNS_SOURCE_ROOT" --edcm "$EDCM_SOURCE_ROOT" \
  --skill-lib "$SKILL_LIB_SOURCE" --rule-scorer "$RULE_SCORER_SOURCE" \
  --output /tmp/program-qualification.json
gzip -dc research/edcm/evidence/python-contract-evaluation-v3.json.gz | cmp - /tmp/program-qualification.json
```

## hmmm

General imports, arbitrary objects, concurrent programs and unrestricted native
extensions are outside this migration. The program profile must document any
JSON value or byte-stream failure outside its admitted contract.
