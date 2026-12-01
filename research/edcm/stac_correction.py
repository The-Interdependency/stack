# ratios: loc_comments=264:49 imports_exports=12:9 calls_definitions=117:10
"""Fixed noncommercial STAC linguistic GOLD Correction-vs-Comment contrast.

Usage from Stack with the exact released-producer environment:
python -m research.edcm.stac_correction --archive /path/stac-linguistic-2018-05-04.zip --inventory
python -m research.edcm.stac_correction --archive /path/stac-linguistic-2018-05-04.zip --output /tmp/stac.json
Repeat with --verify /tmp/stac.json. Only aggregate evidence is emitted.
"""
# === MODULE_BUILD ===
# id: stack_edcm_stac_correction
#   module_name: stac_correction
#   module_kind: experiment
#   owner: The-Interdependency/stack
#   summary: fixed external linguistic GOLD contrast using unchanged Molweni C-origin scores with game and speaker-component clusters
#   public_surface: aggregate-only CLI inventory, execution and replay
#   internal_surface: exact archive and layer reconciliation, native relation eligibility, connected components, score aggregation
#   auth_boundary: none
#   storage_boundary: read-only licensed archive; explicit aggregate file path
#   network_boundary: none
#   user_data_boundary: public STAC source remains in memory; no raw strings, source names, speaker identities or row scores emitted
#   admin_only: false
#   tests: research/edcm/tests/test_stac_correction.py
#   rollout: bounded noncommercial candidate research only
#   rollback: retire instrument while preserving immutable aggregate evidence
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: stac_native_archive
#   given: fixed official linguistic archive
#   then: reconcile exact archive, GOLD discourse/units text and admitted direct offset annotations before scoring
#   class: provenance
# id: stac_direct_relations
#   given: source-native GOLD relations
#   then: admit only unique forward ordered direct Segment pairs within a Dialogue and distinct known Turn emitters; account for all exclusions
#   class: correctness
# id: stac_cluster_scope
#   given: recurring emitters across game records
#   then: derive connected game components before score inspection and preserve whole game and whole component clusters
#   class: correctness
# id: stac_external_readout
#   given: admitted source-native endpoints and exact producer
#   then: unchanged C role and response scores; same-cluster paired AUC; numerical reporting does not imply independently held or generalized confirmation
#   class: provenance
# id: stac_frozen_output
#   given: an aggregate destination
#   then: create a new file exclusively; never replace source archive, frozen metadata or an existing report
#   class: provenance
# === END CONTRACTS ===
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

import numpy as np

from research.edcm import molweni_correction as c
from research.edcm import molweni_incremental as i
from research.edcm import multiwoz_projection as m

PROTOCOL_PATH = Path(__file__).with_name("STAC_CORRECTION_PROTOCOL.json")
TARGET = c.TARGET


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unit_inventory(root, text):
    units = {}
    for node in root.findall("unit"):
        uid = node.attrib["id"]
        kind = node.findtext("characterisation/type")
        start, end = (
            int(node.find(f"positioning/{bound}/singlePosition").attrib["index"])
            for bound in ("start", "end")
        )
        emitter = node.findtext("characterisation/featureSet/feature[@name='Emitter']")
        require(uid not in units and kind and 0 <= start <= end <= len(text), "invalid unit identity or offset")
        units[uid] = (kind, start, end, emitter)
    return units


def parse_document(raw, discourse, units_gold, unannotated):
    text = raw.decode("utf-8", errors="strict")
    require(all(ord(ch) <= 0xffff for ch in text), "non-BMP offset semantics not admitted")
    root = ET.fromstring(discourse)
    require(root.tag == "annotations", "invalid discourse root")
    unit_map = unit_inventory(root, text)
    gold_map = unit_inventory(ET.fromstring(units_gold), text)
    unannotated_map = unit_inventory(ET.fromstring(unannotated), text)
    segs, turns, dialogues = {}, [], []
    unannotated_revisions = 0
    for uid, (kind, start, end, emitter) in unit_map.items():
        if kind not in {"Segment", "Turn", "Dialogue"}:
            continue
        gold = gold_map.get(uid)
        require(gold is not None and gold[1:] == (start, end, emitter), "GOLD unit layer disagreement")
        if kind != "Segment":
            require(gold[0] == kind, "GOLD structural unit disagreement")
        prior = unannotated_map.get(uid)
        if prior is None or prior != (kind, start, end, emitter):
            unannotated_revisions += 1
        if kind == "Segment":
            segs[uid] = (start, end)
        elif kind == "Turn":
            turns.append((start, end, emitter))
        else:
            dialogues.append((start, end))
    all_ids = [node.attrib["id"] for node in root if "id" in node.attrib]
    require(len(all_ids) == len(set(all_ids)), "duplicate annotation identity")
    known = set(all_ids)
    relations = []
    for node in root.findall("relation"):
        terms = node.findall("positioning/term")
        label = node.findtext("characterisation/type")
        require(len(terms) == 2 and bool(label), "invalid native relation schema")
        x, y = (term.attrib["id"] for term in terms)
        require(x in known and y in known, "unknown relation endpoint")
        relations.append((x, y, label))
    multiplicity = Counter((x, y) for x, y, _ in relations)
    counts, selected = Counter(), []
    for x, y, label in relations:
        if label not in TARGET:
            reason = "other_label"
        elif multiplicity[x, y] != 1:
            reason = "ambiguous_pair"
        elif x not in segs or y not in segs:
            reason = "non_segment_endpoint"
        else:
            xs, xe = segs[x]
            ys, ye = segs[y]
            xt = [turn for turn in turns if turn[0] <= xs <= xe <= turn[1]]
            yt = [turn for turn in turns if turn[0] <= ys <= ye <= turn[1]]
            ds = [d for d in dialogues if d[0] <= xs <= xe <= d[1] and d[0] <= ys <= ye <= d[1]]
            if not (xs < ys and xe <= ys):
                reason = "nonforward_or_overlap"
            elif len(xt) != 1 or len(yt) != 1:
                reason = "turn_boundary_unresolved"
            elif not xt[0][2] or not yt[0][2]:
                reason = "unknown_speaker"
            elif xt[0][2] == yt[0][2]:
                reason = "same_speaker"
            elif len(ds) != 1:
                reason = "dialogue_boundary_unresolved"
            elif not text[xs:xe] or not text[ys:ye]:
                reason = "empty_exact_text"
            else:
                reason = label
                selected.append((x, y, TARGET[label]))
        counts[reason] += 1
    require(sum(counts.values()) == len(relations), "relation accounting differs")
    used = {uid for x, y, _ in selected for uid in (x, y)}
    endpoints = {uid: (text[segs[uid][0]:segs[uid][1]], segs[uid]) for uid in used}
    return {
        "counts": counts,
        "label_counts": Counter(label for _, _, label in relations),
        "units": Counter(kind for kind, *_ in unit_map.values()),
        "unannotated_revisions": unannotated_revisions,
        "speakers": {turn[2] for turn in turns if turn[2]},
        "selected": selected,
        "endpoints": endpoints,
    }


def game_components(game_speakers):
    """Connected components of all games, including games with no eligible edge."""
    parent = {game: game for game in game_speakers}
    by_speaker = defaultdict(list)
    for game, speakers in game_speakers.items():
        for speaker in speakers:
            by_speaker[speaker].append(game)

    def root(game):
        while parent[game] != game:
            game = parent[game]
        return game

    for games in by_speaker.values():
        ordered = sorted(games)
        for game in ordered[1:]:
            left, right = sorted((root(ordered[0]), root(game)))
            parent[right] = left
    return {game: root(game) for game in sorted(parent)}


def read_source(archive, protocol, *, check_inventory=True):
    src = protocol["source"]
    path = Path(archive)
    require(sha256(path.read_bytes()).hexdigest() == src["archive_sha256"], "archive identity differs")
    documents, counts, labels, units = [], Counter(), Counter(), Counter()
    speaker_map = defaultdict(set)
    eligible_games = defaultdict(Counter)
    max_length, total_length, revisions, zero_space = 0, 0, 0, 0
    prefix = src["archive_root"]
    with ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), "duplicate archive member")
        for name, expected in src["notice_sha256"].items():
            require(sha256(z.read(prefix + name)).hexdigest() == expected, "source notice differs")
        gold_files = sorted(n for n in names if n.startswith(prefix + "data/") and "/discourse/GOLD/" in n and n.endswith(".aa"))
        for ordinal, f in enumerate(gold_files):
            game = "/".join(f.split("/")[:4])
            gold_units = f.replace("/discourse/GOLD/", "/units/GOLD/")
            unannotated = f.replace("/discourse/GOLD/", "/unannotated/")
            raw = z.read(f[:-2] + "ac")
            require(raw == z.read(gold_units[:-2] + "ac") == z.read(unannotated[:-2] + "ac"), "parallel source text differs")
            doc = parse_document(raw, z.read(f), z.read(gold_units), z.read(unannotated))
            counts.update(doc["counts"])
            labels.update(doc["label_counts"])
            units.update(doc["units"])
            revisions += doc["unannotated_revisions"]
            speaker_map[game].update(doc["speakers"])
            if doc["selected"]:
                documents.append((ordinal, game, doc["selected"], doc["endpoints"]))
                eligible_games[game].update("Correction" if label else "Comment" for _, _, label in doc["selected"])
                lengths = [len(text) for text, _ in doc["endpoints"].values()]
                max_length = max(max_length, max(lengths))
                total_length += sum(lengths)
                zero_space += sum(not text.strip() for text, _ in doc["endpoints"].values())
    components = game_components(speaker_map)
    component_counts = defaultdict(Counter)
    for game, tally in eligible_games.items():
        component_counts[components[game]].update(tally)
    inventory = {
        "gold_subdocuments": len(gold_files),
        "available_games": len(speaker_map),
        "unit_counts": dict(units),
        "relation_occurrences": sum(counts.values()),
        "label_counts": dict(labels),
        "eligibility": dict(counts),
        "eligible_subdocuments": len(documents),
        "eligible_games": len(eligible_games),
        "positive_games": sum(t["Correction"] > 0 for t in eligible_games.values()),
        "negative_games": sum(t["Comment"] > 0 for t in eligible_games.values()),
        "all_speaker_components": len(set(components.values())),
        "eligible_speaker_components": len(component_counts),
        "positive_components": sum(t["Correction"] > 0 for t in component_counts.values()),
        "negative_components": sum(t["Comment"] > 0 for t in component_counts.values()),
        "component_class_sizes": sorted([t["Correction"], t["Comment"]] for t in component_counts.values()),
        "scored_endpoint_occurrences": sum(len(d[3]) for d in documents),
        "maximum_endpoint_scalars": max_length,
        "total_endpoint_scalars": total_length,
        "whitespace_only_endpoints": zero_space,
        "unannotated_unit_revisions": revisions,
    }
    if check_inventory:
        require(inventory == src["expected_inventory"], "frozen inventory differs")
    return documents, components, inventory


def score_documents(documents, components):
    games = sorted({d[1] for d in documents})
    game_index = {game: k for k, game in enumerate(games)}
    component_index = {component: k for k, component in enumerate(sorted({components[g] for g in games}))}
    values, labels, game_clusters, component_clusters = [], [], [], []
    chain = sha256()
    for ordinal, game, selected, endpoints in documents:
        scored = {uid: c.native_endpoint(text) for uid, (text, _) in endpoints.items()}
        for x, y, label in selected:
            row = c.role_scores(scored[x], scored[y])
            values.append(row)
            labels.append(label)
            game_clusters.append(game_index[game])
            component_clusters.append(component_index[components[game]])
            chain.update(c.e.canonical([ordinal, endpoints[x][1], endpoints[y][1], label, scored[x][3], scored[y][3], row]))
    return tuple(np.array(a) for a in (values, labels, game_clusters, component_clusters)), chain.hexdigest()


def experiment(archive):
    protocol = json.loads(PROTOCOL_PATH.read_bytes(), object_pairs_hook=c.unique_object)
    require(sha256(Path(c.__file__).read_bytes()).hexdigest() == protocol["molweni_instrument_sha256"], "score instrument differs")
    require(sha256(Path(i.__file__).read_bytes()).hexdigest() == protocol["paired_instrument_sha256"], "paired estimator differs")
    source, components, inventory = read_source(archive, protocol)
    identity, _ = m.initialize()
    require(identity["work_graph_sha256"] == protocol["work_graph_sha256"], "producer graph differs")
    (values, labels, games, groups), chain = score_documents(source, components)
    require(int(labels.sum()) == inventory["eligibility"]["Correction"] and len(labels) - int(labels.sum()) == inventory["eligibility"]["Comment"], "scored labels differ")
    game_baseline = c.summarize(values, labels, games)
    group_baseline = c.summarize(values, labels, groups)
    # Native summary uses an inference-shaped standing; only its aggregate scores
    # and uncertainty numbers are retained here because the corpus is public and
    # the speaker-disjoint groups are too few for generalized confirmation.
    game_baseline.pop("primary_standing")
    group_baseline.pop("primary_standing")
    report = {
        "schema": "edcm.stac-gold-correction-cross-corpus-report/1",
        "standing": protocol["standing"],
        "protocol_sha256": sha256(PROTOCOL_PATH.read_bytes()).hexdigest(),
        "instrument_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "score_instrument_sha256": protocol["molweni_instrument_sha256"],
        "paired_instrument_sha256": protocol["paired_instrument_sha256"],
        "producer_identity": identity,
        "source": protocol["source"],
        "source_inventory": inventory,
        "edge_evidence_chain_sha256": chain,
        "game_cluster_conditional_summary": game_baseline,
        "speaker_component_sensitivity_summary": group_baseline,
        "game_cluster_paired": i.comparison(values[:, 0], values[:, 1], labels, games),
        "speaker_component_sensitivity_paired": i.comparison(values[:, 0], values[:, 1], labels, groups),
        "generalized_confirmation": "BLOCKED_INSUFFICIENT_INDEPENDENT_COMPONENTS_AND_PUBLIC_CUSTODY",
        "canon_selection": None,
        "hmmm": protocol["hmmm"],
    }
    report["receipt_sha256"] = c.e.digest(report)
    return report


def write_aggregate(destination, raw):
    with Path(destination).open("xb") as handle:
        handle.write(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--inventory", action="store_true")
    mode.add_argument("--output", type=Path)
    mode.add_argument("--verify", type=Path)
    args = parser.parse_args()
    if args.inventory:
        protocol = json.loads(PROTOCOL_PATH.read_bytes(), object_pairs_hook=c.unique_object)
        _, _, inventory = read_source(args.archive, protocol)
        print(c.e.canonical(inventory).decode("ascii"))
        return
    if args.output is not None:
        require(not args.output.exists() and not args.output.is_symlink(), "aggregate destination already exists")
    raw = c.e.canonical(experiment(args.archive)) + b"\n"
    if args.output is not None:
        write_aggregate(args.output, raw)
    else:
        require(args.verify.read_bytes() == raw, "independent aggregate replay differs")


if __name__ == "__main__":
    main()
# ratios: loc_comments=264:49 imports_exports=12:9 calls_definitions=117:10
