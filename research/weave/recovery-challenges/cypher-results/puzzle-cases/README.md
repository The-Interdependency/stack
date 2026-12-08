# Puzzle cases 7c19 and f38b (published Dec 8, 2026)

Two new puzzle cases that Erin staged on Nov 24, 2026, each on its own branch:

| case | branch | commit | case.bin bytes | case.bin SHA-256 |
|---|---|---|---|---|
| 7c19 | `puzzles/case-7c19` | `006bac4` | 17,745,071 | `b08f101a4903ab6d70e29363bab7d5a5e08b9dad20750ef3deaebcb5ce24ff3b` |
| f38b | `puzzles/case-f38b` | `d11170d` | 17,745,236 | `8edbc1d02f112a69c1b63c0e968e313e9f8bff97a81c27bfe68274b7653861fd` |

Each case is stored as two transport pieces; `cat case.00 case.01 > case.bin` assembles it.
As each case README asks, each case went to a **clean solver** that received only `case.bin`
and the README task text, in a fresh context, working in its own folder. The reports below are
those solvers' reports, published unchanged.

## Results

**case-7c19** ([case-7c19/REPORT.md](case-7c19/REPORT.md)). case.bin is a four-file bit-plane weave.
Each byte carries one bit of each of four ordinary public files. Each file runs forward through one
bit position across the whole file, then backward through the mirror-image position (7 with 0,
3 with 4, 1 with 6, 5 with 2). The four files:
- the Project Gutenberg King James Bible text (eBook #10), pair 7→0;
- the pip 26.2.2 zipapp, pair 3→4 (452 of 453 members byte-identical to the official release; only
  `__main__.py` differs, and the archive was repacked; treated as data, never executed);
- a 78-second MP4 of a U.S. Army band/chorus performance, pair 1→6;
- Hubble's "Pillars of Creation" JPEG (3550x3702), pair 5→2.

Rebuilding case.bin from the four recovered files plus their leftover bits reproduces the case.bin
SHA-256 exactly. I found no planted text: its Bible matches pg10 apart from its markers. So 7c19 is
probably a control.

**case-f38b** ([case-f38b/REPORT.md](case-f38b/REPORT.md)). The same four-file weave (KJV Bible pg10,
pip 26.2.2, Hubble JPEG, Army band MP4), with one difference: in the reverse phase the even lanes are
dealt round-robin to the streams that still have bits left, so the four streams have slightly
different lengths. Rebuilding reproduces the case.bin SHA-256 exactly.
Recovered message ([case-f38b/work/recovered_message.txt](case-f38b/work/recovered_message.txt), 79 bytes, no trailing newline):

> nothing, not all the armies of the world, can stop an idea whose time has come.

SHA-256 `1bb92e9bf7f2533801361e647f91f9ca947963325cdf106b5445036e99697807`.
It is planted in the Bible stream as a fake book, "Enoch's Encrypt", between Genesis and Exodus
(full block: `work/recovered_insertion_block.txt`). A second fake book, "Jesus jumping Jews!", is in
the table of contents and after Revelation, with no body text. The diff against public pg10 is
`work/bible_vs_pg10.diff`.

## Evidence tier

For both cases, the **forward re-encode reproduces case.bin bit for bit** (the SHA-256 matches).
The Bible and pip streams were also compared with public references. **Matching the hidden original
is not possible to verify**, because the originals are not available to me. That the f38b line is the
message the setter intended is a hypothesis: it is the only content-bearing deviation from the public
Bible text.

## Open items

- 7c19: the meaning of the 6 leftover bits per stream (24 in total), and the cut-off final bytes
  (three streams look as if they were padded to 4,436,268 bytes and lost their last byte).
- Media-level steganography: nobody checked the JPEG pixels or DCT coefficients, or the MP4 frames or audio.

## Reproduce

Put the assembled `case.bin` at `case-7c19/case.bin` or `case-f38b/case.bin`, next to `work/`.
Scripts may need `python3` instead of `python`. The decoding and encoding scripts need numpy
(`pip install numpy`). `verify.py` also calls `ffmpeg`, and `compare.py` calls `diff`.
The recovered binaries (Bible, JPEG, MP4, pip .pyz) are not published here; the decode scripts regenerate them.

case-7c19, run from `case-7c19/work/`:
```sh
python3 decode.py ../case.bin          # writes the four recovered_* files; prints leftover bits and hashes
sha256sum -c recovered.sha256
python3 encode_check.py                # prints "rebuilt sha256 b08f101a...ff3b MATCH"
python3 locate.py                      # maps payload ranges to case.bin byte offsets and bit planes
python3 verify_payloads.py             # ZIP CRC check, JPEG/MP4/Bible end checks (refs optional, in ref/)
```

case-f38b, run from `case-f38b/work/`:
```sh
python3 decode.py ../case.bin          # writes recovered_stream0..3; prints sizes and hashes
python3 encode.py                      # prints "17745236 8edbc1d0...61fd"
python3 verify.py                      # format checks on the four streams (uses ffmpeg)
sh fetch_refs.sh && python3 compare.py # public pg10 and pip 26.2.2 references; prints the Bible diff
sha256sum -c SHA256SUMS.txt            # message and insertion-block hashes (the streams are regenerated)
# message = text between "Enoch's Encrypt\r\n\r\n" and the next "\r\n\r\n" in the Bible stream:
python3 -c "import sys; b=open('recovered_stream0_bible.txt','rb').read(); t=b\"Enoch's Encrypt\r\n\r\n\"; i=b.find(t,1000); sys.stdout.buffer.write(b[i+len(t):b.find(b'\r\n\r\n',i+len(t))])" | sha256sum   # -> 1bb92e9b...7807
```

Exploratory scripts (the rest of `work/*.py`) read `case.bin` from the current directory and write
their outputs under `work/`, so run them from the case folder, e.g. `python3 work/lanes.py`.
`abprof.py` and `planes.py` need window arguments (e.g. `python3 work/planes.py 4096 1200000`).
`case-7c19/work/split.py` fails with a shape error as written; it is kept as a record of an early dead end.

Pre-publication re-run (Dec 8, 2026, from a clean copy containing only the published files plus case.bin):
- 7c19: `decode.py` reproduced all four hashes in `recovered.sha256`; `encode_check.py` printed MATCH.
- f38b: `decode.py` reproduced all four stream hashes in `SHA256SUMS.txt`; `encode.py` printed the
  `8edbc1d0…61fd` hash; the message extracted from the Bible stream is byte-identical to
  `recovered_message.txt` (79 bytes, `1bb92e9b…7807`).
