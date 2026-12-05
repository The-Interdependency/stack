# Parsing written English punctuation

`english.punctuation/1` uses the English structural profile's original Unicode
scalar positions. Each reading binds a source occurrence to a definition and the
part of the sentence it governs. Word order, local verb patterns and delimiter
boundaries supply additional evidence for attachment.

| Source | What the parser recovers |
| --- | --- |
| Let’s eat Grandma! | *Grandma* is the object of *eat*. |
| Let’s eat, Grandma! | *Grandma* is the addressee. The object of *eat* is unspecified. |
| Call me Jo. | *Jo* names the person referred to by *me*. |
| Jo, call me. | *Jo* is the addressee and *me* is the object of *call*. |
| That, I should think, becomes obvious; don’t you? | The commas enclose a stance aside. The host resumes at *becomes*. The semicolon connects the question to the preceding clause. *Think* is a possible antecedent of the omitted verb. |

## Use and replay

From the Stack `research/english-gonol` directory, run

```sh
python -m english_gonol.punctuation "Let’s eat, Grandma!"
python -m english_gonol.punctuation --definitions
python -m english_gonol.punctuation --file passage.txt > reading.json
python -m english_gonol.punctuation --replay reading.json
```

The UCHC package exposes `uchc-punctuation` with the same arguments.
Python callers can use `parse_punctuation(text)` and
`replay_punctuation(record)` from `english_gonol.punctuation`.
Each record contains the input, its UTF-8 SHA-256, the definitions used, and
an ordered event list. `start` and `end` locate the mark or phrase. `scope`
locates its governed material. All positions are zero-based half-open Unicode
scalar offsets. Slice the original text as `text[start:end]`, including on
input with CRLF or combining characters. Read `closer` for a paired mark
and `host_segments` for the disjoint parts of an interrupted clause.
Replay reconstructs the record and rejects altered offsets, roles or definitions.

## Recognition limits

The catalogue gives each rule its English usage definition and reference.
Commas can mark direct address, a parenthetical, coordinated items or a
reporting expression. The recognized verb and phrase patterns determine which
role the parser can assign. Quotation marks bound words. Attribution additionally
requires a local reporting or inscription cue. Nested parentheses and brackets,
dashes, colons, semicolons, terminal marks and word-internal punctuation have
distinct rules. A null participant means its identity is unspecified. An
unresolved event preserves the mark and any recorded alternatives.

In `Jo or Mira said, “Go.”`, `reporting_subject` spans *Jo or Mira* and
`reporting` spans *said*. The individual speaker remains unknown. A semicolon
inside a recognized dash aside connects the two parts of that aside.

Pairing is paragraph-local. One wrapped line is permitted inside a quotation.
Unmarked dialogue, ambiguous speaker changes, other uses of the same marks,
and recovery of omitted content can require evidence beyond this profile.

## Qualification

`python -m pytest -q tests/test_punctuation.py` exercises role changes, scope,
exact offsets and tamper rejection. To reproduce the literary check, obtain
the two exact editions named in the qualifier and run

```sh
PYTHONPATH=. python tools/qualify_punctuation.py /path/to/75170-0.txt /path/to/faulkner-rose-emily.xml
```

The qualifier checks both file digests and reports against previously annotated
passages. For *The Sound and the Fury*, the April sample contains 18 speech spans.
The parser recovers all 12 marked spans, with an explicit speech cue in 6. In
June it recovers all 7 marked spans, with an explicit cue in 1. There are zero
extra marked spans across the 23 scored paragraphs. One additional June paragraph
has indeterminate boundaries. In *A Rose for Emily*, the qualifier checks writing
on a box and two interrupted dialogue turns. These figures apply to these
regression passages.
