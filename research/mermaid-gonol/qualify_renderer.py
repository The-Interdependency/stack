"""Exercise the public exporter with the upstream Mermaid parser and SVG renderer.

Install Playwright for Python, supply Chromium and the pinned Mermaid bundle,
and make the UCHC producers and native UCNS dependency importable. Run:

    python qualify_renderer.py --bundle mermaid.min.js --chromium /path/to/chromium

The script reads local inputs only. Obtain mermaid.min.js from BUNDLE_URL below.
The result counts SVG node groups and Mermaid database edges on the fixed corpus.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from english_gonol.punctuation import parse_punctuation
from english_gonol.sentence_relations import construct as read_sentence
from mermaid_gonol import construct as read_flowchart
from mermaid_gonol.exporter import VIEWS, export_mermaid
from rust_gonol import construct as read_rust
from uchc_halving import closed_record, construct_sequence, construct_text

VERSION = "11.12.2"
BUNDLE_URL = f"https://cdn.jsdelivr.net/npm/mermaid@{VERSION}/dist/mermaid.min.js"
DIGEST = "d0830a6c05546e9edb8fe20a8f545f3e0dc7c4c3134d584bad9c13a99d7a71e0"

RENDER = """async ([i, source]) => {
    const {diagramType} = await mermaid.parse(source);
    const {db} = await mermaid.mermaidAPI.getDiagramFromText(source);
    const nodes = [...db.getVertices()].map(([id,v]) => [id, v.text]);
    const edges = db.getEdges().map(e => [e.start, e.end, e.text, e.type]);
    const {svg} = await mermaid.render("qualification" + i, source);
    const document = new DOMParser().parseFromString(svg, "image/svg+xml");
    if (document.querySelector("parsererror") || document.documentElement.localName !== "svg")
        throw Error("invalid rendered SVG");
    return {diagramType, nodes, edges, svgNodes: document.querySelectorAll("g.node").length};
}"""


def corpus(ucns_root):
    opts = {"ucns_source_root": ucns_root}
    word = construct_text("ëe", **opts)
    return {
        "ordinal": closed_record(construct_sequence((word, word), **opts), **opts),
        "punctuation": parse_punctuation("Let's eat, Grandma!"),
        "sentence": read_sentence("The gate between the fields is open."),
        "flowchart": read_flowchart(
            b'flowchart TD\nsubgraph G\nA["Source"] <--> B\nend\nA -->|uses| B\nA -->|uses| B',
            source_id="nested.mmd"),
        "rust": read_rust(
            b"fn f() -> u32 { let mut x: u32 = 1; { let x: u32 = x; } x=x.wrapping_add(2); x }",
            source_id="fixed.rs", bindings=True),
    }


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def check_behavior(rows):
    def endpoints(key):
        return [tuple(edge[:2]) for edge in rows[key]["edges"]]

    def named(key):
        row = rows[key]
        nodes = dict(row["nodes"])
        return {(nodes[a], rel, nodes[b]) for a, b, rel, _ in row["edges"]}

    expected_arrows = Counter({
        ("N_A", "N_B", "uses", "arrow_point"): 2,
        ("N_A", "N_B", "", "double_arrow_point"): 1,
    })
    require(Counter(map(tuple, rows["flowchart/relations"]["edges"])) == expected_arrows,
            "reciprocal direction or parallel edge multiplicity changed")
    require(("eat", "addressee", "Grandma") in named("punctuation/relations"),
            "comma lost the addressee relation")
    require({("gate", "state", "open"), ("gate", "between", "the fields"),
             ("gate", "own boundary", "Unresolved")} <= named("sentence/relations"),
            "gate state, location or unresolved boundary changed")
    require(endpoints("ordinal/occurrence") == [
        ("o_0_0", "o_0_1"), ("o_0_1", "o_1_0"), ("o_1_0", "o_1_1")],
        "repeated ordinal child lost an occurrence or changed its order")
    require(endpoints("rust/execution-order") == [("e0", "e1"), ("e1", "e2"), ("e2", "e3")],
            "Rust evaluation order changed")
    require(["t24", "t33", "reaching write", "arrow_point"] in rows["rust/dependencies"]["edges"],
            "Rust tail read lost its reaching write")


def main():
    import os
    from playwright.sync_api import sync_playwright

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--chromium", type=Path, required=True)
    parser.add_argument("--ucns-root", default=os.environ.get("UCHC_HALVING_UCNS_ROOT"))
    args = parser.parse_args()
    bundle = args.bundle.read_bytes()
    require(sha256(bundle).hexdigest() == DIGEST, f"expected Mermaid {VERSION} from {BUNDLE_URL}")
    rows = {}
    with sync_playwright() as engine:
        browser = engine.chromium.launch(executable_path=str(args.chromium.resolve()))
        version = browser.version
        page = browser.new_page()
        page.set_content("<main></main>")
        page.add_script_tag(content=bundle.decode("utf-8"))
        page.evaluate("mermaid.initialize({startOnLoad: false, securityLevel: 'strict'})")
        for name, record in corpus(args.ucns_root).items():
            for view in VIEWS[record["profile"]]:
                key = f"{name}/{view}"
                row = page.evaluate(RENDER, [len(rows), export_mermaid(record, view)])
                require(row["diagramType"] == "flowchart-v2" and
                        row["svgNodes"] == len(row["nodes"]) > 0,
                        f"{key} failed to render its declared vertices")
                rows[key] = row
        browser.close()
    check_behavior(rows)
    print(json.dumps({
        "mermaid": VERSION, "bundle_sha256": DIGEST, "chromium": version,
        "views": sorted(rows), "svg_nodes": sum(r["svgNodes"] for r in rows.values()),
        "edges": sum(len(r["edges"]) for r in rows.values()),
    }, sort_keys=True))


if __name__ == "__main__":
    main()
