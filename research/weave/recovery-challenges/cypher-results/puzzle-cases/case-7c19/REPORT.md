# case.bin examination report

Subject: `/workspace/fresh-7c19/case.bin`, 17,745,071 bytes.
SHA-256 `b08f101a4903ab6d70e29363bab7d5a5e08b9dad20750ef3deaebcb5ce24ff3b`. Checked with `sha256sum case.bin`, and it matches the given value.
Date: 2026-12-07 (America/Los_Angeles). Scripts are in `work/`. Run Python scripts from `work/`; `work/venv/bin/python` has numpy, scipy and pillow.

Confidence tiers: **[F]** observed fact · **[V]** verified by a checksum, self-consistency check or external reference · **[H]** hypothesis.

## Bottom line
case.bin is a **bit-plane interleave of four ordinary files**. Each of the 8 bit positions in a byte forms one "plane": an N-bit stream with N = 17,745,071. Each file uses two planes in a serpentine pattern. It runs **forward through plane a** (byte 0 to byte N-1), then **backward through plane b = 7-a** (byte N-1 to byte 0). The bits are packed MSB-first. Each file gets 2N bits, which is 4,436,267 bytes plus 6 bits.

| pair (fwd → back) | recovered payload | SHA-256 of recovered file (4,436,267 B each) |
|---|---|---|
| bit7 → bit0 | KJV Bible, Project Gutenberg eBook #10 text (UTF-8, CRLF) | `ece37639ba5f6a4fe983c424ed449fb04cdda6bd3ea7cad93ed7f74e4d1455e8` |
| bit3 → bit4 | pip 26.2.2 zipapp (`#!/usr/bin/env python3` + ZIP) | `099ceb166352cacc6170f05e0467c3efd0065b415974f83766fe0cf6d04fe987` |
| bit1 → bit6 | MP4: H.264 480x270 + AAC 48 kHz stereo, 78.73 s (a U.S. Army band/chorus performance) | `131c470620133d877a1c401976c06b91a56b16c1d0fa455bb3143e77bbe5a811` |
| bit5 → bit2 | baseline JPEG, 3550x3702 (Hubble "Pillars of Creation" image) | `d2029f9c33fb329249d5dbdf4c8835fb416179c5e25a625242d0c608d69a3fc1` |

The recovered files are `work/recovered_bible.txt`, `work/recovered_pip.pyz`, `work/recovered_video.mp4` and `work/recovered_image.jpg`. Their hashes are also in `work/recovered.sha256`. Reproduce with `cd work && python decode.py`. **Do not execute recovered_pip.pyz.** It was treated as data only.

## Findings

### 1. No container format at the top level. [F]
- `file case.bin` returns `data`. No magic at offset 0: the first bytes are `30 30 ad 30 a1 24 ad 2c`.
- Entropy is 7.0 bits/byte in the first 256 KiB and about 7.6–7.95 after that (`python work/entropy.py 262144`). That is too low for ciphertext or compressed data and too high for plain text.
- The file is 17,745,071 bytes = 29 × 241 × 2539. That is 2,218,133 eight-byte units plus a 7-byte tail starting at offset 17,745,064.

### 2. Bit-level anomalies point to independent bit planes. [F]
- Byte histogram (`work/hist.py`): the 16 most common values are exactly the combinations of bits {1,2,5,6} with the other bits clear (0x00, 0x40, 0x04, 0x44, ...).
- Whole-file bit means are 0.439, 0.494, 0.499, 0.392, 0.412, 0.494, 0.499, 0.436 for bits 0..7.
- Per-bit means over 4 KiB windows (`python work/planes.py 4096 1200000`) change independently at different offsets. Examples:
  - bit6 is 0 for bytes 0–about 24,200.
  - bit5 has mean 0.125 for bytes 0–about 224,000, which is the bit pattern of ASCII spaces.
  - bit2 is ≈0.5 from the start.
- Autocorrelation (`work/autocorr.py`, `work/bitac.py`) shows a strong 8-byte (64-bit) period. Per-position statistics are in `work/mod8.py` and `work/bit64.py`. The 64-bit period was an early clue. **[H, resolved]** It comes from the text and binary content seen through a byte-wise bit transpose, not from a record structure.

### 3. Lane and plane decoding. [F], then [V]
- An 8×8 bit transpose (`work/transpose.py`, `work/lanes.py`) exposed the beginnings of the files:
  - lane1 starts `\0\0\0 ftypisom`
  - lane3 starts `#!/usr/bin/env python3\nPK\x03\x04`
  - lane5 starts `\xff\xd8\xff\xfe`
  - lane7 starts `*** START OF THE PROJECT GUTENBERG EBOOK 10 ***`
- Lanes 0, 2, 4 and 6 only made sense bit-reversed. `work/rev_align.py` shows the reversed plane 0 reading `u visitest the earth...`, and the reversed plane 4 reading `None,\n...` and ending `__main__.pyPK\x05\x06...`.
- Generalised model (`work/streams.py`, then `work/decode.py`): stream bit t comes from case.bin byte t, bit a, when t < N. Otherwise it comes from byte 2N-1-t, bit 7-a.
- **Self-consistency [V]:** the Bible text continues seamlessly across the plane switch. Stream bytes 2,218,125–2,218,140 read `rejoice.\r\n\r\n65:9 Thou visitest`, starting in plane 7 (case.bin bytes 17,745,000–17,745,070) and continuing in plane 0 read backwards from byte 17,745,070. The same holds for the "None," padding text in the pip stream.
- **Lossless round-trip [V]:** `python work/encode_check.py` rebuilds case.bin from the four recovered files plus their 6 leftover bits. The rebuilt SHA-256 matches `b08f101a…ff3b`, so every one of the file's 141,960,568 bits is accounted for by this model.

### 4. Exact locations (`python work/locate.py`). [F] mapping, [V] model
Stream offset k corresponds to stream bits 8k..8k+7, mapped as above. Selected locations:
- Bible START marker: case.bin bytes 0–375, bit7. END marker: bytes 6–373, bit0, read backwards.
- pip shebang: bytes 0–183, bit3. First `PK\x03\x04`: bytes 184–215, bit3. Central directory at stream 4,400,726: bytes 284,302–284,333, bit4. EOCD (stream 4,436,245–4,436,266): bytes 6–181, bit4.
- MP4: `ftyp` at bytes 0–255, bit1. `moov` (stream 32–43,309) at bytes 256–346,479, bit1. `mdat` (stream 43,318–4,433,241) runs from bytes 346,544–17,745,070 in bit1, then 24,206–17,745,070 in bit6. Trailing `free` box: bytes 6–24,205, bit6, and it is all zeros.
- JPEG: SOI and 28,014-byte COM of spaces at bytes 0–224,143, bit5. SOF0 at bytes 225,392–225,543. SOS at 229,000–229,111. The final 0xFF is at bytes 6–13, bit2.
- The 6 leftover bits per stream are bit b of case.bin bytes 5..0: 7→0 `010100`, 3→4 `001011`, 1→6 `000000`, 5→2 `100100`.
- These locations explain the anomalies in finding 2 [V]:
  - The bit6 zeros at the start are the MP4 free box.
  - The bit5 mean of 0.125 is the JPEG's COM spaces.
  - bit2 is random from the start because it holds the end of the JPEG's entropy-coded data.
  - bit4 has mean ≈0.3 in the first ≈290 KB because that is the ZIP central directory.

### 5. Payload integrity checks (`python work/verify_payloads.py`; reference files in `work/ref/`)
- **ZIP [V, CRC32]:** 453 members, and `zipfile.testzip()` reports every CRC32 as OK. EOCD at stream offset 4,436,245, with CD offset 4,400,726 and comment length 0. It ends exactly at the stream's last whole byte. Local headers are contiguous with no gaps.
- **ZIP vs public pip 26.2.2 zipapp [V, external]:** compared against `https://bootstrap.pypa.io/pip/zipapp/pip-26.2.2.pyz` (SHA-256 `e5ef64ef…352d`).
  - The member name sets are identical, and 452 of 453 members are byte-identical.
  - Only `__main__.py` differs. Ours is 65 bytes: `from pip._internal.cli.main import main\nraise SystemExit(main())\n`.
  - The archive was rebuilt: 76 members are stored uncompressed versus 1 in the official file, and the size is 4.44 MB versus 1.76 MB. No other hidden content was found in the members.
- **Bible vs Gutenberg [V, external]:** compared against `https://www.gutenberg.org/cache/epub/10/pg10.txt` (SHA-256 `0204adae…83c0`). The body text between the markers is identical except that the current edition has two extra blank lines before the END marker. The marker wording differs: ours says "EBOOK 10", the current edition says "EBOOK THE KING JAMES VERSION OF THE BIBLE". There is no Gutenberg licence header or footer. The text ends `…EBOOK 10 ***\r`, without a final `\n`.
- **MP4 [F]:** the box tree is consistent (`work/mp4boxes.py`), and `ffmpeg -xerror` decodes the whole file with no errors. The encoder tags are Lavf61.7.103 and Lavc61.19.101 libx264. The last box (`free`, at stream offset 4,433,242) declares 3,026 bytes, which would end at 4,436,268, one byte past the available 4,436,267. Its payload is all zeros. A contact sheet is in `work/frames/contact.png`.
- **JPEG [F]:** segments are listed by `work/jpegseg.py`. A 28,012-byte comment of spaces sits before the JFIF APP0 segment. The scan data runs to the end, the last byte is 0xFF, and the EOI byte 0xD9 is missing. PIL decodes it only in truncated-tolerant mode. A preview is in `work/jpeg_preview.png`.

### 6. Padding and capacity. [H]
Three payloads look like they were padded to 4,436,268 bytes:
- the MP4 free box declares an end at 4,436,268;
- the JPEG appears to be missing exactly its final 0xD9, with a front comment of spaces used as padding;
- the Bible appears to be missing exactly its final `\n`.

The carrier holds only 4,436,267 bytes plus 6 bits per pair, so the last byte was cut. The ZIP fits exactly.

The 6 leftover bits do **not** consistently match the first 6 bits of the presumed lost bytes. In MSB-first order, `\n` would give 000010 and 0xD9 would give 110110. LSB-first order matches the Bible (010100) but not the JPEG. So the leftover bits are unexplained: they may be filler or a coincidence.

### 7. Side observation. [F]
`/workspace/fresh-7c19/op/` holds `case.00` (8,388,600 B) and `case.01` (9,356,471 B). Their concatenation has the same SHA-256 as case.bin. They look like a transport split and were not otherwise used.

## Unknowns / not done
- How the encoding was meant to be read, and whether there is a separate "message" beyond these four files. Nothing beyond the four files was found.
- Not examined in depth: the audio track's spoken or sung content, steganography inside the JPEG or H.264/AAC streams (DCT or LSB methods), and whether the JPEG and MP4 match specific public originals byte for byte.
- Why the ZIP is 1 byte shorter than the others, and what the 24 leftover bits mean.
- The exact source edition of the Bible text with the "EBOOK 10" markers (likely an older pg10 release).
