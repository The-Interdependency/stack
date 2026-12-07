# ratios: loc_comments=106:11 imports_exports=7:5 calls_definitions=45:5
"""Qualify the English punctuation parser on two hash-pinned Faulkner editions.

Run with the novel and TEI paths, in that order. The module under test must be
importable. No corpus text is distributed here. The original paragraph-level
speech annotations predate this parser and are retrospective regression cases.
Source URLs and both SHA-256 digests are constants below.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from english_gonol.punctuation import construct_punctuation, parse_punctuation, replay_punctuation
from uchc_halving import replay_closed


NOVEL_URL = (
    "https://raw.githubusercontent.com/GITenberg/The-sound-and-the-fury_75170/"
    "1423c37c8a01ad2b602bce0a76087c80ae54de57/75170-0.txt"
)
STORY_URL = (
    "https://raw.githubusercontent.com/LiteratureInContext/LiC-data/"
    "8263da7911a16ab1f749812aa8559420e692d922/data/Faulkner/faulkner-rose-emily.xml"
)
NOVEL_SHA = "be3d1d03d14eab3ed7019f236aec8d0bdc9f2e97d4a3638626e9f20bdf59eb5d"
STORY_SHA = "bd909211c6b9f300700934697d1da5e012be8700812ed262c225f6a1cad2edc1"
WORD = re.compile(r"[A-Za-z]+(?:[’'][A-Za-z]+)*")

# One-based paragraphs. Zero-based half-open word intervals exclude reporting
# tags and narration. Some directly spoken passages have no opening or closing
# quote in this edition. Empty rows are observed narrative controls. None
# records the June paragraph whose exact speech boundaries are indeterminate.
APRIL = {
    2: ((0, 2),), 11: ((0, 6), (8, 22)), 12: ((0, 5), (7, 14)),
    13: ((0, 4),), 15: ((0, 3),), 20: ((0, 4), (7, 13)), 25: (),
    30: (), 34: ((0, 9),), 39: ((0, 5), (7, 24)), 52: ((0, 2),),
    62: ((3, 6), (8, 11), (18, 29), (29, 31), (33, 39)),
}
JUNE = {
    4: None, 6: ((22, 28),), 7: ((0, 4),), 8: ((5, 9),),
    9: ((0, 7), (17, 32)), 10: ((0, 8),), 11: (), 12: ((0, 4),),
    16: (), 20: (), 31: (), 34: (),
}
# Marked spans with a locally recoverable speech attribution, indexed by paragraph.
APRIL_CUED = {12: (0, 5), 13: (0, 4), 15: (0, 3), 20: (0, 4), 52: (0, 2), 62: (3, 6)}
JUNE_CUED = {10: (0, 8)}


def checked_input(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected bytes for {path}")
    return raw


def checked_events(text):
    record = parse_punctuation(text)
    if replay_punctuation(json.loads(json.dumps(record))) != record or record["source"] != text:
        raise ValueError("Punctuation readings or source diverged on replay")
    return record["events"]


def native_quotes(text):
    """Locate actual quote interiors on replay. No parser events supply these bounds."""
    options = {"ucns_source_root": os.environ.get("ENGLISH_PUNCTUATION_UCNS_ROOT")}
    record = construct_punctuation(text, **options)
    root = replay_closed(record["geometry"]["closed"], **options)
    if "".join(root.recover()) != text:
        raise ValueError("Source changed during native replay")
    quotes = set()
    cursor = 0
    def visit(node):
        nonlocal cursor
        left = cursor
        parts = node.participants
        if hasattr(parts[0], "interior"):
            for part in parts:
                visit(part.interior)
            if (len(parts) >= 2 and parts[0].interior.recover() == ("“",)
                    and parts[-1].interior.recover() == ("”",)):
                quotes.add((left + 1, cursor - 1))
        else:
            cursor += len(parts)
    visit(root)
    return quotes


def novel_result(raw, heading, annotation, cued):
    match, = re.finditer(r"(?m)^ *" + re.escape(heading) + r" *\r?$(?:\n\r?)+", raw)
    paragraphs = re.split(r"(?:\r?\n){2,}", raw[match.end():])
    result = {"speech_spans": 0, "native_quote_spans": 0, "quote_spans_matching": 0, "quote_spans_extra": 0,
              "explicit_speech_matching": 0, "explicit_speech_extra": 0,
              "unscorable_paragraphs": [], "scored_paragraphs": 0}
    for index, gold in annotation.items():
        source = paragraphs[index - 1]
        events = checked_events(source)
        if gold is None:
            result["unscorable_paragraphs"].append(index)
            continue
        result["scored_paragraphs"] += 1
        result["speech_spans"] += len(gold)
        tokens = list(WORD.finditer(source))
        for start, end in native_quotes(source):
            indices = [i for i, token in enumerate(tokens) if start <= token.start() and token.end() <= end]
            if not indices or (indices[0], indices[-1] + 1) not in gold:
                raise ValueError(f"Native quote outside annotation in {heading}, paragraph {index}")
            result["native_quote_spans"] += 1
        attributed = set()
        for event in events:
            if event["rule"] != "quote.span":
                continue
            start, end = event["scope"]
            inside = [i for i, token in enumerate(tokens)
                      if start <= token.start() and token.end() <= end]
            span = (inside[0], inside[-1] + 1) if inside else ()
            correct = span in gold
            result["quote_spans_matching" if correct else "quote_spans_extra"] += 1
            if event["medium"] == "speech":
                attributed.add(span)
                result["explicit_speech_matching" if correct else "explicit_speech_extra"] += 1
        if index in cued and cued[index] not in attributed:
            raise ValueError(f"Missing cued speech in {heading}, paragraph {index}, words {cued[index]}")
        ablated = source.replace("“", "").replace("”", "")
        if WORD.findall(ablated) != WORD.findall(source):
            raise ValueError(f"Word drift in quote removal for paragraph {index}")
        if native_quotes(ablated) or any(e["rule"] == "quote.span" for e in checked_events(ablated)):
            raise ValueError(f"Unexpected quote after removing double quotes in paragraph {index}")
    return result


def story_result(raw):
    body = ET.fromstring(raw).find(".//{*}body")
    paragraphs = [" ".join("".join(p.itertext()).split()) for p in body.findall(".//{*}p")]
    inscription, = [e for e in checked_events(paragraphs[41]) if e["rule"] == "quote.span"]
    if inscription["medium"] != "inscription" or inscription["speaker"] is not None:
        raise ValueError("The writing on the box acquired a speaker or lost its medium")
    exchange = "\n\n".join(paragraphs[10:13])
    events = checked_events(exchange)
    interruptions = [e for e in events if e["rule"] == "dash.interruption"]
    if len(interruptions) != 2 or any(e["rule"] == "dash.aside" for e in events):
        raise ValueError("The terminal dashes must interrupt two different quoted turns")
    return {"inscription": inscription["medium"], "interruptions": len(interruptions)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("novel", type=Path, help=NOVEL_URL)
    parser.add_argument("story", type=Path, help=STORY_URL)
    args = parser.parse_args()
    novel = checked_input(args.novel, NOVEL_SHA).decode("utf-8")
    april = novel_result(novel, "APRIL SEVENTH, 1928", APRIL, APRIL_CUED)
    june = novel_result(novel, "JUNE SECOND, 1910", JUNE, JUNE_CUED)
    for result, expected in [(april, 12), (june, 7)]:
        if result["native_quote_spans"] != expected:
            raise ValueError(f"Native grouping lost marked speech: {result}")
        if result["quote_spans_matching"] != expected or result["quote_spans_extra"]:
            raise ValueError(f"Unexpected exact quote boundaries: {result}")
        if result["explicit_speech_extra"]:
            raise ValueError(f"An explicit speech reading contravenes the labels: {result}")
    story = story_result(checked_input(args.story, STORY_SHA))
    print(json.dumps({"April": april, "June": june, "Emily": story}, indent=2))


if __name__ == "__main__":
    main()
# ratios: loc_comments=106:11 imports_exports=7:5 calls_definitions=45:5
