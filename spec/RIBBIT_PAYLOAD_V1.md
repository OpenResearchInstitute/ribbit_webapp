# Ribbit Payload v1 — Specification

Draft 5 · 2026-12-03 · Open Research Institute (ORI)
Status: implemented in the Ribbit web app 1.0, which sends and receives Payload v1 over the ROBUSTO modem. Type numbers marked **provisional** are not formally reserved with Rattlechan (section 15).

## 1. Purpose

This document defines what goes inside a Ribbit transmission: the bytes the modem carries, not the modem itself. It replaces the plain-text header that Ribbit used before 1.0 (`name|stationID|grid|phone&=message`) and the earlier "compact header" plan.

Ribbit Payload v1 is built on the **Rattlechan v0 record format** by Ahmet Inan ([aicodix/rattlechan](https://github.com/aicodix/rattlechan), SPEC.md dated 2026-11-17, read at commit 41a79f9). Ribbit uses a small subset of Rattlechan's records and adds four record types of its own. The goals:

- Robust parsing: every field carries its type and size, so no character in a message can break the format.
- Room to grow: new fields can be added without breaking older apps.
- Compatibility with Ahmet's work: Ribbit and Rattlechan share a modem and a message format.
- Message numbers and "heard by" receipts, so a sender can learn which stations received a message.

## 2. Layers

| Layer | Ribbit before 1.0 | Ribbit 1.0 |
|---|---|---|
| Modem | Ribbit modem: fixed 256-byte payload, polar error correction with a 32-bit cyclic redundancy check (CRC) | ROBUSTO (section 3) |
| Payload | plain text with `\|` and `&=` separators | Rattlechan records (this document) |
| User interface | chat screen and settings | chat screen and settings, small changes (section 13) |

Keeping the payload separate from the modem is what let Ribbit move to ROBUSTO without changing its message format.

## 3. The modem: ROBUSTO

ROBUSTO is an OFDM (orthogonal frequency-division multiplexing) modem by Ahmet Inan ([aicodix/robusto](https://github.com/aicodix/robusto), 0BSD license): 320 tones 7.5 Hz apart, centered at 1500 Hz, at 44,100 or 48,000 samples per second. Its air interface is frozen: frames sent today decode with every later decoder. The parts that matter to this document:

- **The preamble carries the station ID**: up to 9 characters in 6 bytes of base-40, encoded exactly as section 6 describes, with a 16-bit CRC.
- **The payload is 8 to 61,440 bytes.** The sender chooses a mode (modulation and code rate); each mode carries a fixed number of bytes. ROBUSTO pads a shorter payload with zeros up to the mode's size, and zero padding is how a Rattlechan payload ends.
- **The receiver gets the station ID and the padded payload** of each frame that passes its CRC.

Ribbit ships ROBUSTO's WebAssembly modules and the audio code of Rattlechan unchanged, apart from one import line ([modem/README.md](../modem/README.md)).

## 4. Frame layout and sending

A Ribbit payload is a stream of Rattlechan records at the top level, with no From-Call, since the preamble already carries the station ID:

```
Msg-Num(number)          always
Text(message)            always (UTF-8 in v1)
Grid(locator)            optional
Phone(digits)            optional
Heard(entries...)        optional, only in the mode's spare room
00 00 00 ...             zero padding added by ROBUSTO
```

Ribbit senders write the records in the order shown, so the same message always produces the same bytes.

**Sizes.** Msg-Num is 3 bytes and the Text record's type and length 2: 5 bytes before the message text. Ribbit caps a message (everything but Heard) at **256 bytes**, so the text can be up to **251 bytes**. A grid square takes 5 more bytes; a phone number 2 more plus its digits.

**Sending takes two steps:**

1. Encode the message without Heard, and let ROBUSTO pick the most robust mode that carries that many bytes within **3 seconds**.
2. Encode again with Heard entries, filling only the room that mode already has (its capacity, less the message, less 2 bytes for the Heard record's type and length).

Receipts therefore never make a transmission longer or less robust. Measured with ROBUSTO's own encoder in the web app 1.0:

| Message size | Mode | Airtime | Mode capacity | Signal-to-noise ratio for 50% of frames |
|---|---|---|---|---|
| up to 48 bytes | QPSK, rate 3/16 | 1.09 s | 48 bytes | 1.0 dB |
| up to 96 bytes | QPSK, rate 3/16 | 1.64 s | 96 bytes | 1.0 dB |
| up to 192 bytes | QPSK, rate 3/16 | 2.73 s | 192 bytes | 1.0 dB |
| up to 256 bytes | QPSK, rate 4/16 | 2.73 s | 256 bytes | 1.9 dB |

The signal-to-noise figures are from the threshold table in Rattlechan's `sender.js` (Ahmet's measurements, noise in 2500 Hz), not from Ribbit's own testing. The old Ribbit modem took 2.05 s for every message. QPSK is quadrature phase-shift keying.

Each frame starts with one symbol (0.14 s) of leading noise, as in Rattlechan. Ribbit plays frames 2.5 dB below ROBUSTO's full scale, which gives the same average level as the old Ribbit modem, so radio interfaces set up for earlier versions need no change.

All multi-byte integers are little-endian, as in Rattlechan.

## 5. Record types

### From Rattlechan v0 (unchanged)

| Type | Name | Ribbit sends | Ribbit receives |
|---|---|---|---|
| 0x00 | End of payload | (ROBUSTO's zero padding) | yes |
| 0x01 | From-Call: station ID, 6 bytes base-40 | never (the preamble carries it) | yes: it names the station instead of the preamble |
| 0x02 | From-Name: Text record | never | shows it if present |
| 0x22 | Bundle | never | yes |
| 0x40 | Text-UTF-8 | always | yes |
| 0x41–0x43 | Text-GB18030, Text-Table, Text-SCSU | not in v1 | section 8 |
| 0xA8 | Position: latitude, longitude, fix time (12 bytes) | not in v1 | shown as a 6-character grid square |
| others | Signed, Topic, Reply, addressing, media, sensors, fragments, requests | not in v1 | section 12 |

### Ribbit additions (provisional type numbers)

| Type | Name | Size | Range it uses in Rattlechan's type space |
|---|---|---|---|
| 0x8B | Msg-Num | 2 bytes, fixed | fixed-size optional, 2-byte block (0x88–0x8F) |
| 0x93 | Grid | 4 bytes, fixed | fixed-size optional, 4-byte block (0x90–0x97) |
| 0xC0 | Heard | variable, multiple of 8, at most 248 | optional with length (0xC0–0xEF) |
| 0xC1 | Phone | variable, 1–16 | optional with length (0xC0–0xEF) |

All four are in Rattlechan's optional ranges, so a Rattlechan client that doesn't know them skips them and still shows the message.

## 6. Station ID

Carried in ROBUSTO's preamble, and in From-Call and Heard records, all encoded the same way: up to 9 characters, read as one base-40 number with the first character as the most significant digit, stored as a 48-bit little-endian integer in 6 bytes. Digit values: 0 space, 1 unused, 2 `-`, 3 `/`, 4–13 `0`–`9`, 14–39 `A`–`Z`. Lowercase letters encode as uppercase.

**Ribbit restricts the characters** to `A`–`Z`, `0`–`9`, `-` and `/`. Those are the characters both Rattlechan and Opulent Voice can carry, so any Ribbit Station ID also works on the other two systems. Spaces and `.` are not allowed. SSIDs (`DL1ABC-7`) and portable suffixes (`W5NYV/P`) fit.

**Not the same bytes as Opulent Voice.** Opulent Voice also packs a station ID into 6 bytes of base-40, but with a different digit table (A=1…Z=26, 0–9 = 27–36, `-` 37, `/` 38, `.` 39), the first character as the *least* significant digit, and big-endian byte order. A gateway between the two must decode the ID to text and re-encode it; it can't copy the 6 bytes. See the test vectors in section 14.

## 7. Message number (Msg-Num, 0x8B, provisional)

A u16, little-endian. Each station keeps one counter, starts it at a random value when the app is first set up, and adds 1 (wrapping from 65535 to 0) for each new message. Station ID plus message number is the **message reference**.

The random starting point keeps a reinstalled app from reusing the numbers its earlier copy sent recently.

Rattlechan's own post IDs are 32-byte hashes that exist only for signed posts; with the 96-byte signature they cost far more than a short chat message. Msg-Num gives Ribbit an ID it can afford.

## 8. Text (0x40–0x4F)

Senders use **Text-UTF-8 (0x40)** in v1, one Text record per message. The text is at most 251 bytes (section 4); the app's character counter counts bytes.

Receivers also decode the other Rattlechan text types, so a later Ribbit version or another client can send them:

- Text-GB18030 (0x41) and Text-Table (0x42): browsers decode these with `TextDecoder`, using the table in Rattlechan's SPEC.md. The web app 1.0 does.
- Text-SCSU (0x43): the Standard Compression Scheme for Unicode (Unicode Technical Standard #6). About one byte per character for alphabetic scripts and two for Chinese, Japanese and Korean, where UTF-8 takes two to three. Browsers don't decode it; the web app 1.0 shows a placeholder until it has a decoder.

A sender that adopts SCSU later picks whichever encoding is smaller, as Rattlechan does.

## 9. Grid square (Grid, 0x93, provisional)

A Maidenhead locator of 4, 6 or 8 characters as one u32, little-endian. Letters are case-insensitive.

```
index4 = ((field_lon × 18 + field_lat) × 10 + square_lon) × 10 + square_lat
index6 = (index4 × 24 + subsquare_lon) × 24 + subsquare_lat
index8 = (index6 × 10 + extended_lon) × 10 + extended_lat

value  = index4                       for 4 characters (0 to 32,399)
         32,400 + index6              for 6 characters (32,400 to 18,694,799)
         18,694,800 + index8          for 8 characters (18,694,800 to 1,884,934,799)
```

Fields are `A`–`R` (0–17), squares `0`–`9`, subsquares `a`–`x` (0–23), extended squares `0`–`9`. Longitude comes before latitude at each level, as in the locator itself. A value of 1,884,934,800 or more is malformed. Receivers show 6- and 8-character locators with the subsquare in lowercase (`DM12jw`).

Ribbit sends a grid square rather than Rattlechan's 12-byte Position on purpose: a grid square is coarse, and the user chooses its precision. Receivers show a Position as a 6-character grid square.

## 10. Phone (Phone, 0xC1, provisional; optional)

ASCII digits, 1 to 15 (the international E.164 limit), with an optional leading `+`; spaces and dashes are dropped. Sent only if the user entered a number; never sent blank. Labelled in settings as visible to anyone listening.

## 11. Heard: "heard by" receipts (Heard, 0xC0, provisional)

A list of message references, 8 bytes each: station ID (6 bytes, encoded as in section 6) then message number (2 bytes). The record length must be a multiple of 8, and Ribbit keeps it at 248 bytes or less (31 entries) so its length fits in one byte.

**Sending.**

- A station remembers each message it decodes: station ID, message number and time.
- When the user sends a message, the app adds Heard entries, newest first, in the room the chosen mode has spare (section 4). They never shorten the user's text or lengthen the transmission.
- Include messages heard in the last 30 minutes, each in at most 3 of the station's own transmissions, since any one frame can be lost. Never list the station's own messages. These are starting values, to be tuned on the air.
- **In v1 Heard never causes a transmission.** Receipts ride only on messages a person chose to send. Automatic acknowledgements (like the auto-response window in Pierre W4CKX's earlier design) are left for a later version, after collision behaviour and control-operator questions are worked through.

**Receiving.** When a decoded Heard record lists one of this station's own message references, the app adds the sending station to that message's "Heard by" line. A repeat of a message that's already shown still counts for its receipts.

The ROBUSTO decoder reports each frame's signal-to-noise ratio (SNR). If receipts carry it later, it goes in a separate record type rather than a new field in Heard, following Rattlechan's rule that a type with optional fields becomes separate types.

This design comes from Pierre W4CKX's earlier proposal to broadcast acknowledgements in a frame's unused bytes, which also builds up, over time, a picture of which stations can hear which.

## 12. Receiving rules

1. **The station** is named by a From-Call record if the payload has one (another client may send it), otherwise by ROBUSTO's preamble.
2. **Parsing** follows Rattlechan v0's rules for the records Ribbit knows: malformed data (a record running past the payload, a zero byte inside a Bundle, invalid text, an invalid station ID, an out-of-range grid square or position, a Heard length that isn't a multiple of 8) drops the whole frame. Unknown optional records are skipped by their length, or by their block's size in 0x80–0xBF. A zero byte at the top level ends the payload.
3. **Rattlechan records Ribbit v1 doesn't display** (Signed, Keyed, Topic, Reply, Fragment, requests, revocations, the To-Call, To-Name, To-Group-Name, To-Key and To-Group-Key addressing prefixes, and must-understand types 0xF0–0xFE) are valid, not corrupt. The app shows a short notice: "Received a message from another system that Ribbit can't display yet."
4. **Duplicates.** A message whose reference was already received in the last hour is shown once. A station's own messages are marked as received when sent, so its own frame coming back through the microphone isn't shown twice.
5. **Display.** Sender: the Station ID (and From-Name, if another client sent one). Then the text, grid square (or Position as a grid square) and phone number if present.

## 13. Changes to the app's interface

- **Settings:** no Name field. Station ID accepts only `A`–`Z`, `0`–`9`, `-` and `/`, up to 9 characters, and says so as the user types. Phone stays optional and is sent only when filled in.
- **Character counter:** 251 bytes, less 5 for a grid square and the phone number's size.
- **Chat:** under each of the user's own messages sent in this session, a "Heard by W6ORI, AB3E" line appears as receipts arrive. The wording is "heard by", not "delivered": no receipt doesn't mean nobody heard it, only that no one who heard it has transmitted since. In 1.0 the line isn't kept when the app is reloaded.
- **Colors:** each station's messages have a color worked out from the first three characters of its Station ID; a shorter ID uses the characters it has.

## 14. Versions and transition

| Web app version | Modem | Sends | Receives |
|---|---|---|---|
| up to 0.1 | Ribbit modem | plain text | plain text |
| 0.9.0, 0.9.1 | Ribbit modem | plain text | plain text and Payload v1 |
| 1.0 | ROBUSTO | Payload v1 | Payload v1 |

Versions before 1.0 and version 1.0 can't hear each other: the modems differ. ORI decided on 2026-12-03 to switch in one step rather than through a period of listening with both modems, since few people use the app between updates, and since 0.9.1 a refresh brings in a new version. The web app's version number, shown at the top of the screen, tells at a glance which modem and format a copy uses.

This specification targets the Ribbit web app first. The Ribbit Android app ([Ribbit_Android](https://github.com/OpenResearchInstitute/Ribbit_Android)) will be updated later.

### Test vectors

Produced by the reference implementation (`ribbit_payload.py`, 12 tests passing). The station ID and grid values were also checked by hand. The web app 1.0's payloads match the reference byte for byte in its end-to-end tests.

| Item | Bytes (hex) |
|---|---|
| Station ID `W5NYV`, ROBUSTO preamble / Rattlechan | `d3 b8 87 05 00 00` |
| Station ID `W5NYV`, Opulent Voice (for comparison) | `00 00 03 74 26 97` |
| Grid `DM12` (value 6,612) | `d4 19 00 00` |
| Grid `DM12jw` (value 3,841,150) | `7e 9c 3a 00` |
| Grid `DM12jw45` (value 399,569,845) | `b5 f3 d0 17` |

Example: message number 513, text "Hello from Ribbit", grid `DM12jw`, having heard message 7 from `W6ORI`, in a mode with room to spare. The station ID `W5NYV` travels in the preamble. 37 bytes, before ROBUSTO's zero padding:

```
8b 01 02                                 Msg-Num 513
40 11 48 65 6c 6c 6f 20 66 72 6f 6d      Text-UTF-8, 17 bytes: "Hello from Ribbit"
      20 52 69 62 62 69 74
93 7e 9c 3a 00                           Grid DM12jw
c0 08 ee b7 88 05 00 00 07 00            Heard, 8 bytes: W6ORI message 7
```

## 15. Decisions and open questions

**Decided:**

- 2026-12-02: no name field; phone number kept as an optional record, sent only when filled in; base-40 station IDs as Rattlechan defines them; the web app first, the Android app later.
- 2026-12-03: Ribbit moves to ROBUSTO, with Ahmet Inan's encouragement; the station ID travels in the preamble only; one switch-over, at 1.0.

**Open:**

1. **Type numbers.** ORI asked Ahmet to reserve 0x8B, 0x93, 0xC0 and 0xC1, or a small block for Ribbit. Ribbit uses them as listed here; they're not formally reserved in Rattlechan's spec.
2. **Receipt timing.** The 30-minute window, the 3-transmission repeat and the one-hour duplicate window are starting values for on-air testing.
3. **Radio settings.** Output level and leading noise for VOX keying are fixed in 1.0. Rattlechan has per-device settings for both; Ribbit may need them too.
4. **Listen before talk.** ROBUSTO measures the channel for this, and Rattlechan uses it; its thresholds need recordings from real radios.
5. **How Rattlechan shows Ribbit messages.** Rattlechan shows only signed posts on its boards and logs unsigned messages, so Ribbit messages appear in its log.
6. **SCSU decoder.** Check the license of Ahmet's SCSU module ([xdsopl/scsu](https://github.com/xdsopl/scsu)) before bundling it. Not yet checked.
7. **Spec drift.** Rattlechan v0 is a draft and still changing. This document is pinned to SPEC.md at commit 41a79f9. ROBUSTO's air interface is frozen.

## 16. References

- ROBUSTO modem, Ahmet Inan: [aicodix/robusto](https://github.com/aicodix/robusto)
- Rattlechan v0 draft spec, Ahmet Inan: [aicodix/rattlechan SPEC.md](https://github.com/aicodix/rattlechan/blob/main/SPEC.md)
- Ribbit web app: [OpenResearchInstitute/ribbit_webapp](https://github.com/OpenResearchInstitute/ribbit_webapp)
- Opulent Voice base-40 encoder: `Base40Encoder` in [opv-cxx-demod src/opv-mod.cpp](https://github.com/OpenResearchInstitute/opv-cxx-demod/blob/main/src/opv-mod.cpp)
- Pierre W4CKX, Ribbit offline message routing design notes (unpublished, shared with ORI)
- Reference implementation and tests: `ribbit_payload.py`, `test_ribbit_payload.py`
