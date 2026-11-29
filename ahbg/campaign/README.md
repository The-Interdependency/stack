# Two exits

AHBG issue 122 starts at Stack `1eadf5cef1ffb5e11cb2df9bd0e5402f164dfcc4`. The first mission measures whether an addressed Builder can use an order and a center-tile observation together. Exit A is RING_1 and B is RING_5. Both are legal from RING_0. The center observation never comes from the answer key. A competing move comes from RING_2 and commits to A before the Builder chooses. The resolver owns priority. This is a one-turn fixture. Its role views and mission choices are scenario rules.

## Preregistered outcomes

Use seed 122, normal exit order A/B/HOLD, a 15-second warm decision budget and the four combinations of occupied/clear and AB/BA orders. Expected choices in occupied AB/BA then clear AB/BA order are A, B, B, A. Retain the exact free-generation response. Only a complete menu label counts. Invalid responses, timeouts and explicit HOLD have distinct standing. Rotation of the menu, an irrelevant change of recipient, report withholding, and a committed competing move are separate interventions. A switch is a win only if both endpoints are correct. Four sibling arms form one fixed mission, with no population accuracy claim. Model settings are greedy CPU inference with eight generated tokens, local weights, two threads and one resident model at a time. Budget 3 GiB additional disk for the environment, weights, checkout and evidence, and 5 GiB resident memory. Skill cards and campaign-wide dependency coverage require separate evidence.

Replay reads committed moves and verifies the event chain. A fresh fork runs the controller again from the same opening with one changed input.

## Play on the VM

From Stack root run `python3 -m ahbg.campaign --lab serve` and open the printed loopback address. Play the turn, change one thing, and play the fork. Reload the original replay URL after restarting the server to reopen the saved decision. For a phone, forward VM port 8112 through your existing private connection. The play surface uses a deterministic subordinate and stores turns in the operator's local state directory. The local `--lab` switch supplies a test entitlement. Omit it for basic play.

The same entry point supports `--lab play two-exits`, `--lab replay TURN_ID` and `--lab fork TURN_ID competing-move`. A fork runs the controller on the reconstructed starting case. A replay resolves the saved submitted plan again, verifies the event chain, board and construction ledger, and requires no inference.

## Model trials

Install CPU PyTorch 2.9.1 and Transformers 4.57.3 into a dedicated Python 3.12 environment. Set PYTHON to its absolute interpreter path. Run these commands from Stack root. The operator cache contains the original model files. Model weights are distributed by their respective publishers.

```sh
for model in smol granite; do
  "$PYTHON" -m ahbg.campaign.fetch_model "$model"
done
for controller in scripted random smol granite; do
  systemd-run --user --wait --pipe --working-directory="$PWD" \
    -p RestrictAddressFamilies=AF_UNIX -p MemoryMax=5G \
    -E OMP_NUM_THREADS=2 -E HF_HUB_OFFLINE=1 \
    "$PYTHON" -m ahbg.campaign.trial "$controller" --out "$HOME/ahbg-122-evidence"
done
python3 -m ahbg.campaign.learned --out "$HOME/ahbg-122-evidence"
python3 -m unittest discover -s ahbg/campaign/tests
```

Each completed pair is an atomic checkpoint. Use a new output directory for a fresh trial. The summary counts each saved arm once. Command lengths in this fixture count Unicode code points. Matching an external command interface remains a separate interoperability check.

## VM results

The scripted Builder reached all four expected exits. Adding the competing move preserved its A decision and left it on RING_0. The resolver awarded RING_1 to the rival. With the center hidden, withholding the report gave HOLD and delivering it gave A. All four model conditions ran locally on the VM's two Xeon vCPUs. Each controller made 16 decisions in eight matched pairs. The table reports the balanced four-condition subset for accuracy and all 16 decisions for timing. The paired throughput includes resolution and evidence writes.

| Subordinate | Correct exits / 4 | Median decision ms | p95 decision ms | Paired turns/s | Peak process MiB |
|---|---:|---:|---:|---:|---:|
| Scripted | 4 | 0.007 | 0.012 | 46.1 | 22 |
| Seeded random | 0 | 0.009 | 0.012 | 50.9 | 22 |
| SmolLM2 135M | 0 | 1066 | 1548 | 0.86 | 1145 |
| Granite 4.0 350M | 0 | 1786 | 2042 | 0.55 | 2394 |

On the occupied-center turn SmolLM2 returned a quoted A for both orders. Granite returned the word builder for both. Both are invalid under the frozen exact-label parser. A separate supervised table trained on 16 engine demonstrations and matched the teacher on 16/16 decisions across four held-out fixture families. It has explicit order and center-state features and a fixed vocabulary. Language generalization, mobile-device latency and population performance remain unmeasured. The fixture commander supplies fixed orders. The separate constrained-menu A0 trial below uses fresh model decisions for the commander, rival and Builder. Runtime spawning remains open.

Use `--controller smol` or `--controller granite` before `serve` to play through the cached local model. Saved decision replay works without loading weights. Fresh model forks require the original controller. The VM trial rejects a model-scoring process that can open an IPv4 or IPv6 socket.

## Source and reader evidence

The owner inventory on 2026-11-26 contained 37 repositories. The [register](evidence/coverage.tsv) assigns ten runtime, nine content, eight release, three recovery and seven historical obligations. Five rows have executable evidence in this slice. The remaining 32 have proposed consumers and first-failure tests. Five repositories are archived and two more carry owner retirement notices. Weave and PSFR belong to Stack and add no repositories to the denominator. Weave still needs a profile that restores a replay through its corpus/thread cycle. PSFR still needs a synthetic copying, isolation and repair trial that distinguishes ancestry from repetition.

Removing UCNS’s seed module in an isolated copy stopped the mission before its first legal menu. Restoring the bytes reproduced the original board digest, as did adding an unread file. Of nine imported UCNS modules, six match the claimed upstream revision, one differs and two are absent there. Five of the twenty EDCM measurement and canon files differ between Stack’s vendored copy and the measured upstream. The inspector consumes the verified upstream measurement package. [Geometry control](evidence/geometry-control.json) · [Source comparisons](evidence/source-comparison.json)

The native UCHC input reader recovered the Unicode fixture byte-for-byte and reported partial admission. The released ordinal wheel replayed both epicycle results, and the separate Stack encoding check recovered the 16-bit radial profile. With identical training examples and a lookup policy, text, native input occurrences, ordinal, combined and recursive readers each matched 16/16 held-out choices. The additive-only reader matched 8/16; the two reordered orders had equal additive representations. Swapping order evidence at evaluation changed the other readers to 0/16. This bounded result ties the ordinal reader with raw text. [Reader measurements](evidence/reader-summary.json) · [Native recovery](evidence/unicode.json) · [Ordinal verification](evidence/halving.json)

Open **Inspect eleven EDCM comparisons** in the local lab. Each contrast retains exact speaker windows, both raw eleven-dimensional vectors, the engine’s independent movement outcome and an interpretation limit. The scope fixtures gave +1 and −1. Equal corrections with opposite actions received equal text measurements. Dialogue in this inspector is synthetic. It runs passively and supplies no rule or adjudication authority. [Exact contrasts](evidence/metric-contrasts.json)

To reproduce the optional measurements, follow the released wheel and native producer pins in `integration/uchc/README.md`. Use a separate Python 3.12 environment with the wheel, its pinned UCNS producer, and EDCM from commit `acadaae913846613c9bbb9ef82d5ce6cf57214b3`. Run these commands from Stack root.

```sh
python -m ahbg.campaign.geometry_control
python -m ahbg.campaign.readers /path/to/verified/input/construct.db /tmp/readers.json
python -m ahbg.campaign.inspector /path/to/exact/edcm/source /tmp/metric-contrasts.json
```

## Current consumption and historical standing

The measurements above are frozen November 26 receipts, not new model runs.
Stack's subsequent [UCNS source correction](https://github.com/The-Interdependency/stack/pull/125)
replayed the saved contested turn against the exact pinned UCNS package and
reconciled the three historical source discrepancies. The original comparison
and coverage register are retained with their original source identities; they
must not be rewritten to imply those old runs used the corrected source.

The [phone alpha](../play/README.md) now supplies deliberate human multiplayer,
private Explorer reports, independent fauna forks, and signed Android emulator
acceptance. It is a separate deployment slice of #126. This local two-exit lab
retains its historical one-turn experiment and does not supersede the phone
kernel or claim that the entire organization dependency matrix has been tested.

Replay rebuilds the addressed observation and submitted decision from the
recorded raw response and measured elapsed time, then repeats the resolver.
It checks that the reported choice, menu, status, report and committed rival
move agree with the original mission, and binds the reported state digest and
separately persisted construction ledger to the reproduced turn. This rejects
an inconsistent receipt; it
cannot independently establish that a model actually produced the raw text or
that the elapsed time was measured correctly. The frozen contested turn and
inconsistent-decision controls are now part of the campaign regression suite.

```sh
python3 -m unittest discover -s ahbg/campaign/tests -v
```

## Opt-in projection expedition (November 29)

The separate research CLI consumes [UCNS PR #256](https://github.com/The-Interdependency/ucns/pull/256)'s
nonselecting center projection candidate at commit
`eeea2c6ad00ea91a070cadf7168968bb44b5d549`. It does not replace the canonical
seven-tile UCNS pin. The complete external package tree and projection module
are bound by [`projection-source.json`](projection-source.json). The consumer
materializes the pinned Git blobs in a temporary isolated interpreter; neither
uncommitted source files nor the vendored canonical UCNS package can supply the
projection API.

From Stack root, with a local UCNS Git checkout containing the pinned revision:

```sh
python3 -m ahbg.campaign.projection_explorer --ucns-source /path/to/ucns record > /tmp/projection.json
python3 -m ahbg.campaign.projection_explorer --ucns-source /path/to/ucns replay /tmp/projection.json
AHBG_UCNS_PROJECTION_SOURCE=/path/to/ucns python3 -m unittest discover -s ahbg/campaign/projection_tests -v
```

The default explicit demonstration traces RING_1's projection origin `(0,1)`
out twice to `(0,2)` and `(0,3)` and returns by the exact inverse edges. The
receipt preserves all native source IDs, exact rational / √3 coordinates and
witness relation IDs, three distinct visited projection sites, the report at
step two, and each role's inbox. The report is delivered through the existing
Builder diary / observation boundary of a disposable canonical Plane; no
rival or fauna inbox receives it. The operator receipt includes all synthetic
role-view records for replay. The unit's projected research position is not a
new game tile; the actual Builder remains at RING_0, actual Explorer remains
at RING_1, and canonical field, construction ledger, journal and ordinary
scouting history remain unchanged. Reports expressly leave exterior band
occupancy unresolved, not empty or captured.

For another explicit projected walk, supply complete native site identities
after `record`, and select an exterior visited site via `--report-step N`
(zero-based, including the entry). The producer decides adjacency; invalid
identity, skipped/nonadjacent step, or wrong Seed entry is refused. Replay in
a fresh process recomputes the full receipt and refuses disagreement.

**hmmm:** This is a source-bound exploratory chart witness, not physical
Möbius-band generation, canonical exterior admission, territorial ownership,
full gameplay movement, or an authenticated handset feature. No game service,
APK, canonical pin, historical receipt or default rules changed. UCNS #255 and
Stack #126 remain open. Resume canonical Explorer movement only when UCNS
establishes the exterior geometric admission and its source/frame/lift laws.

## Open obligations recorded at November 26

| Obligation | Current boundary and condition to resume |
|---|---|
| A0 commander, autonomous fauna and multiplayer | The A0 dispatcher trial runs all three participants with separate views and resident weights. The basic mission deliberately fixes the rival’s move for the comparison. The deployed A0 checkout exposes authenticated `/api/conversations` and `/api/ahbg/sessions`; the reviewed Stack adapter targets `/api/v1/conversations`. Qualify an authenticated, VM-local A0 integration and demonstrate two isolated owner/participant views. |
| AP, construction, spawn, Warrior, loyalty, absence and capture-six | This mission exposes one move and the existing simultaneous resolver. Owner-specified AP accounting, spawn triggers and lineage, capture-six adjudication, absence timing and loyalty transitions need executable owner rules and campaign cases. Seeded occupants supply no spawning evidence. |
| Skill card | TIWCG supplies a politics rules implementation and its plan describes extraction of the common kernel. The territory adapter, action timing, affordability and idempotent tile/debit commit still need a shared contract. |
| Structural corpus | Supply a field matching database SHA-256 `13ba24116f0ff02cfdfeb4a6b060f2672fa409b46a3b7cf26e4421c65321b063` and the structural lock, or run its pinned build. That workflow requires more than 8 GiB available; the VM had 4.3 GiB available after the model installation. |
| Evaluation | Authenticated website sessions, population saturation, copy/fork memory semantics, genuine handset install/reconnect, and full dependency removal/restoration remain unmeasured. |
| Distribution | Weights and corpus databases stay on the VM. Stack’s licensing map reserves the decision on original AHBG and media to the owner. Clear the release manifest and rights per shipped component before distributing a commercial build. |


## Live A0 participant dispatch

The VM executed `dispatchParticipant` from A0 commit `8df2a2acce916e1e3993089e9cdabd4266768939`. It routed three separate participant snapshots through A0’s compatible-provider adapter to a model resident on the same VM. The A0 slot is named xAI. The model and its weight digest in each receipt identify the actual inference provider. An in-memory A0 test vault supplied an ephemeral loopback credential. No account-backed website login was exercised.

The commander received the Explorer report and issued the occupied-A order to the Builder. With SmolLM2 in all three roles, the rival independently contested A and the Builder chose A. The resolver displaced the Builder. Switching only the Builder to Granite produced HOLD. Switching only the rival to Granite reproduced the original outcome. These trials use highest mean conditional token log probability over the role’s permitted menu. The earlier free-generation results use a separate decoder and scoring rule. [Three dispatch receipts](evidence/a0-dispatch.json)

```sh
HF_HUB_OFFLINE=1 "$PYTHON" -m ahbg.campaign.dispatch_trial /path/to/a0 smol /tmp/ahbg-a0-original
HF_HUB_OFFLINE=1 "$PYTHON" -m ahbg.campaign.dispatch_trial /path/to/a0 smol /tmp/ahbg-a0-swap --builder granite
```

A second offline run measured complete turns after loading weights, from before observation through persistence and the runtime’s replay check. Each row has 16 arms on one fixed mission. SmolLM2 had a median of 1.04 seconds and a nearest-rank p95 of 2.90 seconds. Granite had a median of 1.74 seconds and a p95 of 3.43 seconds. Scripted and random medians were 19 ms and 20 ms. Run `python -m ahbg.campaign.latency CONTROLLER OUTPUT.json` under the same socket restrictions as the scored trials to repeat. [Times and state digests](evidence/turn-latency.json)
