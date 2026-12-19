# STACK_MANIFEST.md

Provenance and authority-boundary record for `The-Interdependency/stack`.

- Source snapshot UTC: `2026-08-22T10:19:43Z` (initial participant snapshot)
- Layout migration UTC: `2026-08-30T02:58:49Z`
- PCEA canonical refresh UTC: `2026-08-31T07:49:28Z` at `91ffa8c7249dfb810ca64a0bbc500481c0bd12a9`
- EPAC graduation UTC: `2026-09-12`; immutable `v0.1.0`, public reconsumption and scoped implementation/public-contract transition accepted.
- EPAC extraction reconciliation UTC: `2026-09-05` at `d8868858b2e455381ce670797bdbe47189bdc496`
- English Gonol separation reconciliation UTC: `2026-09-12` at `030022948fb7c749961ae65743a4448c4bb6cbbe`
- English Gonol definition-topology repair UTC: `2026-09-13` at `c1900403b540835bdefa9a1274038b2f806be897`
- English Gonol full-construct v2 verification UTC: `2026-09-14` at `99b3598b02a6e683b3c84184d8ea443b12fc0e1a`
- Python Gonol construction baseline UTC: `2026-09-12` at `0e8384bbb60e4c2189016a212bdd0030d04aed7d`
- EPAC-derived carrier workspace separation UTC: `2026-09-18` at `545e135e2efbbcf29f033ab5530ac4876a68b718`
- URPCS v1 workspace integration UTC: `2026-09-20` from Stack baseline `a428a41a38a8b30bacb7025a4d54070b228a8089`
- URPCS retirement UTC: `2026-09-28`; reported specification divergence; exact intended-design transcript identity unresolved; retained implementation is historical evidence only
- English four-view complete-corpus audit UTC: `2026-09-22`, exact view source `1f9a35eb355296fc88d09784c7a3e2e95511ca31`; all 164,864 words, native and independent agreement.
- Stack-manifest schema: `the-interdependency.stack-manifest` version `1.1.0`
- Work-graph digest (SHA-256 over canonical `repositories` + `research_participants` + `boundaries` JSON):
Work-graph SHA-256: `2299873a556215a9f301f18fa9c82fb5fd91a3b3258fcbd2fe432018b67d35b2`
- Weave workspace creation UTC: `2026-09-28`; new specification-first research starts from the intended multi-arity interleaving mechanism without URPCS inheritance
- Pi radix workspace creation UTC: `2026-10-10`; bounded cross-base computation starts from Stack `ccf707f933a9611d7b7fe13a0417378d8b453a14`
- Machine-readable copy: [`stack-manifest.json`](stack-manifest.json)

## Directory contract

For an established repository participating in stack:

```text
libs/<repo>/       = exact imported canonical repository view at the manifest commit
research/<repo>/   = mutable stack-local research bound to an explicit source identity
```

`libs/` does not gain authority by containing a copy. The owning repository remains
canonical. `research/` does not gain canon status by producing a useful result.

A research workspace normally shares the imported `libs/<repo>/` pin. If it intentionally
uses a different exact source commit, that source identity must be represented explicitly
in `research_participants`; it does not silently refresh or replace the `libs/` pin.

A Python `src/` directory inside `libs/<repo>/` retains the normal package-layout
meaning used by that repository.

## Participants

| Repository | Exact source commit | Source branch | Authority | Stack relation |
|---|---|---|---|---|
| `The-Interdependency/skill-lib` | `e74ce1ee8a2cea50b0a6acce7697a6d3d9b2e128` | main | organization-wide build and evidence doctrine | operational snapshot at `skill-lib/` |
| `The-Interdependency/metapat` | `548420b2e9f0b3df4dacd99b65390b1c6910f7c0` | main | semantic authority (Meta Energy Theory) | canon view `libs/metapat/`; research `research/metapat/` |
| `The-Interdependency/ucns` | `04846c8ae239a775d4d747c79515d5b816a783d4` | main | geometry and mathematical representation | canon view `libs/ucns/`; research `research/ucns/` |
| `The-Interdependency/edcm` | `2a30ed9e2f6e9433c35a7ed92f6edb7e199bf328` | main | measurement and evaluation of text-domain outputs | canon view `libs/edcm/`; measurement research `research/edcm/`; English Gonol construction is separate at `research/english-gonol/` |
| `The-Interdependency/pcea` | `91ffa8c7249dfb810ca64a0bbc500481c0bd12a9` | main | prime circle encryption algorithm | canon view `libs/pcea/`; research `research/pcea/` |
| `The-Interdependency/ptcna` | `4a396551f3b3aa3446aca0f15af8cb96782d9528` | main | prime tensor circled neural architecture | canon view `libs/ptcna/`; research `research/ptcna/` |
| `The-Interdependency/epac` | `949cb1cb304927942966c9fb396caf6227120e7f` | v0.1.0 | independent implementation and public-contract authority for EPAC | immutable release artifact consumer at integration/epac/; historical forge evidence at research/epac/; libs/epac/ remains unpopulated |

## Research-Only Composition Participants

These records bind stack-local research inputs without refreshing `libs/`,
changing canonical repository pins, or presenting the research package as a
release identity.

| Workspace | Participant | Exact commit | Relation | Canonical release |
|---|---|---|---|---|
| `research/epac/` | `The-Interdependency/stack` | `0e8384bbb60e4c2189016a212bdd0030d04aed7d` | historical forge evidence; active implementation consumed from the independent EPAC release | no |
| `research/epac-derived-carrier/` | `The-Interdependency/stack` | `545e135e2efbbcf29f033ab5530ac4876a68b718` | active stack-local carrier audit consuming exact EPAC source; no EPAC implementation/public-contract or scientific standing transfer | no |
| `research/urpcs/` | `The-Interdependency/stack` | `a428a41a38a8b30bacb7025a4d54070b228a8089` | retired substituted-codec historical evidence only; no active URPCS authority or evidence transfer | no |
| `research/weave/` | `The-Interdependency/stack` | `1ba201449731337dc20c564788f4303c8910bfdd` | Stack-owned native binary sequence-cycle candidate; private/public derivation unresolved; no URPCS inheritance or security standing | no |
| `research/weave/` | `The-Interdependency/ucns` | `905e66964a495d7596a577bb64e4158db9465864` | native exact axis-circle and Mobius geometry; source-verified unchanged mathematical producer for native_binary.py | no |
| `research/weave/` | `The-Interdependency/uchc` | `4ad94e92be10d2c4c875a848addfda46f3c7cfdb` | origin/axis architecture and domain migration boundary; architectural reference only; speculative binary implementation remains in Stack until graduation gates complete | no |
| `research/pi-radix/` | `The-Interdependency/stack` | `ccf707f933a9611d7b7fe13a0417378d8b453a14` | stack-local exact radix expansion, prime-block and angular-coordinate experiment; no base-independent law or general prime authority | no |
| `research/pi-radix/` | `The-Interdependency/metapat` | `34d954aa1e2092e615b03a180500f6b6977f501e` | domain-restraint consultation for representation versus invariant; root impact none and no status transfer | no |
| `research/pi-radix/` | `The-Interdependency/skill-lib` | `fb3b53a7629f7f03ecf255167d52c13abef1a979` | pinned build, evidence and structural-update doctrine; no authority transfer | no |
| `research/english-gonol/` | `The-Interdependency/stack` | `99b3598b02a6e683b3c84184d8ea443b12fc0e1a` | stack-local English lexical/gonol construction separated from EDCM; full pinned-corpus v2 build/replay survived; consumes UCNS geometry; EDCM may evaluate outputs but does not define construction | no |
| `research/english-gonol/` | `The-Interdependency/edcm` | `7951ca32ba0f2494dc68ff9b7f6a80151918a56d` | historical English extraction base preserved independently of the current EDCM snapshot | no |
| `research/english-gonol/` | `The-Interdependency/edcm` | `0873c105799681ea1f7ccb3e619d1f7aebbd85e0` | exact repaired EDCM semantic metric-origin producer; preserves canonical O/L identities and proxy-alignment metadata without refreshing `libs/edcm` or transferring measurement authority | no |
| `research/python-gonol/` | `The-Interdependency/stack` | `3dd568e4b40561c11146df789db972a4e789582e` | Python 3.12 source construction with native Unicode scalar identities and original-byte replay | no |
| `research/python-gonol/` | `The-Interdependency/ucns` | `ee8addc0af36f02b64b42cb355734cb72a126ea5` | UCNS supplies the native Unicode glyph, SPACE-relative bearing and optional Public Gonol position | no |
| `research/python-gonol/` | `The-Interdependency/uchc` | `0aa9c7023fdf78632e09af6c253e26957572fe32` | 0.2.0a11 package source for the hash-locked Python consumer | no |
| `research/cpp-gonol/` | `The-Interdependency/uchc` | `ae685bb03c74945bdb21dadd66f12730c4e2b200` | Ordered tree construction for the native C++ value and byte-operation profiles | no |
| `research/cpp-gonol/` | `The-Interdependency/stack` | `7160e8d7cfcb9d237f22427f58121e4772661241` | C++23 physical source and portable local integer binding construction | no |
| `research/cpp-gonol/` | `The-Interdependency/ucns` | `1edfa593ae9d8c9ad394b5462638bcc717f99fbd` | Native UTF-32BE glyphs, optional Public Gonol positions and ordinal disc geometry | no |
| `research/cpp-gonol/` | `The-Interdependency/uchc` | `0aa9c7023fdf78632e09af6c253e26957572fe32` | 0.2.0a11 ordinal-halving API used by the C++ source forge | no |
| `research/cpp-gonol/` | `The-Interdependency/uchc` | `0aa9c7023fdf78632e09af6c253e26957572fe32` | 0.2.0a11 package source for the hash-locked C++ consumer | no |
| `research/cpp-gonol/` | `The-Interdependency/metapat` | `548420b2e9f0b3df4dacd99b65390b1c6910f7c0` | Affixiation semantics consulted without root impact | no |
| `research/cpp-gonol/` | `cplusplus/draft` | `4e4de1df8ee941255b653b61d0a62050b34cf8c9` | WG21 N4950 language profile for physical translation and declarations | no |
| `research/cpp-gonol/` | `fmtlib/fmt` | `40626af88bd7df9a5fb80be7b25ac85b122d6c21` | fmt 11.2.0 Git corpus for physical source replay | no |
| `research/java-gonol/` | `The-Interdependency/stack` | `67951c10a34c1a96ee7a73223186a6b56c9719bd` | Stack development baseline for Java source construction and qualification | no |
| `research/java-gonol/` | `The-Interdependency/ucns` | `1edfa593ae9d8c9ad394b5462638bcc717f99fbd` | Native Unicode glyphs, exact scalar bearings and ordinal disc geometry | no |
| `research/java-gonol/` | `The-Interdependency/uchc` | `ae685bb03c74945bdb21dadd66f12730c4e2b200` | UCHC ordinal construction of Java frames and ordered trees | no |
| `research/java-gonol/` | `The-Interdependency/termux-app` | `3df69d1da197dd9bd71a3bafd902dffd720576b4` | Termux Java corpus for physical replay and a fixed JVM behavior witness | no |
| `research/typescript-gonol/` | `The-Interdependency/uchc` | `ae685bb03c74945bdb21dadd66f12730c4e2b200` | Physical language slots, spellings and ordered trees for TypeScript byte operations and source bindings | no |
| `research/typescript-gonol/` | `The-Interdependency/stack` | `658a7a956a197f9b162a85081e830f4600253fa0` | Shared byte-stream operation model and file translation baseline | no |
| `research/typescript-gonol/` | `The-Interdependency/stack` | `932e05e548c20ebd85bd0d7d1f8e1212c801c4cd` | Historical TypeScript grammar and source-binding qualification | no |
| `research/typescript-gonol/` | `microsoft/TypeScript` | `c63de15a992d37f0d6cec03ac7631872838602cb` | TypeScript 5.9.3 strict compiler witness | no |
| `research/c-gonol/` | `The-Interdependency/stack` | `d38b16cd8f63db8792c6daf78c0358f1bae9b9db` | Stack development baseline for C source construction and qualification | no |
| `research/c-gonol/` | `The-Interdependency/ucns` | `71bd38aec68d705d8f7b7edfaa3104c5c0191e45` | Native Unicode glyphs, exact scalar bearings and ordinal disc geometry | no |
| `research/c-gonol/` | `The-Interdependency/uchc` | `e78780739e81a371b9c2c4d30a51403d25032c9c` | UCHC ordinal construction of C frames and ordered trees | no |
| `research/c-gonol/` | `The-Interdependency/termux-app` | `3df69d1da197dd9bd71a3bafd902dffd720576b4` | Termux C source corpus and fixed native behavior qualification | no |
| `integration/uchc/termux_corpus/` | `The-Interdependency/stack` | `b9c33bad997f0a9cbff762dc07ff044d7faae33b` | Consumer baseline and Java/C witness helper source | no |
| `integration/uchc/termux_corpus/` | `The-Interdependency/uchc` | `0aa9c7023fdf78632e09af6c253e26957572fe32` | Exact a11 source and original archive locks; maintained installed consumer requires public frozen-mode downloads and complete native qualification | no |
| `integration/uchc/termux_corpus/` | `The-Interdependency/ucns` | `1edfa593ae9d8c9ad394b5462638bcc717f99fbd` | Installed mathematical representation producer | no |
| `integration/uchc/termux_corpus/` | `The-Interdependency/termux-app` | `b5d95474d3feca4e0649c4b5ea88b1b58e45c620` | Complete bounded source corpus and two fixed native witnesses | no |
| `integration/uchc/termux_corpus/` | `The-Interdependency/skill-lib` | `4efdbe850a2feed28edb2c1aae6ee5d7720c8083` | Operational discipline source | no |
| `research/mermaid-gonol/` | `The-Interdependency/stack` | `28d17460c03dd10ad23d61759f37ad4384d55e2b` | Stack development baseline for Mermaid flowchart source and relation research | no |
| `research/mermaid-gonol/` | `The-Interdependency/ucns` | `1edfa593ae9d8c9ad394b5462638bcc717f99fbd` | Native Unicode glyphs and exact scalar bearings | no |
| `research/mermaid-gonol/` | `The-Interdependency/uchc` | `74e64947aea8d89a9bf58a8ab8a4d4f6d9cc918e` | English, ordinal and Rust construction and replay for the inverse Mermaid exporter | no |
| `research/rust-gonol/` | `The-Interdependency/stack` | `a5967d32acf7ecd3ec8e3151846226a473fec450` | Stack development baseline for Rust source construction and qualification | no |
| `research/rust-gonol/` | `The-Interdependency/ucns` | `1edfa593ae9d8c9ad394b5462638bcc717f99fbd` | Native Unicode glyphs, exact scalar bearings and ordinal disc geometry | no |
| `research/rust-gonol/` | `The-Interdependency/uchc` | `ae685bb03c74945bdb21dadd66f12730c4e2b200` | UCHC ordinal construction of Rust frames and physical language slots, spellings and ordered trees | no |
| `research/rust-gonol/` | `unicode-rs/unicode-width` | `79eab0d9fc2060783b43046f9611648dcd35172f` | Rust source and terminal-width behavior from unicode-width v0.2.0 | no |
| `research/ucns/` | `The-Interdependency/ucns` | `1975fe70cf4e0826a8020c2da3047569e277af64` | explicit source base for integrated stack-local UCNS research; does not refresh or replace the manifest-pinned `libs/ucns` canonical view | no |
| `research/from-photons-to-macroverse/` | `The-Interdependency/stack` | `77ef8c7fb0ff75a524181655ee9f9641372768f7` | target composition forge baseline at audit start | no |
| `research/from-photons-to-macroverse/` | `The-Interdependency/skill-lib` | `61eb3b14db440e6ee9b7bf8de3b646dbfd00fb32` | audit, domain-claim, work-graph, and hmmm doctrine | no |
| `research/from-photons-to-macroverse/` | `The-Interdependency/metapat` | `d6699e21b11c8f8394998efc34a468e2d6efc8b0` | domain-restraint authority; root impact none | no |
| `research/from-photons-to-macroverse/` | `The-Interdependency/ucns` | `ef98748309913588fb13f389f809d5ef6cb5fec3` | candidate exact visible-circle continuum/gonal trace; no ratification or meaning transfer | no |
| `research/from-photons-to-macroverse/` | `The-Interdependency/edcm` | `eb5f200d48a8c4ffa7b943238407fbdac4934946` | adjacent measurement discipline only; no validation claim | no |
| `research/from-photons-to-macroverse/` | `The-Interdependency/pcea` | `834987cb0c1fea5f62d6ea08e5c5bb878c312646` | adjacent runtime/security work; no ontology transfer | no |
| `research/from-photons-to-macroverse/` | `The-Interdependency/epac` | `d8868858b2e455381ce670797bdbe47189bdc496` | adjacent internal research; no external physics transfer | no |
| `research/english-gonol/` | `The-Interdependency/stack` | `1f9a35eb355296fc88d09784c7a3e2e95511ca31` | complete four-view audit source; existing candidate formulas remain unchanged | no |
| `research/english-gonol/` | `The-Interdependency/ucns` | `1cf10c2df2541a332a77f2ed3feda0c6bef4abcc` | exact eight-file motion dependency closure consumed for every word; no broader geometry selection | no |
| `research/english-gonol/` | `The-Interdependency/skill-lib` | `abd259b4722901317e4388d774a20d6819d959c2` | full-corpus comparison discipline; address utility distinguished from downstream inference usefulness | no |
| `research/zfae/` | `The-Interdependency/stack` | `d713cc5f901d74deb902a191837ef5657dbaba94` | research baseline; no new canonical runtime | no |
| `research/zfae/` | `The-Interdependency/zfae` | `95fd37ef0e1775643399c8a9e8292190abf05c04` | construction questions and source-bound carrier observation | no |
| `research/zfae/` | `The-Interdependency/ptcna` | `a06a049cd8722adaad32dbc9c36d9c87b0204236` | current intended-construction gate; historical scaffold is not intended architecture | no |
| `research/zfae/` | `The-Interdependency/a0` | `f4faf5c50dd5bc55e377279a0e403e088bcdced8` | producer-state and Zeta evaluation source inspection; no runtime mutation | no |
| `research/zfae/` | `The-Interdependency/a0-betatest` | `5d51d70a0ae6044d1386d72bd0cada9d48887f77` | exact heuristic parser comparison source; not equivalent to a0 | no |
| `research/zfae/` | `The-Interdependency/uchc` | `118b48802b20509afa556cf3ce68cee915628af0` | extracted construct and pending release/reconsumption boundary | no |
| `research/zfae/` | `The-Interdependency/metapat` | `548420b2e9f0b3df4dacd99b65390b1c6910f7c0` | current domain-restraint consultation; root impact none | no |
| `research/zfae/` | `The-Interdependency/skill-lib` | `abd259b4722901317e4388d774a20d6819d959c2` | current research, source, structural-update and metadata rules; no snapshot refresh | no |
| `research/zfae/` | `The-Interdependency/ucns` | `4086ab82399c4d142b0eacfbc09e0a69ed151aa5` | exact Public Gonol carrier consumed by the Stack glyph producer for the finite parser profile; no function semantics inferred | no |
| `research/zfae/` | `The-Interdependency/ucns` | `f0d9dd4e111b6e15943e65019d084a353bbb8711` | full native affine transport, retained occurrence fields and comparison geometry for ZFAE | no |
| `research/zfae/` | `The-Interdependency/uchc` | `fbeefb61b353d6d314e4084fe976862880e16b1a` | English 235-bearing grids, native inherited measurements and source-context consumers for ZFAE | no |
| `research/agent-spawning/` | `The-Interdependency/stack` | `811a5e6644f0a57ba84846ad78c383c7fdb8fc8e` | Starting forge baseline for the incubating research workspace | no |
| `research/agent-spawning/` | `The-Interdependency/a0` | `39ca3daef999129668bbb1918eda0280e8a6a557` | Archived spawning implementation and current application integration boundary | no |
| `research/agent-spawning/` | `The-Interdependency/skill-lib` | `b3bcb5f51c19dd9f5e61a38a4d7cb72af178c9cc` | Source-pinned agent-instantiation methodology and project graduation criteria | no |
| `research/a0-municipality/` | `The-Interdependency/stack` | `6504ed963d93836f66fc88e354fe52809a1a3b7a` | starting forge baseline containing the merged English Hilbert candidate, PSFR boundaries and orchestration contracts; placement adds no runtime or canon | no |
| `research/a0-municipality/` | `The-Interdependency/a0` | `ad958a4e5f4cdb17ba815539d2e6a545034db161` | intended municipal phone, permissions, finance and persistence implementation owner; inspected source, not a deployment claim | no |
| `research/a0-municipality/` | `The-Interdependency/ucns` | `380ce7b7ec6b8b45ffa53ea4210070f0b3129747` | source-qualified relational geometry producer; no municipal semantics or operational authority transfer | no |
| `research/a0-municipality/` | `The-Interdependency/uchc` | `0b3ada9ef2f8e32bba10daf104fc0d38730c3a77` | native glyph, word and definition origin reference; current English/Hilbert authority remains Stack-owned pending graduation | no |
| `research/a0-municipality/` | `The-Interdependency/metapat` | `1cdfb09dd00a451cee30eec2e78624df8c682662` | source-qualified semantic distinctions; structural resemblance transfers no authority or status | no |
| `research/a0-municipality/` | `The-Interdependency/skill-lib` | `3024df2b91a2cf7f103dc60640081ec03505335a` | separately pinned current placement doctrine; does not refresh the root operational snapshot | no |
| `research/a0-municipality/` | `The-Interdependency/uchc` | `0401191adcfd490bc98856d3f4f8e9f3c1ae189c` | unmerged PR #3 documentation reference; no duplicate Hilbert implementation or completed graduation | no |
| `research/a0-municipality/` | `The-Interdependency/stack` | `1df56909816362695b3519838dd7da38226ec565` | unmerged draft PR #66 protocol reference only; no implemented recovery, theorem or minimum-complexity claim | no |
| `research/english-gonol/` | `The-Interdependency/ucns` | `0600a23e27af83d06157ee6ca66644dbff613d2a` | native Unicode gonol geometry and exact 16-bit-radius, 32-bit big-endian scalar representation; exact native producer consumed by the Stack UCHC Unicode entrypoint | no |
| `research/english-gonol/` | `The-Interdependency/stack` | `f837e71bd6de2dd5c0ab7388d79f276cf658a67c` | active language construction research forge; starting consumer identity; changed entrypoint is identified by its containing PR commit | no |
| `research/english-gonol/` | `The-Interdependency/uchc` | `7e59f266655b7678b5443c8297c81094b806f36b` | extracted language-hyperspace candidates pending graduation; historical extraction boundary; this forward Unicode entrypoint is not yet extracted | no |
| `research/english-gonol/` | `The-Interdependency/skill-lib` | `7fdbdc4485431cb7f43a32089d10cf882c07ad0a` | construction, domain-claim and cross-repository evidence discipline; governing source for this scoped representation change | no |
| `research/english-gonol/` | `The-Interdependency/ucns` | `0bbed0b3ca7ba507101ada6c8019f870499429fe` | native Unicode gonol geometry, 16-bit-radius big-endian scalars and recursive declared-frame completion; exact native producer consumed by the Stack UCHC Unicode entrypoint | no |
| `research/english-gonol/` | `The-Interdependency/stack` | `798b0b419e9fea897d3fadd2d4b9cb91db68687e` | active language construction research forge; starting consumer identity; changed entrypoint is identified by its containing PR commit | no |
| `research/digital-metrics/` | `The-Interdependency/stack` | `ca190204de25de240662bb438af80c8dc405cea6` | starting identity and owner of the noncanonical digital-metrics research workspace | no |
| `research/digital-metrics/` | `The-Interdependency/skill-lib` | `fb3b53a7629f7f03ecf255167d52c13abef1a979` | manifest-pinned Stack operational doctrine; supplies no metric result | no |
| `research/digital-metrics/` | `The-Interdependency/metapat` | `548420b2e9f0b3df4dacd99b65390b1c6910f7c0` | exact affixiation-harmonics semantic constraint; supplies no calculated metric value | no |
| `research/digital-metrics/` | `The-Interdependency/ucns` | `1cf10c2df2541a332a77f2ed3feda0c6bef4abcc` | exact geometric producer for one-turn and two-turn structural observations | no |
| `research/digital-metrics/` | `The-Interdependency/edcm` | `211ce860446d3576ae2930a101eefdd07d3e3dcc` | merged fail-closed missing-metric decoder prerequisite; no EDCM measurement is invoked by the v0 structural receipt | no |

The imported `libs/` trees are the complete tracked working trees of their source
repositories at the pinned commits, produced from Git trees / `git archive` contents.
VCS metadata, virtualenvs, caches, and untracked files are excluded.

### Digital metrics exact projection

The `research/digital-metrics/` work graph retains these exact authority fields:

| Repository | Authority |
|---|---|
| `The-Interdependency/stack` | composition, strict research protocol, deterministic receipt, and non-transfer boundaries |
| `The-Interdependency/skill-lib` | organization-wide build and evidence doctrine |
| `The-Interdependency/metapat` | semantic definitions, question forms, interpretation constraints, and claim status |
| `The-Interdependency/ucns` | geometry, exact native Mobius transition law, and its own proof status |
| `The-Interdependency/edcm` | measurement projection and result contracts |

The contract audit source-loads `msdmd/parsers/universal.py` from
`research/digital-metrics/vendor/universal.py` only when its SHA-256 is
`15b6d47628083db62428d52a9cecb50831c82a9903a1457c2270bf9878e34c4e` and
its Git blob SHA-1 is `7bc86bf303083c5c0049393d6ce38a50908c4a00`; the skill-lib
commit is the exact participant pin above.

The exact non-transfer boundary projection, in canonical JSON, is:

`{"authority_transfer":false,"empirical_status_transfer":false,"hmmm":["EDCM projection selection and empirical calibration are not part of the v0 structural receipt.","Producer identities are content-bound but are not cryptographic producer signatures.","Independent implementation replay remains required before promotion beyond test-backed Stack research."],"measurement_status_transfer":false,"proof_status_transfer":false,"semantic_mapping":"external-provenance"}`

The imported `libs/` trees are the complete tracked working trees of their source
repositories at the pinned commits, produced from Git trees / `git archive` contents.
VCS metadata, virtualenvs, caches, and untracked files are excluded.


## Research base records

Each established `research/<repo>/` workspace carries a `BASE.json` with:

- owning/source repository;
- exact source commit;
- canon path when one exists;
- authority owner;
- standing `stack-local-research`.

When `BASE.json.source_commit` differs from the repository's manifest-pinned `libs/`
commit, the workspace must carry an explicit matching `research_participants` identity.
That record preserves the newer/different research input without pretending `libs/` was
refreshed. `research/ucns/` currently uses this form: its exact source base is UCNS
`1975fe70cf4e0826a8020c2da3047569e277af64`, while `libs/ucns/` remains pinned at
`04846c8ae239a775d4d747c79515d5b816a783d4`.

A newly separated stack-local component may instead preserve the repository it was
extracted from as provenance while declaring a distinct `project` and stack-local
authority. Such a component must also appear in the stack research-participant graph;
its source repository must stop claiming the separated responsibility at stack level.

EPAC is consumed as an immutable release artifact through `integration/epac/`.
`research/epac/` retains historical forge evidence at its explicit Stack BASE, with
all Python implementation/test copies retired. A `libs/epac/` source mirror is not
required for artifact consumption. The completed scoped authority transition is recorded in
`integration/epac/authority-transition.json`.

Active post-graduation carrier research lives separately at
`research/epac-derived-carrier/`. Its source verifier pins exact EPAC source
bytes for audit purposes; it neither changes the accepted immutable release nor
returns EPAC implementation authority to Stack.

URPCS at `research/urpcs/` is retired historical evidence. The retirement account reports that the GPT-assisted implementation substituted a recursive
pairing/authenticated codec for Erin Spencer's intended multi-arity interleaving
construction. The reason for that substitution remains unresolved. All retained
vectors, decoder evidence, and measurements describe only the substituted codec;
they do not validate or falsify the intended URPCS design.

The intended construction now has a separate research owner at `research/weave/`. Weave preserves the full system rather than naming only the interleave layer: hyperspace/gonol plaintext construction, private-gonol recovery, multiple reconstruction-dependent threads, thread-associated corpus/material, multi-arity bit interleaving, and the intended asymmetric public/private relation. The workspace starts with no implementation inheritance from URPCS and no confidentiality or production-security claim.

ZFAE construction research lives at `research/zfae/`. Its exact research-only
inputs are recorded above. The parser consumes the existing English GlyphGonol
producer at the Stack baseline and the separately pinned UCNS carrier. Its
finite profile preserves occurrences and refuses incomplete gonol admission.
The joint inference experiment uses the research sources `ucns-attention`
and `uchc-attention` together. The historical parser inputs, installed UCHC
reader release and `libs/` pins remain unchanged. See
[the ZFAE replay instructions](research/zfae/README.md) for each profile.

ZFAE retains conceptual authority, PTCNA owns neural construction and a0 owns
runtime integration. The a0-betatest parser remains a separate comparison
source. The PTCNA neural audit remains a prerequisite for neural adoption.

## a0 Municipality placement

`research/a0-municipality/` preserves the complete 2 October 2026 handoff v1.1
and registers its current application-composition placement on 4 October 2026.
The eight research-only identities above bind the starting Stack baseline,
a0, UCNS, UCHC, METAPAT, current external skill-lib doctrine and the unmerged
UCHC migration/holography references. They do not change canonical `libs/` pins.

Stack owns this specification and integration research; a0 owns runtime
implementation. Native construction remains with the declared geometry/language
producers. Read the workspace README for the merged Stack Hilbert status and
incomplete UCHC graduation, then HANDOFF.md for all four workflows, the reserved
fifth, UCNS/UCHC origin requirements and T01–T38. No app, funds, partner authority
or six-month proof is established by this registration.

## License status at pinned commits

| Repository | License file |
|---|---|
| skill-lib | MPL-2.0 (`LICENSE`) |
| metapat | MPL-2.0 (`LICENSE`) |
| ucns | MPL-2.0 at `04846c8` |
| edcm | MPL-2.0 (`LICENSE`) |
| pcea | present (`LICENSE`) |
| ptcna | present (`LICENSE`) |
| epac | MPL-2.0 (`LICENSE`); owner weak-copyleft instruction recorded in the release source |

## Non-transfer boundaries

- `authority_transfer: false` — imported or extracted views do not gain authority merely by location.
- `proof_status_transfer: false` — no proof/theorem status transfers through stack composition.
- `measurement_status_transfer: false` — no measurement/empirical validity transfers.
- `semantic_mapping: external-provenance` — canonical meaning remains owned by source repositories.
- `research/` is explicitly noncanonical stack-local work.
- `libs/` is read-only by contract and is refreshed only from an owning repository at an exact commit.

## Refresh procedure

For each pinned repository, from a clean checkout at the desired commit:

```bash
rm -rf libs/<name>/*
git -C <checkout> archive <commit> | tar -x -C libs/<name>/
```

Then update this file, `stack-manifest.json`, and the matching
`research/<name>/BASE.json`; recompute the work-graph digest; and commit with the new
source commit SHA. Structural ownership/relation changes must additionally follow the
`stack-update` skill and pass `python tools/check_stack_consistency.py`.

Do not edit `libs/<name>/` to create a canonical change. Route the change to the owning
repository, merge it there, then refresh the pinned view.

## Graduation boundary

EPAC has passed its licensed candidate matrix, pre-publication Stack check, immutable
publication and public Stack reconsumption. The historical implementation path is
retired. The clean retired-source consumer gate passed, and the completed scoped
authority-transition receipt records EPAC as graduated. See `integration/epac/` for the immutable
release lock and acceptance evidence. EPAC consumes exact UCNS `6eea1828a34ed8ec99879f8090ea5d48352d8c2d`;
Stack's direct `libs/ucns/` and separate research UCNS pins remain unchanged.

English Gonol Construction remains stack-local research, not EDCM and not an independent
canonical release. Its v2 full pinned-corpus construction/replay survived with compact
committed evidence; that result establishes the construction/replay only, not semantic
quality, geometry canon, or measurement validity.

Python Gonol Construction is also stack-local research. Its Python 3.12 source
constructor has no independent repository/release authority, and its successful replay
transfers no semantic, geometric, measurement, or language-canon status.

URPCS is retired, not a graduation candidate. The reference implementation and
fixtures remain executable historical evidence for the substituted profile only.
No result from that profile may be promoted to a claim about the intended URPCS
construction.

Weave is a new stack-local research component. It is not yet an
independent repository, release, or security-reviewed cryptosystem.

Pi radix is stack-local research. Its finite computations establish the recorded
radix streams and prime-block observations only; representation recurrence does not
establish a base-independent generating law.

## hmmm

- UCNS runtime sources and LICENSE are from `04846c8`. Supporting files outside src retain their historical revisions.
- English Gonol Construction remains stack-local research; independent repository/release authority and the exact UCNS displacement law have not been established.
- Python Gonol Construction remains stack-local research; independent repository/release authority and exact UCNS affixiation geometry remain unresolved.
- URPCS is retired for specification divergence; why GPT flattened/substituted the intended construction remains unresolved, and retained evidence is scoped only to the substituted implementation.
- Weave now runs one explicit native sequence-cycle profile with corpus normalization and prime-derived splits; cryptographic lifting, authentication/state and full-cipher security remain unresolved.
- Pi radix has no established base-independent segmentation law; fixed-symbol and common-information profiles remain bounded computations.
- `skill-lib/` remains a special operational snapshot at stack root rather than following the ordinary `libs/` + `research/` pair.

## UCHC English readers

`research/zfae/` and AHBG select the `0.2.0a11` artifact from
`The-Interdependency/uchc@0aa9c7023fdf78632e09af6c253e26957572fe32`.
[Current selection](integration/uchc/current-release.json) records the exact wheel
and verified public retrieval. Installed complete-corpus CI gates enforce consumer
acceptance. No domain graduation follows.
`research/zfae/UCHC_INPUT.json` and `ahbg/integration/UCHC_STRUCTURAL.json`
record the wheel and both corpus identities. See the
[consumer guide](integration/uchc/README.md) for installation, replay and rollback.

URPCS provenance boundary: the immutable public intended-design transcript identity
and detailed design attribution remain unresolved; see
[`SOURCE_RECEIPT.json`](research/urpcs/SOURCE_RECEIPT.json).

Weave native public/private key derivation and source of asymmetry remain
unresolved. Provenance metadata is not an implementation of that missing law.

## Weave native sequence-cycle candidate

`research/weave/native_binary.py` is the Stack-owned binary-origin and sequence
closure implementation. It consumes the exact UCNS sources above and follows the
UCHC origin/axis architecture, without shipping an ungraduated UCHC domain. The
misplaced UCHC #7 proposal is retained only as source provenance in
`research/weave/NATIVE_BINARY_PROVENANCE.json`. No geometry authority transfers.

The cycle normalizes once with corpus bytes, discovers repeated multi-byte
sequences, retains native whole/occurrence-circle relations, uses scoped numeral
references and prime-route bit partitions, and reverses the completed rounds.
See `research/weave/CYCLE.md` for the explicit profile, exact source lock, bounds
and all-cost accounting. This is construction/recovery, not established encryption.

## Historical English ordinal candidate

The Public Gonol ordinal candidate remains available at its original Stack
revision. The current Unicode-bearing halving consumer is recorded below.
See [source provenance and usage](research/english-gonol/docs/ordinal-geometry.md).

| Source | Exact commit | Role |
| --- | --- | --- |
| `The-Interdependency/ucns` | `71bd38aec68d705d8f7b7edfaa3104c5c0191e45` | Public Gonol and ordinal geometry; exact native producer |
| `The-Interdependency/uchc` | `c514e1a2a3f3da5ffae9ebf76d67a1d348845842` | unmerged ordinal proposal; not English implementation authority; source provenance preserved before rehoming and review repairs |
| `The-Interdependency/skill-lib` | `e46accffcb67a10630516d486c89e67f6ad19c7a` | build, extraction and review discipline; governing source; no geometry authority |

No authority, semantic standing or graduation status transfers.

## UCHC ordinal-halving release

Stack consumes the UCHC ordinal-halving/1 wheel through `integration/uchc/`.
The separate 16 b rad research profile and corpus remain in Stack. UCNS supplies
the scalar bearings, disc geometry, and recursive vector addition. This release
carries ordinal placement and a full additive vector on each epicycle. Historical corpus and broader language graduation records
retain their own producer identities.

The [a3 epicycle transition receipt](integration/uchc/epicycle-release.json) binds
its historical source and public wheel to matching Stack replay results. The
[current a11 selection](integration/uchc/current-release.json) below retains
that authority scope and records public download evidence; installed-consumer
CI continues to enforce acceptance.

| Participant | Repository | Exact identity | Relation |
| --- | --- | --- | --- |
| `ordinal-halving-language` | `The-Interdependency/uchc` | `0aa9c7023fdf78632e09af6c253e26957572fe32` | selected a11 package source for ordinal affixiation and paired epicycle results |
| `ordinal-halving-geometry` | `The-Interdependency/ucns` | `1edfa593ae9d8c9ad394b5462638bcc717f99fbd` | native scalar-bearing geometry and recursive vector addition at the installed producer pin |
| `ordinal-halving-wheel` | `The-Interdependency/uchc` | `d9ce6dc1593e992d9c4d2a81617bf38754e58acfa12baa6a2a90908dce7f29a6` | exact a11 artifact for ordinal and additive epicycle replay; installed-consumer CI enforces public retrieval and replay |
| `language-construction-source` | `The-Interdependency/uchc` | `ae685bb03c74945bdb21dadd66f12730c4e2b200` | Physical language voids, spellings, pages, ordered trees and typed record construction |
| `language-construction-wheel` | `The-Interdependency/uchc` | `84d821531a5c4767b3d5a09b9feb0d76a0498d2ab34a1fda3e4b8d4300027b84` | Installed construction wheel for Stack grammar, translation and skill resolver consumers |
| `skill-resolver-catalog` | `The-Interdependency/skill-lib` | `0375a146a05cd61bb924290c5427752a2c0ded67` | skill definitions and declared loading relations; catalog source for the UCHC resolver and typed-graph control |

The [skill resolver pilot](integration/uchc/skill_resolver/README.md) uses this
scoped catalog alongside the hash-locked UCHC construction wheel. The AHBG host selects
which skills and runner declarations it can disclose.

## English recursive attachment integration

See [recursive-stack.md](research/english-gonol/docs/recursive-stack.md).
The global libraries and historical ordinal source remain unchanged.

| Source | Exact commit | Role |
| --- | --- | --- |
| `The-Interdependency/ucns` | `71bd38aec68d705d8f7b7edfaa3104c5c0191e45` | native recursive planar attachment and exact expression geometry; exact producer for ordered attachment frames |
| `The-Interdependency/stack` | `f19389bd7b15e6540f812ec47d67274e429daec5` | English construction forge pending domain graduation; input baseline; output extraction must pin the resulting forge commit |
| `The-Interdependency/uchc` | `f2528c7f4cc182912df11b92fa355b16231b1fb5` | verified extraction consumer baseline; input baseline; candidate output identity is separate |
| `The-Interdependency/skill-lib` | `d71a3a938cb6d646ffc0b59186452117e4a37d13` | build and verification discipline; resolved governing skills; no geometry authority |

## English Unicode corpus

The [source graph](research/english-gonol/docs/unicode-corpus-work-graph.json) binds the complete corpus to the active Unicode producer.

| Participant | Source | Exact identity | Use |
|---|---|---|---|
| `historical-unicode-corpus-forge-historical-223f2b2c` | `The-Interdependency/stack` | `223f2b2c70ab764826f8d7b99174309e8aaad8b3` | English construction forge. approved integration baseline and sealed structural reader |
| `historical-unicode-corpus-ucns-historical-0bbed0b3` | `The-Interdependency/ucns` | `0bbed0b3ca7ba507101ada6c8019f870499429fe` | UCNS Unicode geometry. native equal-radius scalar and declared-parent construction |
| `unicode-corpus-admission` | `The-Interdependency/ucns` | `4f863ad37096b7baab8f62820ad5cb937b62a3a7` | historical structural admission carrier. reproduce the immutable source admission |
| `unicode-corpus-oewn` | `globalwordnet/english-wordnet` | `dc343f2683279ecbb13fab4e2fd778d7b162d287` | OEWN 2025 source. lexical entries, definitions, membership, order and provenance |
| `unicode-corpus-replay` | `The-Interdependency/stack` | `30e081a5f0e624d4be45161d96fcc09c37c9edb6` | historical English ordinal experiment. preserve original implementation, repairs, corpus witness and operator answers |
| `unicode-corpus-ucd-data` | `unicode.org/Public/18.0.0/ucd/UnicodeData.txt` | `0736451de439ae7baf1425136617da495e09ee5afbe6e394374db7009ea08950` | Unicode Character Database. authenticate numeric repertoire input |
| `unicode-corpus-ucd-math` | `unicode.org/Public/18.0.0/ucd/DerivedCoreProperties.txt` | `09c928886a178fcafd93c29e4bd59073a058e5a100b716d425cb563ab50f68c9` | Unicode Character Database. authenticate Math repertoire input |

## Recursive Unicode addition

The following identities govern current recursive addition. Earlier producer entries retain their historical scope. Publication and authority transition remain separate.

| Workspace | Participant | Repository | Identity | Authority and relation |
|---|---|---|---|---|
| `research/english-gonol/` | `unicode-bit-radius-ucns` | `The-Interdependency/ucns` | `4ac92bc262b0f30eb674df54f24bb26d1d5091a0` | native Unicode geometry and retained recursive vector addition; exact native addition producer consumed by the English constructor |
| `research/english-gonol/` | `unicode-bit-radius-stack` | `The-Interdependency/stack` | `87025797abad4eba7bbcf7faf98275dab2ca8351` | active language construction research forge; historical source for sealed structural admission only |
| `research/english-gonol/` | `unicode-bit-radius-uchc` | `The-Interdependency/uchc` | `b13e0e0614da34e0e47e38d65cfc3de0177514c7` | extracted language-hyperspace candidates pending graduation; previous extracted candidate; the addition increment retains its own source receipt |
| `research/english-gonol/` | `unicode-bit-radius-skill-lib` | `The-Interdependency/skill-lib` | `9e76d5e509bc2ab2de74addaf9ca78d2a171d71f` | construction, domain-claim and cross-repository evidence discipline; governing source for this scoped representation change |
| `research/english-gonol/` | `unicode-corpus-forge` | `The-Interdependency/stack` | `87025797abad4eba7bbcf7faf98275dab2ca8351` | English construction forge; historical source for sealed structural admission only |
| `research/english-gonol/` | `unicode-corpus-ucns` | `The-Interdependency/ucns` | `4ac92bc262b0f30eb674df54f24bb26d1d5091a0` | native Unicode geometry and retained recursive vector addition; exact native addition producer consumed by the English constructor |
| `research/english-gonol/` | `unicode-corpus-admission` | `The-Interdependency/ucns` | `4f863ad37096b7baab8f62820ad5cb937b62a3a7` | historical structural admission carrier; reproduce the immutable source admission |
| `research/english-gonol/` | `unicode-corpus-oewn` | `globalwordnet/english-wordnet` | `dc343f2683279ecbb13fab4e2fd778d7b162d287` | OEWN 2025 source; lexical entries, definitions, membership, order and provenance |
| `research/english-gonol/` | `unicode-corpus-replay` | `The-Interdependency/stack` | `30e081a5f0e624d4be45161d96fcc09c37c9edb6` | historical English ordinal experiment; preserve original implementation, repairs, corpus witness and operator answers |
| `research/english-gonol/` | `unicode-corpus-ucd-data` | `unicode.org/Public/18.0.0/ucd/UnicodeData.txt` | `0736451de439ae7baf1425136617da495e09ee5afbe6e394374db7009ea08950` | Unicode Character Database; authenticate numeric repertoire input |
| `research/english-gonol/` | `unicode-corpus-ucd-math` | `unicode.org/Public/18.0.0/ucd/DerivedCoreProperties.txt` | `09c928886a178fcafd93c29e4bd59073a058e5a100b716d425cb563ab50f68c9` | Unicode Character Database; authenticate Math repertoire input |

## EDCM epicycle projection research

The Stack experiment in `research/edcm/` consumes the exact released UCHC
construction, UCNS geometry, and the maintained EDCM metric definitions.
The [protocol](research/edcm/EPICYCLE_PROTOCOL.json) and
[work graph](research/edcm/EPICYCLE_WORK_GRAPH.json) bind its candidate measurements.
Experiment work-graph SHA-256: `ac4adab9c75b01a0a1a70bd0ea5c64841ff99b65c9fb83980755c0e4b50ef7dd`.

| Participant | Repository | Exact identity | Role |
| --- | --- | --- | --- |
| `epicycle-stack` | `The-Interdependency/stack` | `fd9e43eb9a7f8d3492b98de1f9bcf3af6e06a5c6` | starting forge identity |
| `epicycle-edcm` | `The-Interdependency/edcm` | `acadaae913846613c9bbb9ef82d5ce6cf57214b3` | metric-origin terms, independent raw transcript readout, and measurement contracts |
| `epicycle-uchc` | `The-Interdependency/uchc` | `e8f57c7b663142d98c78e0ed201816327a9fa9cf` | exact source of the released two-vector epicycle implementation |
| `epicycle-ucns` | `The-Interdependency/ucns` | `1edfa593ae9d8c9ad394b5462638bcc717f99fbd` | exact graph replay, local rays, vector expressions and numeric display |
| `epicycle-metapat` | `The-Interdependency/metapat` | `a283a4289c469e8252641aba439fd49d77e671e9` | recursive simplex participation and measurement distinction |
| `epicycle-skill-lib` | `The-Interdependency/skill-lib` | `c778d5c2c9bd2370a4e0e2a0120508377f5ad3eb` | maximal coherent action and cross-source evidence discipline |
| `epicycle-uchc-wheel` | `The-Interdependency/uchc` | `ff5341a86fce2bedfcafbee4f74f236c99ed9a17206e3efdf156850d0f2eab88` | verified release bytes |


## Native source execution within the EDCM contract instrument

The bounded candidate in `research/edcm/python_contracts/native_geometry/`
constructs and executes the supplied scorer source through native grammar, values,
scopes, heap and control. Its [profile](research/edcm/python_contracts/native_geometry/SOURCE_PROFILE.md)
and [replay guidance](research/edcm/python_contracts/native_geometry/README.md)
declare supported syntax, explicit refusals, delegated adapters and qualification.
The Stack implementation is identified by its containing commit; the Stack row
below records the integration baseline. These are research source identities,
not an independent canonical release.

| Participant | Repository | Exact commit | Authority | Relation |
| --- | --- | --- | --- | --- |
| `native-execution-stack` | `The-Interdependency/stack` | `4f8713f8cee712932a4ffe061d4297b187db19dd` | Stack-local bounded contract-evaluator execution profile | integration baseline for native source grammar, values, scopes, heap and control; candidate implementation is identified by its containing Stack commit |
| `native-execution-ucns` | `The-Interdependency/ucns` | `f0d9dd4e111b6e15943e65019d084a353bbb8711` | native scalar bearings and recursive disc-stack geometry | exact geometry producer consumed by the native source-execution lane; no geometry ownership transfers to Stack or EDCM |
| `native-execution-uchc` | `The-Interdependency/uchc` | `fbeefb61b353d6d314e4084fe976862880e16b1a` | ordinal construction and verification of the consumed UCNS producer | exact verified producer loader for native source occurrences and ordered frames |
| `native-execution-edcm` | `The-Interdependency/edcm` | `39a8bbe49560291c516dc79ae84984eb80b029c6` | measurement projection and typed-observation readout contracts | Jaccard readout of independently specified process observations; exact obligations decide pass or failure |
| `native-execution-rule-scorer` | `The-Interdependency/skill-lib` | `32aea61b19aca6c432ac0aa9ff3d5951b1b0eadf` | fixed rule-scorer source and its source-owned behavioral obligations | unchanged complete scorer input and owner evidence for native source-sensitive execution qualification |
| `native-execution-doctrine` | `The-Interdependency/skill-lib` | `4f660b3c74a0c877d3e624032928c8bb03f1b9f2` | cross-repository work-graph, construction-performance and evidence doctrine | exact current doctrine for this scoped structural integration; does not refresh the operational skill snapshot |

The historical interpreted contract lane, epicycle research and their exact pins
remain unchanged. `libs/` and ZFAE pins remain unchanged. General Python source/gonol
construction and bottom-up affixiation remain at `research/python-gonol/`; this
entry assigns only the finite evaluator's source-execution profile. UCNS owns
geometry, UCHC owns its consumed construction/producer verification, EDCM owns
measurement readout, and Stack owns the bounded evaluator candidate.

Source-owned obligations, isolated host witnesses and declared process/library
adapters retain distinct roles. No semantic, proof, empirical, certification,
measurement or release status transfers through these connections. Run the
existing Stack consistency gate and the owning profile's actual-source
qualification before integration; passing structural checks alone establishes
only projection coherence.

**hmmm:** Unrestricted Python and native replacements for the declared adapters
remain outside this finite profile; no general Python construction or canonical
authority transfers.

## UCHC complete-primary source candidate

The explicit current-source profile is recorded under `integration/uchc/`.
It consumes the complete native zero-scale, octave, reciprocal, exact-ray and
near-ray fields before directional energy readout. This is a separately
declared source candidate, not a replacement identity for the installed a11
artifact, historical ComplexSweep, ZFAE thirteen-shape-field replay, or frozen
native source-execution experiment.

| Participant | Repository | Exact source | Authority | Relation |
| --- | --- | --- | --- | --- |
| `complete-primary-ucns` | `The-Interdependency/ucns` | `f99929699932ede8c1ad93e65811947c190caf6b` | native full-coordinate packets, five-channel coupling, physical attachment and common-SPACE gluing | exact geometric source producer for the separately declared complete-primary candidate; historical and other experimental pins remain unchanged |
| `complete-primary-uchc` | `The-Interdependency/uchc` | `b2dd74060949d9db335762b2e19e04f2cbbdd7bb` | source candidate for English contexts, six distinct temperature-field streams and actual source-context shared-occurrence observations | exact five-channel consumer with separate fourteen-condition Boolean admission and separately reported source-context support; no joint six-exposure field or semantic validity follows |

The [integration guide](integration/uchc/README.md#complete-native-primary-source-candidate)
records the current structured entrypoint. It retains six independent
temperature-field streams and separately reports actual source-context
shared-occurrence support. It neither combines the six admission decisions nor
assigns corpus roles new phases or coordinate axes. Historical sum and selected
coordinate projections remain explicit controls. Fourteen
Boolean observations and their availability/nonzero conditions remain distinct
from the five raw coherent fields. Historical support modes and all previously
recorded source/evidence pins retain their original meanings.

UCNS owns the geometric candidate; UCHC owns this source consumer. Stack records
the integration provenance without transferring canonical, semantic, proof,
empirical, certification, measurement or release standing. Recompute and replay
the manifest-bound digital-metrics lock after these exact participants are
frozen; an older graph's receipt cannot attest this graph.

**hmmm:** Static geometric participation does not establish a completed motion
law, unrestricted inference, whole-corpus discrimination or whole-domain
graduation. Outcome receipts identify their own exact profile and scope.
