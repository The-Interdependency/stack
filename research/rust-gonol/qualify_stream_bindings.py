# ratios: loc_comments=91:2 imports_exports=9:5 calls_definitions=46:5
"""Rebuild the field-to-operation witnesses for the two independently authored byte filters."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from integration.uchc.grammar_inventory.source_binding import bind_source, replay_source
from integration.uchc.grammar_inventory.void import LanguageVoid, recover_glyph
from integration.uchc.grammar_inventory.witnesses import WitnessError
from rust_gonol import byte_stream, native_program
from uchc_halving import closed_record, construct_sequence, replay_closed


RESEARCH = Path(__file__).resolve().parents[1]
# The second traversal in each program contains the space-to-hyphen substitution.
SITES = {
    "java": (b"for", "java/rules/for_statement/members/0", "cast_expression", "value"),
    "typescript": (b"=>", "typescript/rules/arrow_function/members/2", "ternary_expression", "consequence"),
}
OPS = (("lower",), ("replace", 32, 45))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_site(language, source, start, length, cache, offline):
    bound = bind_source(language, source, start, start + length, cache, offline=offline)
    reading = replay_source(language, source, bound, cache, offline=offline)
    require(reading["source"].encode("utf-8") == source, "grammar replay changed source bytes")
    spelling = reading["spelling"]
    void = LanguageVoid(language)
    slots = [recover_glyph(void.describe(c)).identity.receipt for c in spelling]
    summary = {"span": reading["span"], "spelling": spelling, "language_scalar_slots": slots,
               "grammar_root": bound["graph"]["root"], "parent": reading["parent_rule"],
               "field": reading["field"], "node": reading["node"]["kind"],
               "parent_local_status": reading["parent_local_status"],
               "parent_local_candidates": reading["parent_local_candidates"]}
    return bound, reading["pin"]["commit"], summary


def verify_runtime_source(language, source, graph):
    actual = native_program.close(source.decode("utf-8"), source_language=language)
    require(actual["closed_receipt"] == graph["closed_receipt"],
            "runtime construction differs from the supplied source")
    return byte_stream.recover_semantic(graph)


def observe(language, path, cache, offline):
    source = path.read_bytes()
    token, grammar_address, parent, field = SITES[language]
    require(source.count(token) == 2 and source.count(b"45") == 1, "source fixture spans differ")
    token_bound, pin, token_reading = source_site(language, source, source.rindex(token), len(token), cache, offline)
    require(token_reading["parent_local_candidates"] == [grammar_address], "unexpected grammar site for traversal")
    n = source.index(b"45")
    operand_bound, _, operand = source_site(language, source, n, 2, cache, offline)
    require((operand["parent"], operand["field"]) == (parent, field), "unexpected replacement operand site")
    semantic = native_program.close(source.decode("utf-8"), source_language=language)
    ops = verify_runtime_source(language, source, semantic)
    require(ops == OPS and int(operand["spelling"]) == ops[1][2], "replacement operand differs from source")

    participants = tuple(replay_closed(graph) for graph in (token_bound, operand_bound, semantic["closed"]))
    joined = construct_sequence(participants, source="stack:stream-source-bindings/v1")
    reopened = replay_closed(closed_record(joined))
    require([child.interior.receipt for child in reopened.participants] == [p.receipt for p in participants],
            "source or semantic participant changed during recovery")

    altered = source[:n] + b"46" + source[n + 2:]
    changed = native_program.close(altered.decode("utf-8"), source_language=language)
    require(byte_stream.recover_semantic(changed) == (("lower",), ("replace", 32, 46)),
            "source operand change failed to change the recovered operation")
    try:
        replay_source(language, altered, operand_bound, cache, offline=offline)
    except WitnessError as error:
        require(str(error) == "supplied source differs from bound input", "unexpected stale source refusal")
    else:
        raise ValueError("stale source grammar binding accepted")
    try:
        verify_runtime_source(language, source, changed)
    except ValueError as error:
        require(str(error) == "runtime construction differs from the supplied source", "unexpected runtime refusal")
    else:
        raise ValueError("foreign semantic graph accepted")

    return {"source_sha256": sha256(source).hexdigest(), "grammar_commit": pin,
            "traversal": token_reading, "replacement_operand": operand, "operations": ops,
            "semantic_root": semantic["closed_receipt"], "joined_root": reopened.receipt,
            "mutant": {"source_sha256": sha256(altered).hexdigest(), "semantic_root": changed["closed_receipt"],
                       "original_operand": 45, "mutated_operand": 46,
                       "original_binding_refused_mutated_source": True, "original_source_refused_mutated_graph": True}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache-dir", type=Path, required=True)
    cli.add_argument("--offline", action="store_true")
    cli.add_argument("--java-file", type=Path, default=RESEARCH / "java-gonol/fixtures/stream/Normalize.java")
    cli.add_argument("--typescript-file", type=Path, default=RESEARCH / "typescript-gonol/fixtures/stream/normalize.ts")
    args = cli.parse_args()
    java = observe("java", args.java_file, args.cache_dir, args.offline)
    ts = observe("typescript", args.typescript_file, args.cache_dir, args.offline)
    require(java["semantic_root"] == ts["semantic_root"], "languages disagree on the byte operations")
    require(java["joined_root"] != ts["joined_root"], "language-specific constructions collapsed")
    require(set(java["replacement_operand"]["language_scalar_slots"]).isdisjoint(
            ts["replacement_operand"]["language_scalar_slots"]), "same spelling lost its language-specific slots")
    print(json.dumps({"schema": "uchc.stream-source-bindings/1", "java": java, "typescript": ts}, indent=2))


if __name__ == "__main__":
    main()
# ratios: loc_comments=91:2 imports_exports=9:5 calls_definitions=46:5
