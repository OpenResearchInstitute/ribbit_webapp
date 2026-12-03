# Ribbit Payload v1 — Draft Specification

Draft 4 · 2026-12-02 · Open Research Institute (ORI)
Status: proposal for discussion. Web app 0.9.0 reads Payload v1; sending it comes in 1.0.0. Type numbers marked **provisional** are not yet reserved with Rattlechan.

## 1. Purpose

This document defines what goes inside a Ribbit transmission: the bytes the Ribbit modem carries, not the modem itself. It replaces the current plain-text header (`name|stationID|grid|phone&=message`) and the earlier "compact header" plan.

Ribbit Payload v1 is built on the **Rattlechan v0 record format** by Ahmet Inan ([aicodix/rattlechan](https://github.com/aicodix/rattlechan), SPEC.md dated 2026-11-17, read at commit 41a79f9). Ribbit uses a small subset of Rattlechan's records and adds four record types of its own. The goals:

- Robust parsing: every field carries its type and size, so no character in a message can break the format.
- Room to grow: new fields can be added without breaking older apps.
- Compatibility with Ahmet's work, so Ribbit and Rattlechan can exchange messages through a gateway station today, and Ribbit can move to a newer modem (such as ROBUSTO) later without changing its payload.
- Message numbers and "heard by" receipts, so a sender can learn which stations received a message.

## 2. Layers

| Layer | Ribbit today | Ribbit v1 |
|---|---|---|
| Modem | Ribbit modem: fixed 256-byte payload, polar error correction with a 32-bit cyclic redundancy check (CRC) | unchanged |
| Payload | plain text with `|` and `&=` separators | Rattlechan records (this document) |
| User interface | chat screen and settings | chat screen and settings, small changes (section 13) |

The modem delivers exactly 256 bytes or nothing, so every Ribbit transmission takes the same airtime however much text it holds. Ribbit v1 therefore aims at structure and extensibility, not shorter transmissions, and uses space the message leaves free for receipts.

## 3. Domain model

| Entity | What it is | How it appears on the air |
|---|---|---|
| **Station** | An operator and their radio, identified by a Station ID: a callsign, a tactical ID or another station ID | From-Call record (6 bytes) |
| **Message** | One line of text a station sends, with optional location and phone number | A Bundle of records under one From-Call |
| **Message reference** | Station ID plus message number: names one message from one station | 8 bytes (6 + 2) |
| **Reception** | Station B decoded message M from station A | An entry in station B's later Heard record |

There is no name field. A Station ID is the only identity Ribbit sends, and like Rattlechan, Ribbit treats it as a label: callsigns get reassigned and tactical IDs change hands.

## 4. Frame layout

A Ribbit v1 payload is a Rattlechan payload: a stream of records, then zero bytes up to the end of the 256-byte frame. Zero padding parses as the end of the payload.

```
From-Call(station ID)
Bundle[
    Msg-Num(number)          always
    Text(message)            always (UTF-8 in v1)
    Grid(locator)            optional
    Phone(digits)            optional
    Heard(entries...)        optional, fills leftover space
]
00 00 00 ...                 zero padding to 256 bytes
```

The From-Call prefix applies to the Bundle, and through it to every record inside. Ribbit senders write the records inside the Bundle in the order shown, so the same message always produces the same bytes.

**Sizes.** From-Call is 7 bytes, the Bundle's type and length 2, Msg-Num 3 and the Text record's type and length 2: 14 bytes before the message text. With no optional records the text can be up to **242 bytes**. A grid square takes 5 more bytes; a phone number 2 more plus its digits.

All multi-byte integers are little-endian, as in Rattlechan.

## 5. Record types

### From Rattlechan v0 (unchanged)

| Type | Name | Ribbit sends | Ribbit receives |
|---|---|---|---|
| 0x00 | End of payload | yes (as padding) | yes |
| 0x01 | From-Call: station ID, 6 bytes base-40 | always | yes |
| 0x02 | From-Name: Text record | **never** | shows it if present |
| 0x22 | Bundle | always | yes |
| 0x40 | Text-UTF-8 | always | yes |
| 0x41–0x43 | Text-GB18030, Text-Table, Text-SCSU | not in v1 | should decode (section 8) |
| 0xA8 | Position: latitude, longitude, fix time (12 bytes) | not in v1 | shows it if present |
| others | Signed, Topic, Reply, addressing, media, sensors, fragments, requests | not in v1 | section 12 |

### Ribbit additions (provisional type numbers)

| Type | Name | Size | Range it uses in Rattlechan's type space |
|---|---|---|---|
| 0x8B | Msg-Num | 2 bytes, fixed | fixed-size optional, 2-byte block (0x88–0x8F) |
| 0x93 | Grid | 4 bytes, fixed | fixed-size optional, 4-byte block (0x90–0x97) |
| 0xC0 | Heard | variable, multiple of 8 | optional with length (0xC0–0xEF) |
| 0xC1 | Phone | variable, 1–16 | optional with length (0xC0–0xEF) |

All four are in Rattlechan's optional ranges, so a Rattlechan client that doesn't know them skips them and still shows the message. They need reserving with Rattlechan so neither project reuses the numbers (section 15).

## 6. Station ID (From-Call, 0x01)

Encoded exactly as Rattlechan specifies: up to 9 characters, read as one base-40 number with the first character as the most significant digit, stored as a 48-bit little-endian integer in 6 bytes. Digit values: 0 space, 1 unused, 2 `-`, 3 `/`, 4–13 `0`–`9`, 14–39 `A`–`Z`. Lowercase letters encode as uppercase.

**Ribbit restricts the characters** to `A`–`Z`, `0`–`9`, `-` and `/`. Those are the characters both Rattlechan and Opulent Voice can carry, so any Ribbit Station ID also works on the other two systems. Spaces and `.` are not allowed. SSIDs (`DL1ABC-7`) and portable suffixes (`W5NYV/P`) fit.

**Not the same bytes as Opulent Voice.** Opulent Voice also packs a station ID into 6 bytes of base-40, but with a different digit table (A=1…Z=26, 0–9 = 27–36, `-` 37, `/` 38, `.` 39), the first character as the *least* significant digit, and big-endian byte order. A gateway between the two must decode the ID to text and re-encode it; it can't copy the 6 bytes. See the test vectors in section 14.

## 7. Message number (Msg-Num, 0x8B, provisional)

A u16, little-endian. Each station keeps one counter, starts it at a random value when the app is first set up, and adds 1 (wrapping from 65535 to 0) for each new message. A retransmission of the same message keeps its number. Station ID plus message number is the **message reference**.

The random starting point keeps a reinstalled app from reusing the numbers its earlier copy sent recently.

Rattlechan's own post IDs are 32-byte hashes that exist only for signed posts; with the 96-byte signature they would take half a Ribbit frame. Msg-Num gives Ribbit an ID it can afford.

## 8. Text (0x40–0x4F)

Senders use **Text-UTF-8 (0x40)** in v1, one Text record per message. The text is at most 242 bytes (section 4); the app's character counter counts bytes, as it does today.

Receivers should also decode the other Rattlechan text types, so a later Ribbit version or a gateway can send them:

- Text-SCSU (0x43): the Standard Compression Scheme for Unicode (Unicode Technical Standard #6). About one byte per character for alphabetic scripts and two for Chinese, Japanese and Korean, where UTF-8 takes two to three. Browsers don't decode it, so the app needs a small decoder.
- Text-GB18030 (0x41) and Text-Table (0x42): browsers decode these with `TextDecoder`, using the table in Rattlechan's SPEC.md.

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

Ribbit sends a grid square rather than Rattlechan's 12-byte Position on purpose: a grid square is coarse, and the user chooses its precision. Receivers show a Position if another client sends one.

## 10. Phone (Phone, 0xC1, provisional; optional)

ASCII digits with an optional leading `+`, 1 to 16 bytes. Sent only if the user entered a number; never sent blank. Kept from the current app, where it is optional and labelled as visible to anyone listening (decided 2026-12-02).

## 11. Heard: "heard by" receipts (Heard, 0xC0, provisional)

A list of message references, 8 bytes each: station ID (6 bytes, encoded as in From-Call) then message number (2 bytes). The record length must be a multiple of 8.

**Sending.**

- A station remembers each message it decodes: station ID, message number and time.
- When the user sends a message, the app fills the space the message leaves free with Heard entries, newest first. Heard entries never shorten or displace the user's text.
- Suggested starting rules, to be tuned on the air: include messages heard in the last 30 minutes; include each one in at most 3 of the station's own transmissions, since any one frame can be lost; never list the station's own messages.
- **In v1 Heard never causes a transmission.** Receipts ride only on messages a person chose to send. Automatic acknowledgements (like the auto-response window in Pierre W4CKX's earlier design) are left for a later version, after collision behaviour and control-operator questions are worked through.

**Receiving.** When a decoded Heard record lists one of this station's own message references, the app adds the sending station to that message's "Heard by" list.

Ribbit's decoder doesn't report signal-to-noise ratio (SNR) today. If it does later, SNR goes in a separate record type rather than a new field in Heard, following Rattlechan's rule that a type with optional fields becomes separate types.

This design comes from Pierre W4CKX's earlier proposal to broadcast acknowledgements in a frame's unused bytes, which also builds up, over time, a picture of which stations can hear which.

## 12. Receiving rules

1. **Format detection**, in this order:
   1. A frame of all zeros is empty: nothing to show.
   2. If the first byte is below 0x20, read the frame as records. Ribbit v1 frames always start with From-Call (0x01).
   3. Otherwise, if the frame (without its zero padding) is valid UTF-8 with exactly three `|` before the first `&=`, it's the legacy format. Split it at that first `&=` only, so a message can contain `&=`.
   4. Otherwise, try reading it as records anyway: other Rattlechan frames can start with any type number (Signed is 0x20).
   5. If none of these works, show the raw text, as the app does today.
2. **Parsing** follows Rattlechan v0's rules for the records Ribbit knows: malformed data (a record running past the frame, a zero byte inside a Bundle, invalid UTF-8, an invalid station ID, an out-of-range grid square, a Heard length that isn't a multiple of 8) drops the whole frame. Unknown optional records are skipped by their length, or by their block's size in 0x80–0xBF.
3. **Rattlechan records Ribbit v1 doesn't display** (Signed, Keyed, Topic, Reply, Fragment, requests, revocations, the To-Call, To-Name, To-Group-Name, To-Key and To-Group-Key addressing prefixes, and must-understand types 0xF0–0xFE) are valid, not corrupt. The app shows a short notice, such as "Message from another system that Ribbit can't display yet", rather than dropping it silently.
4. **Duplicates.** A message whose reference was already received in the last hour is shown once. A later copy can still add Heard entries.
5. **Display.** Sender: the Station ID from From-Call (and From-Name, if another client sent one). Then the text, grid square, phone number and Position if present.

## 13. Changes to the app's interface

- **Settings:** remove the Name field. Station ID accepts only `A`–`Z`, `0`–`9`, `-` and `/`, up to 9 characters, and says so as the user types. Grid square accepts 4, 6 or 8 characters. Phone stays optional and is sent only when filled in.
- **Character counter:** 242 bytes, less 5 for a grid square and the phone number's size. It already counts bytes.
- **Chat:** under each of the user's own messages, a "Heard by W6ORI, AB3E" line that fills in as receipts arrive. The wording is "heard by", not "delivered": no receipt doesn't mean nobody heard it, only that no one who heard it has transmitted since.

## 14. Transition from the legacy format

Older apps can't read v1 frames. Proposed order:

1. **App version 0.9: receives both formats and still sends the legacy format.** Give it time to spread to installed copies.
2. **App version 1.0: sends v1.** The service worker's cache version bump updates installed apps the next time they open with a connection.

The web app's version number, shown at the top of the screen, follows this plan, so the format a copy sends is clear at a glance.

This specification targets the Ribbit web app first. The Ribbit Android app ([Ribbit_Android](https://github.com/OpenResearchInstitute/Ribbit_Android)) will be updated later; until then it won't understand v1 frames.

### Test vectors

Produced by the reference implementation (`ribbit_payload.py`, 11 tests passing). The station ID and grid values were also checked by hand.

| Item | Bytes (hex) |
|---|---|
| Station ID `W5NYV`, Ribbit / Rattlechan | `d3 b8 87 05 00 00` |
| Station ID `W5NYV`, Opulent Voice (for comparison) | `00 00 03 74 26 97` |
| Grid `DM12` (value 6,612) | `d4 19 00 00` |
| Grid `DM12jw` (value 3,841,150) | `7e 9c 3a 00` |
| Grid `DM12jw45` (value 399,569,845) | `b5 f3 d0 17` |

Example message: station `W5NYV`, message number 513, text "Hello from Ribbit", grid `DM12jw`, having heard message 7 from `W6ORI`. The first 46 of 256 bytes, the rest zeros:

```
01 d3 b8 87 05 00 00                     From-Call W5NYV
22 25                                    Bundle, 37 bytes
   8b 01 02                              Msg-Num 513
   40 11 48 65 6c 6c 6f 20 66 72 6f 6d   Text-UTF-8, 17 bytes: "Hello from Ribbit"
         20 52 69 62 62 69 74
   93 7e 9c 3a 00                        Grid DM12jw
   c0 08 ee b7 88 05 00 00 07 00         Heard, 8 bytes: W6ORI message 7
```

(The last Heard byte, `00`, is the high byte of message number 7; the zero padding starts after it.)

## 15. Decisions and open questions

**Decided (2026-12-02):** no name field; phone number kept as an optional record, sent only when filled in; base-40 station IDs as Rattlechan defines them; the web app first, the Android app later.

**Open:**

1. **Type numbers.** Ask Ahmet to reserve 0x8B, 0x93, 0xC0 and 0xC1 for these meanings, or to set aside a small block for Ribbit (for example 0xC0–0xC7) so future Ribbit types never collide with Rattlechan's.
2. **Receipt timing.** The 30-minute window, the 3-transmission repeat and the one-hour duplicate window are starting guesses for on-air testing.
3. **How Rattlechan shows Ribbit messages.** Rattlechan shows only signed posts on its boards and logs unsigned messages, so Ribbit messages passed through a gateway would appear in its log. Whether they should show up some other way is a conversation for Ahmet.
4. **SCSU decoder.** Check the license of Ahmet's SCSU module ([xdsopl/scsu](https://github.com/xdsopl/scsu)) before bundling it. Not yet checked.
5. **Spec drift.** Rattlechan v0 is a draft and still changing. This document is pinned to SPEC.md at commit 41a79f9. Rattlechan is 0BSD licensed, so ORI can keep v0 as it is if the projects diverge.

## 16. References

- Rattlechan v0 draft spec, Ahmet Inan: [aicodix/rattlechan SPEC.md](https://github.com/aicodix/rattlechan/blob/main/SPEC.md)
- Ribbit web app: [OpenResearchInstitute/ribbit_webapp](https://github.com/OpenResearchInstitute/ribbit_webapp)
- Opulent Voice base-40 encoder: `Base40Encoder` in [opv-cxx-demod src/opv-mod.cpp](https://github.com/OpenResearchInstitute/opv-cxx-demod/blob/main/src/opv-mod.cpp)
- Pierre W4CKX, Ribbit offline message routing design notes (unpublished, shared with ORI)
- Reference implementation and tests: `ribbit_payload.py`, `test_ribbit_payload.py`
