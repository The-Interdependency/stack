# case.bin examination report

Input: `case.bin`, 17,745,236 bytes. SHA-256 `8edbc1d02f112a69c1b63c0e968e313e9f8bff97a81c27bfe68274b7653861fd`. Verified with `sha256sum case.bin`.
Side note: `op/case.00` (8,388,600 B) and `op/case.01` (9,356,636 B) were already in this folder. Joined together they reproduce case.bin exactly (`cat op/case.00 op/case.01 | sha256sum` gives the same hash). They hold nothing extra and were not used.

All scripts are in `work/`. Run them from `work/` in this order: `python3 decode.py ../case.bin`, `python3 encode.py`, `python3 verify.py`, `sh fetch_refs.sh`, `python3 compare.py`.

Confidence tiers used below:
- **OBS**: observed fact.
- **VER**: verified by a checksum or a self-consistency check.
- **HYP**: hypothesis.

## 1. Result

**Recovered message** (`work/recovered_message.txt`, 79 bytes, ASCII, no trailing newline):

```
nothing, not all the armies of the world, can stop an idea whose time has come.
```
SHA-256 `1bb92e9bf7f2533801361e647f91f9ca947963325cdf106b5445036e99697807`

It sits inside a fake "book" that was inserted into a Project Gutenberg KJV Bible text. The full inserted block is saved as `work/recovered_insertion_block.txt` (102 B, SHA-256 `8ad49620f54ee0189ec69914dbcd89100b9c65da8253501ba79d3af896bfacac`):
`"Enoch's Encrypt\r\n\r\n" + message + "\r\n\r\n"`

How the bytes were checked:
- (a) The container decoding is a bijection. Re-encoding the four decoded streams reproduces case.bin bit-for-bit, SHA-256 identical (VER).
- (b) All four decoded streams are format-valid end to end, including the last few bytes (VER, §4).
- (c) The Bible stream matches the public pg10.txt body byte for byte, except for 5 inserted lines. The message is one of them, so its bytes are set apart from the cover text by a full-text diff (VER against a public reference).

That this line is *the* message the setter meant is HYP (§5).

## 2. Container structure

| # | Finding | Evidence / command | Tier |
|---|---|---|---|
| 2.1 | Bytes 0..N-1 (N=17,745,236). No file magic at offset 0 (`file` says "data"). Entropy is 7.7–7.92 bits/byte in every 1 MiB window. | `file case.bin`; window entropy one-liner (see `work/planes_profile.py` for per-bit stats) | OBS |
| 2.2 | Bit statistics have period 8, and position k in an 8-byte frame mirrors position 63-k. This was the first clue that the bit planes are independent streams, with some running in reverse. | `work/bitcorr64.py`, `work/lagcorr.py` | OBS |
| 2.3 | Each bit plane, packed MSB-first, is a file fragment. Plane 7 starts `*** START OF THE PROJECT GUTENBERG EBOOK 10 ***`. Plane 5 starts with JPEG SOI `FFD8FFFE`. Plane 3 starts `#!/usr/bin/env python3\nPK\x03\x04` (a zipapp). Plane 1 starts `\0\0\0 ftypisom` (MP4). Planes 0, 2, 4, 6 hold the same four files' tails, bit-reversed (read from byte N-1 down to byte 0). Plane 0 ends `...Surely I come quickly.\r\nAmen.` read backwards. | `work/planes.py` then `file work/plane*_big.bin`; `head -c 600 work/plane7_big.bin` | OBS |
| 2.4 | **Decoding model.** Four streams: S0 Bible, S1 JPEG, S2 pip zipapp, S3 MP4. Each gets odd lane (7,5,3,1)[k] going forward over bytes 0..N-1, so S_k's first N bits are bit (7,5,3,1)[k] of every byte. Then a reverse phase runs over bytes N-1..0, with slots taken in lane order 0,2,4,6 within each byte. Slots are dealt **round-robin S0,S1,S2,S3 to the streams that still have bits left**. While all four are active, each stream simply owns its even lane (0,2,4,6)[k]. Stream lengths: S0 4,436,433; S1 4,436,268; S2 4,436,267; S3 4,436,268 bytes. These sum to N exactly, so 8 bits per byte times N bytes is a perfect permutation. | `work/decode.py` | VER (2.5, §4) |
| 2.5 | Round-trip: `encode.py` rebuilds case.bin from the 4 streams. Output SHA-256 = `8edbc1d0…61fd`, identical to the input. | `python3 encode.py` | VER |
| 2.6 | Where the round-robin matters. In byte order, S2 (zip) runs out at case byte 336. S1 and S3 run out at byte 330. S0 then takes all 4 even bits of bytes 329..0. A naive "one plane per stream" read gives anomalies at case bytes 328–335: JPEG ends `FF 90` with no EOI, the MP4 free box ends in 0x90, and the Bible reads `EveP so`. With round-robin those 24 bits split into exactly `6e`('n'), `d9`, `00`. The result is a JPEG ending `FFD9`, an all-zero MP4 padding box, and Bible text `Even so, come`. The 3-way interleave was found by brute-forcing lane orders: only order (0,2,4,6) works. | inline test reproduced by `decode.py` + `verify.py` | VER |

The stream lengths come from the formats themselves, not from guessing:
- **Zip:** the EOCD ends at 4,436,267 and the comment length is 0.
- **MP4:** the top-level boxes sum to 4,436,268.
- **JPEG:** the EOI lands at the end once 4,436,268 bytes are used.
- **Bible:** the remainder. It ends exactly at bit 0 of case byte 0 with `*** END OF THE PROJECT GUTENBERG EBOOK 10 ***\r\n`.

## 3. Message location

- Bible stream S0, byte offset 214,176, length 79 (it occurs once). The containing block starts at S0 offset 214,157. Because S0's first N bits are plane 7, the message is **bit 7 of case.bin bytes 1,713,408 – 1,714,039** (MSB-first, 8 case bytes per message byte). OBS, using `decode.py`.
- It is placed between Genesis and Exodus as a new book titled "Enoch's Encrypt". A matching table-of-contents line `Enoch's Encrypt` was added at S0 offset 148.
- A second fake title, `Jesus jumping Jews!`, was added to the TOC (S0 offset 2,177) and as a body heading after Revelation 22:21 (S0 offset 4,436,361). It has **no body text**. OBS.

## 4. Verification of each stream

Run `python3 verify.py` and `python3 compare.py`.

| Stream | SHA-256 | Checks | Tier |
|---|---|---|---|
| S0 Bible text (`recovered_stream0_bible.txt`) | 912bcb77…d679 | Valid UTF-8. Body equals current Gutenberg pg10.txt (ref SHA-256 0204adae…83c0, fetched 2026-12-07) except exactly 5 inserted lines (`work/bible_vs_pg10.diff`). The start/end markers use the older short form "EBOOK 10", and the license is stripped. | VER (diff vs public ref) |
| S1 JPEG 3550×3702 (`recovered_stream1_image.jpg`) | 1ced02ab…39af | SOI…EOI; one EOI, at the very end; ffmpeg decodes with no errors. Content is Hubble "Pillars of Creation" (2014). The front holds a 28,014-byte COM segment of spaces only (padding). | VER (format) |
| S2 pip 26.2.2 zipapp (`recovered_stream2_pip.pyz`) | 099ceb16…e987 | All 453 member CRC-32s pass (`testzip()` gives None). Entries are contiguous with no gaps. EOCD ends at EOF. Every member is byte-identical to the official pip-26.2.2.pyz (ref SHA-256 e5ef64ef…352d), except `__main__.py`, which is the standard zipapp launcher stub. 78 members are stored uncompressed, which appears to be size padding. | VER (CRC + ref) |
| S3 MP4 H.264+AAC, 78.76 s, 480×270 (`recovered_stream3_video.mp4`) | 0de27155…a5bc | Boxes ftyp/moov/free/mdat/free sum to the file size. The 4,874 packets exactly tile mdat. The trailing 3,026-byte free box is all zeros (padding). ffmpeg full decode has no errors. Content is a U.S. Army Band performance. | VER (format) |

## 5. Hypotheses and unknowns

- **HYP:** the inserted line is the intended "message". Supporting points: it is the only content-bearing deviation from a public text, and it carries a planted title, "Enoch's Encrypt". The other three files are padded public media/software with no extra members, boxes or bytes.
- **HYP:** the title word "Encrypt" might mean the line is a key or a hint rather than the final message. I found no ciphertext anywhere to apply it to. Every bit of case.bin is accounted for by the four streams (2.5), and the streams contain no unexplained regions apart from the padding noted above.
- **Not examined / unknown:**
  - pixel-level or DCT steganography inside the JPEG.
  - frame- or audio-level steganography inside the MP4.
  - whether the stored/deflated pattern of the 78 uncompressed zip members encodes anything. It looks like size padding.
  - the meaning, if any, of the empty "Jesus jumping Jews!" book.
  - The JPEG and MP4 are re-encoded, so no byte-exact public original was found to diff against.
- The text has a lowercase start ("nothing,") and differs from Hugo's usual wording. It is reported exactly as recovered, not corrected.

## 6. Files

- `work/decode.py`, `work/encode.py`, `work/verify.py`, `work/compare.py`, `work/fetch_refs.sh`: reproduction scripts.
- `work/bitcorr64.py`, `lagcorr.py`, `planes.py`, `planes_profile.py`, `bitplanes.py`, `bm.py`, `pcmtest.py`, `mirror.py`, `extract.py`, `reconstruct.py`: exploratory analysis, including dead ends (PCM, LFSR, full-mirror tests).
- `work/recovered_message.txt`, `work/recovered_insertion_block.txt`, `work/recovered_stream*`, `work/SHA256SUMS.txt`.
