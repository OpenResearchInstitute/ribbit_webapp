"""Tests and test vectors for ribbit_payload.py. Run: python3 test_ribbit_payload.py"""
import random
from ribbit_payload import *


def test_station_id_round_trip():
    for s in ["W5NYV", "W6ORI", "AB3E", "DL1ABC-7", "W5NYV/P", "NETCTL", "K", "123456789"]:
        assert decode_station_id(encode_station_id(s)) == s
    assert encode_station_id("w5nyv") == encode_station_id("W5NYV")


def test_station_id_rejects():
    for bad in ["", "TOOLONGID1", "NET CTL", "W5.NYV", "W5NYV!"]:
        try:
            encode_station_id(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_rattlechan_spec_example_alphabet():
    # SPEC.md: 0 space, 2 '-', 3 '/', 4-13 digits, 14-39 A-Z, first char most significant
    assert encode_station_id("A") == (14).to_bytes(6, "little")
    assert encode_station_id("A0") == (14 * 40 + 4).to_bytes(6, "little")


def test_grid_round_trip_all_lengths():
    rng = random.Random(1)
    for _ in range(5000):
        g = (chr(65 + rng.randrange(18)) + chr(65 + rng.randrange(18))
             + str(rng.randrange(10)) + str(rng.randrange(10)))
        sub = chr(97 + rng.randrange(24)) + chr(97 + rng.randrange(24))
        ext = str(rng.randrange(10)) + str(rng.randrange(10))
        for loc in (g, g + sub, g + sub + ext):
            assert decode_grid(encode_grid(loc)) == loc, loc
    assert decode_grid(encode_grid("DM12JW")) == "DM12jw"
    # the extremes sit exactly at the range boundaries
    assert int.from_bytes(encode_grid("RR99"), "little") == GRID6_BASE - 1
    assert int.from_bytes(encode_grid("RR99xx"), "little") == GRID8_BASE - 1
    assert int.from_bytes(encode_grid("RR99xx99"), "little") == GRID_END - 1
    try:
        decode_grid(GRID_END.to_bytes(4, "little"))
    except Malformed:
        pass
    else:
        raise AssertionError("out-of-range grid accepted")


def test_message_round_trip():
    f = encode_message("W5NYV", 513, "Net check-in, all OK here", grid="DM12jw",
                       heard=[("W6ORI", 7), ("AB3E", 300)])
    assert len(f) == FRAME_LENGTH and is_v1(f)
    p = dict(parse(f))
    assert p == {"station_id": "W5NYV", "msg_num": 513, "text": "Net check-in, all OK here",
                 "grid": "DM12jw", "heard": [("W6ORI", 7), ("AB3E", 300)]}


def test_heard_only_fills_leftover_space():
    many = [(f"K{i}", i) for i in range(100)]
    f = encode_message("W5NYV", 1, "x" * 200, heard=many)
    p = dict(parse(f))
    assert p["text"] == "x" * 200
    # 256 - 7 (station) - 2 (bundle) - 3 (num) - 202 (text) - 2 (heard hdr) = 40 -> 5 entries
    assert len(p["heard"]) == 5
    f = encode_message("W5NYV", 1, "x" * 242)          # largest text with no extras
    assert dict(parse(f))["text"] == "x" * 242
    try:
        encode_message("W5NYV", 1, "x" * 243)
    except ValueError:
        pass
    else:
        raise AssertionError("over-long message accepted")


def test_legacy_frames_are_not_v1():
    for legacy in ["Michelle|W5NYV|DM12jw|&=hi", "|W5NYV||&=hi"]:
        assert not is_v1(legacy.encode().ljust(256, b"\0"))


def test_unknown_optional_record_is_skipped():
    f = bytearray(encode_message("W5NYV", 2, "hi"))
    # append an unknown variable-length optional record (0x30) inside the frame end
    end = f.index(0, 20)
    f[end:end + 4] = bytes([0x30, 2, 0xAA, 0xBB])
    assert dict(parse(bytes(f)))["text"] == "hi"


def test_signed_frame_is_unsupported_not_malformed():
    frame = bytes([0x20, 96]) + bytes(96) + bytes(158)   # a Signed record shell
    try:
        parse(frame)
    except Unsupported:
        pass
    else:
        raise AssertionError("Signed frame not flagged as unsupported")


def test_zero_inside_bundle_is_malformed():
    f = bytearray(encode_message("W5NYV", 3, "hi"))
    f[9] = 0x00                       # first byte inside the Bundle
    try:
        parse(bytes(f))
    except Malformed:
        pass
    else:
        raise AssertionError("zero byte inside a Bundle accepted")


def test_must_understand_type_is_unsupported():
    frame = bytes([0xF0, 1, 0xAA]) + bytes(253)
    try:
        parse(frame)
    except Unsupported:
        pass
    else:
        raise AssertionError("must-understand type not flagged as unsupported")


def print_vectors():
    print("Station ID W5NYV")
    print("  Ribbit / Rattlechan:", encode_station_id("W5NYV").hex(" "))
    print("  Opulent Voice:      ", opulent_voice_station_id("W5NYV").hex(" "))
    for g in ("DM12", "DM12jw", "DM12jw45"):
        print(f"Grid {g}: {encode_grid(g).hex(' ')}  (value {int.from_bytes(encode_grid(g), 'little'):,})")
    f = encode_message("W5NYV", 513, "Hello from Ribbit", grid="DM12jw", heard=[("W6ORI", 7)])
    used = 7 + 2 + f[8]          # From-Call, Bundle type and length, Bundle contents
    print(f"Example frame, first {used} of 256 bytes (rest zeros):")
    print("  " + f[:used].hex(" "))
    print("Overhead before text:", 7 + 2 + 3 + 2, "bytes; largest text with no extras: 242 bytes")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests passed\n")
    print_vectors()
