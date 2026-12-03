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
    p = encode_message(513, "Net check-in, all OK here", grid="DM12jw", phone="+1 555 0100")
    assert receive(p + bytes(20), "W5NYV") == {
        "msg_num": 513, "text": "Net check-in, all OK here", "grid": "DM12jw",
        "phone": "+15550100", "station_id": "W5NYV"}


def test_heard_only_fills_the_modes_spare_room():
    many = [(f"K{i}", i) for i in range(100)]
    core = encode_message(1, "hello")
    assert encode_message(1, "hello", heard=many) == core           # no capacity: no room
    p = encode_message(1, "hello", heard=many, capacity=len(core) + 2 + 8 * 5 + 7)
    assert len(dict(parse(p))["heard"]) == 5                        # 5 whole entries fit
    big = encode_message(1, "hello", heard=many, capacity=4000)
    assert len(dict(parse(big))["heard"]) == 254 // 8              # one short record at most


def test_text_room_and_limit():
    assert text_room() == 251
    assert text_room(grid="DM12jw") == 246
    assert text_room(grid="DM12jw", phone="+15550100") == 246 - 11
    encode_message(1, "x" * 251)
    try:
        encode_message(1, "x" * 252)
    except ValueError:
        pass
    else:
        raise AssertionError("over-long message accepted")


def test_station_id_from_record_wins_over_preamble():
    p = bytes([FROM_CALL]) + encode_station_id("DL1ABC") + record(TEXT_UTF8, b"Servus")
    assert receive(p, "GATEWAY")["station_id"] == "DL1ABC"


def test_unknown_optional_record_is_skipped():
    p = fixed(MSG_NUM, (2).to_bytes(2, "little")) + record(0x30, b"\xaa\xbb") + record(TEXT_UTF8, b"hi")
    assert receive(p, "W5NYV")["text"] == "hi"


def test_signed_frame_is_unsupported_not_malformed():
    frame = bytes([0x20, 96]) + bytes(96)                # a Signed record shell
    try:
        parse(frame)
    except Unsupported:
        pass
    else:
        raise AssertionError("Signed frame not flagged as unsupported")


def test_zero_inside_bundle_is_malformed():
    p = bytes([FROM_CALL]) + encode_station_id("DL1ABC") + record(BUNDLE, b"\x00" + record(TEXT_UTF8, b"hi"))
    try:
        parse(p)
    except Malformed:
        pass
    else:
        raise AssertionError("zero byte inside a Bundle accepted")


def test_must_understand_type_is_unsupported():
    try:
        parse(bytes([0xF0, 1, 0xAA]))
    except Unsupported:
        pass
    else:
        raise AssertionError("must-understand type not flagged as unsupported")


def print_vectors():
    print("Station ID W5NYV (ROBUSTO preamble, From-Call, Heard)")
    print("  Ribbit / Rattlechan / ROBUSTO:", encode_station_id("W5NYV").hex(" "))
    print("  Opulent Voice:                ", opulent_voice_station_id("W5NYV").hex(" "))
    for g in ("DM12", "DM12jw", "DM12jw45"):
        print(f"Grid {g}: {encode_grid(g).hex(' ')}  (value {int.from_bytes(encode_grid(g), 'little'):,})")
    p = encode_message(513, "Hello from Ribbit", grid="DM12jw", heard=[("W6ORI", 7)], capacity=40)
    print(f"Example payload, {len(p)} bytes (ROBUSTO pads it to its mode's size):")
    print("  " + p.hex(" "))
    print("Overhead before text: 5 bytes; largest text with no extras:", text_room(), "bytes")


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
    print(f"{len(tests)} tests passed\n")
    print_vectors()
