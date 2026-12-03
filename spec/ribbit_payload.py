"""Reference encoder and decoder for Ribbit Payload v1 (draft).

Written from the Rattlechan v0 draft spec (SPEC.md, 2026-11-17) plus the
Ribbit additions in RIBBIT_PAYLOAD_V1.md. Readability first: this is the
executable form of the spec, not production code.

Ribbit 1.0 sends this payload over the ROBUSTO modem, whose preamble carries
the station ID, so a Ribbit payload has no From-Call of its own. ROBUSTO
pads each payload with zeros to the size of the mode it picked.

Type numbers marked PROVISIONAL are not formally reserved by Rattlechan.
"""

PAYLOAD_LIMIT = 256         # Ribbit's cap on a message (everything but Heard)

# Rattlechan v0 types used by Ribbit
FROM_CALL = 0x01            # prefix: station ID, 6 bytes base-40
FROM_NAME = 0x02            # prefix: name (Ribbit never sends it)
BUNDLE = 0x22               # core: records sharing the prefixes before it
TEXT_UTF8 = 0x40
TEXT_SCSU = 0x43
POSITION = 0xA8             # fixed 12 bytes: lat, lon, fix time

# Ribbit additions, PROVISIONAL until Ahmet reserves them
MSG_NUM = 0x8B              # fixed 2 bytes: u16 message number
GRID = 0x93                 # fixed 4 bytes: Maidenhead locator
HEARD = 0xC0                # variable: list of (station ID, message number)
PHONE = 0xC1                # variable: phone number as ASCII digits

FIXED_SIZES = [1, 2, 4, 6, 8, 12, 16, 32]   # for types 0x80-0xBF, by block


class Malformed(ValueError):
    """Corrupt or rule-breaking data: the whole frame is dropped."""


class Unsupported(ValueError):
    """Valid Rattlechan that Ribbit v1 doesn't display (signatures, posts,
    addressing, fragments, requests). Shown as a message from another
    system, never treated as corruption."""


# ---------------------------------------------------------------- station ID
# Rattlechan base-40: 0 space, 1 unused, 2 '-', 3 '/', 4-13 '0'-'9',
# 14-39 'A'-'Z'. First character is the MOST significant digit; the number
# is stored as a 48-bit little-endian integer.
B40 = " ?-/0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Ribbit allows only the characters both Rattlechan and Opulent Voice can
# carry, so any Station ID works on either system.
STATION_ID_CHARS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-/")


def check_station_id(station_id):
    s = station_id.upper()
    if not 1 <= len(s) <= 9:
        raise ValueError("Station ID must be 1 to 9 characters")
    bad = sorted(set(s) - STATION_ID_CHARS)
    if bad:
        raise ValueError(f"Station ID can't contain {''.join(bad)!r}")
    return s


def encode_station_id(station_id):
    value = 0
    for ch in check_station_id(station_id):
        value = value * 40 + B40.index(ch)
    return value.to_bytes(6, "little")


def decode_station_id(six_bytes):
    value = int.from_bytes(six_bytes, "little")
    if value == 0 or value >= 40 ** 9:
        raise Malformed("station ID out of range")
    chars = []
    while value:
        value, digit = divmod(value, 40)
        if digit == 1:
            raise Malformed("unused base-40 digit")
        chars.append(B40[digit])
    return "".join(reversed(chars))


def opulent_voice_station_id(station_id):
    """For comparison only: Opulent Voice's base-40 (opv-mod.cpp).
    A=1..Z=26, 0-9=27..36, '-'=37, '/'=38, '.'=39; first character LEAST
    significant; stored big-endian."""
    digit = {c: i + 1 for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}
    digit.update({c: i + 27 for i, c in enumerate("0123456789")})
    digit.update({"-": 37, "/": 38, ".": 39})
    value = 0
    for ch in reversed(station_id.upper()):
        value = value * 40 + digit[ch]
    return value.to_bytes(6, "big")


# ---------------------------------------------------------------- grid square
# 4, 6 or 8 characters, as one u32 (little-endian):
#   4 characters: index4                      0 .. 32,399
#   6 characters: 32,400 + index6             32,400 .. 18,694,799
#   8 characters: 18,694,800 + index8         18,694,800 .. 1,884,934,799
GRID4_COUNT = 18 * 18 * 10 * 10
GRID6_COUNT = GRID4_COUNT * 24 * 24
GRID8_COUNT = GRID6_COUNT * 10 * 10
GRID6_BASE = GRID4_COUNT
GRID8_BASE = GRID4_COUNT + GRID6_COUNT
GRID_END = GRID8_BASE + GRID8_COUNT


def encode_grid(locator):
    g = locator.strip()
    if len(g) not in (4, 6, 8):
        raise ValueError("grid square must be 4, 6 or 8 characters")
    up = g.upper()
    field_lon, field_lat = ord(up[0]) - 65, ord(up[1]) - 65
    sq_lon, sq_lat = int(g[2]), int(g[3])
    if not (0 <= field_lon < 18 and 0 <= field_lat < 18):
        raise ValueError("grid field must be AA to RR")
    index = ((field_lon * 18 + field_lat) * 10 + sq_lon) * 10 + sq_lat
    if len(g) == 4:
        return index.to_bytes(4, "little")
    sub_lon, sub_lat = ord(up[4]) - 65, ord(up[5]) - 65
    if not (0 <= sub_lon < 24 and 0 <= sub_lat < 24):
        raise ValueError("grid subsquare must be AA to XX")
    index = (index * 24 + sub_lon) * 24 + sub_lat
    if len(g) == 6:
        return (GRID6_BASE + index).to_bytes(4, "little")
    ext_lon, ext_lat = int(g[6]), int(g[7])
    index = (index * 10 + ext_lon) * 10 + ext_lat
    return (GRID8_BASE + index).to_bytes(4, "little")


def decode_grid(four_bytes):
    value = int.from_bytes(four_bytes, "little")
    if value >= GRID_END:
        raise Malformed("grid square out of range")
    if value >= GRID8_BASE:
        rest, length = value - GRID8_BASE, 8
    elif value >= GRID6_BASE:
        rest, length = value - GRID6_BASE, 6
    else:
        rest, length = value, 4
    ext = ""
    if length == 8:
        rest, ext_lat = divmod(rest, 10)
        rest, ext_lon = divmod(rest, 10)
        ext = f"{ext_lon}{ext_lat}"
    sub = ""
    if length >= 6:
        rest, sub_lat = divmod(rest, 24)
        rest, sub_lon = divmod(rest, 24)
        sub = chr(97 + sub_lon) + chr(97 + sub_lat)
    rest, sq_lat = divmod(rest, 10)
    rest, sq_lon = divmod(rest, 10)
    field_lon, field_lat = divmod(rest, 18)
    return f"{chr(65 + field_lon)}{chr(65 + field_lat)}{sq_lon}{sq_lat}{sub}{ext}"


# ---------------------------------------------------------------- records
def length_bytes(n):
    if n < 255:
        return bytes([n])
    return bytes([0xFF]) + (n - 255).to_bytes(3, "little")


def record(rtype, data):
    """A record with a length: type, length, data."""
    return bytes([rtype]) + length_bytes(len(data)) + data


def fixed(rtype, data):
    """A fixed-size optional record (0x80-0xBF): type and data, no length."""
    assert len(data) == FIXED_SIZES[(rtype - 0x80) >> 3]
    return bytes([rtype]) + data


def heard_entry(station_id, msg_num):
    return encode_station_id(station_id) + msg_num.to_bytes(2, "little")


# ---------------------------------------------------------------- a message
def phone_record(phone):
    """Up to 15 digits (the international E.164 limit), with an optional
    leading +; spaces and dashes are dropped."""
    digits = phone.replace(" ", "").replace("-", "")
    number = digits[1:] if digits.startswith("+") else digits
    if not (number.isdigit() and 1 <= len(number) <= 15):
        raise ValueError("phone must be 1 to 15 digits with an optional leading +")
    return record(PHONE, digits.encode("ascii"))


def encode_message(msg_num, text, grid=None, phone=None, heard=(), capacity=None):
    """One Ribbit v1 payload, without padding. The station ID isn't in it:
    ROBUSTO's preamble carries it.

    Sending takes two steps (spec section 4):
      1. encode without heard, and let ROBUSTO pick a mode for that length;
      2. encode again with heard and capacity = the bytes that mode carries.
    Heard entries (station ID, message number), most recent first, only fill
    room the mode already has, so they never make a transmission longer."""
    core = fixed(MSG_NUM, msg_num.to_bytes(2, "little"))
    core += record(TEXT_UTF8, text.encode("utf-8"))
    if grid:
        core += fixed(GRID, encode_grid(grid))
    if phone:
        core += phone_record(phone)
    if len(core) > PAYLOAD_LIMIT:
        raise ValueError(f"message is {len(core) - PAYLOAD_LIMIT} bytes too long")

    room = (capacity or len(core)) - len(core) - 2     # 2 = Heard type + length
    entries = b"".join(heard_entry(s, n) for s, n in heard)
    entries = entries[: max(0, min(room, 254)) // 8 * 8]
    if entries:
        core += record(HEARD, entries)
    return core


def text_room(grid=None, phone=None):
    """How many bytes of text fit in a message with these extras."""
    used = 3 + 2                                       # Msg-Num, Text type + length
    if grid:
        used += 5
    if phone:
        used += len(phone_record(phone))
    return PAYLOAD_LIMIT - used


def parse(payload, nested=False):
    """Parse a payload into a list of (type, value) pairs, applying the
    Rattlechan v0 rules this subset needs. Bundles are flattened. At the top
    level a 0x00 byte starts the zero padding; inside a Bundle it means the
    frame is corrupt."""
    out, pos = [], 0

    def read_length():
        nonlocal pos
        n = payload[pos]; pos += 1
        if n == 0xFF:
            # long form: 255 + u24, so it can't encode a value below 255
            n = 255 + int.from_bytes(payload[pos:pos + 3], "little"); pos += 3
        return n

    def take(n):
        nonlocal pos
        if pos + n > len(payload):
            raise Malformed("record runs past its container")
        data = payload[pos:pos + n]; pos += n
        return data

    while pos < len(payload):
        t = payload[pos]; pos += 1
        if t == 0x00:
            if nested:
                raise Malformed("zero byte inside a record")
            break                               # end of payload / padding
        if t == FROM_CALL:
            out.append(("station_id", decode_station_id(take(6))))
        elif t == FROM_NAME:
            inner = parse_one_text(payload, pos)
            pos = inner[1]
            out.append(("name", inner[0]))
        elif t == BUNDLE:
            out.extend(parse(take(read_length()), nested=True))
        elif 0x03 <= t <= 0x07 or 0x20 <= t <= 0x29 or 0xF0 <= t <= 0xFE:
            raise Unsupported(f"Rattlechan type 0x{t:02X} not shown by Ribbit v1")
        elif 0x01 <= t <= 0x2F:
            raise Malformed(f"prefix or core type 0x{t:02X} is not defined")
        elif 0x80 <= t <= 0xBF:
            data = take(FIXED_SIZES[(t - 0x80) >> 3])
            if t == MSG_NUM:
                out.append(("msg_num", int.from_bytes(data, "little")))
            elif t == GRID:
                out.append(("grid", decode_grid(data)))
            elif t == POSITION:
                out.append(("position", data))
            # other fixed-size types: skipped by their size
        elif 0x30 <= t <= 0xEF:
            data = take(read_length())
            if t == TEXT_UTF8:
                try:
                    out.append(("text", data.decode("utf-8")))
                except UnicodeDecodeError:
                    raise Malformed("invalid UTF-8")
            elif t == HEARD:
                if len(data) % 8:
                    raise Malformed("Heard length not a multiple of 8")
                out.append(("heard", [
                    (decode_station_id(data[i:i + 6]),
                     int.from_bytes(data[i + 6:i + 8], "little"))
                    for i in range(0, len(data), 8)]))
            elif t == PHONE:
                out.append(("phone", data.decode("ascii")))
            # other optional types (other text encodings, media): skipped
        else:
            raise Malformed(f"type 0x{t:02X} is reserved")
    return out


def parse_one_text(payload, pos):
    t, n = payload[pos], payload[pos + 1]
    if not 0x40 <= t <= 0x4F or n > 254:
        raise Malformed("name must be a short Text record")
    data = payload[pos + 2:pos + 2 + n]
    return (data.decode("utf-8") if t == TEXT_UTF8 else data.hex()), pos + 2 + n


def receive(payload, preamble_station_id):
    """What a Ribbit receiver shows for one ROBUSTO frame: a dict of fields,
    with the station ID from a From-Call record if there is one, otherwise
    from the preamble. Raises Malformed or Unsupported (spec section 12)."""
    fields = {}
    for key, value in parse(payload):
        fields.setdefault(key, value)
    fields.setdefault("station_id", preamble_station_id)
    return fields
