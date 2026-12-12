"""Proposal B sequences: the same physical strokes for Windows and XKB."""

import ctypes as C
import re
import sys
from ctypes.util import find_library
from pathlib import Path

import pytest

from kalamine.generators import klc, xkb
from kalamine.utils import SCAN_CODES
from tests.test_goldens import build_layout

# XKB physical key names; S and A mean Shift and AltGr on this stroke only.
SYMBOLS = {
    "AB09": "·",
    "AC01": "ª",
    "AD09": "º",
    "AC03": "ð",
    "S+AC03": "Ð",
    "AD05": "þ",
    "S+AD05": "Þ",
    "AB03": "©",
    "AD04": "®",
    "AB07": "™",
    "AC02": "§",
    "AD10": "¶",
    "AE01": "†",
    "AE02": "‡",
    "AB02": "×",
    "AB10": "÷",
    "AE07": "…",
    "S+AE07": "•",
    "AD11": "≤",
    "AD12": "≥",
    "S+AD11": "≰",
    "S+AD12": "≱",
    "S+AE12": "±",
    "S+AB08": "←",
    "S+AB09": "→",
    "LSGT": "←",
    "S+LSGT": "→",
    "S+TLDE": "≈",
    "AE11": "−",
    "SPCE": "*",
}
SEQUENCES = {
    **{f"A+LSGT {key}": output for key, output in SYMBOLS.items()},
    "A+LSGT AB09 AB09": "·.",  # consume the latch after exactly one key
    "A+AE06 AB09": "·",
    "A+AE06 AE02": "²",
    "S+A+AE06 AE02": "₂",
    "S+A+LSGT AD10": "π",
    "S+A+LSGT AB07": "μ",
    "S+A+LSGT AC09": "λ",
    "S+A+LSGT S+AC03": "Δ",
    "S+A+LSGT AD02": "ω",
    "S+A+LSGT AC07": "θ",
    "S+A+LSGT SPCE": "µ",
    "S+A+BKSL SPCE": "°",
    "S+A+BKSL S+A+BKSL": "°",
    "S+A+AC11 AD06": "ÿ",
    "S+A+AC11 S+AD06": "Ÿ",
    "A+AE08 S+A+AE08": "ßẞ",
    "A+AE09 S+A+AE09 A+AE10 S+A+AE10": "“‘”’",
    "A+AE02 A+AE03": "½·",
    "AC09 A+AE03 AC09": "l·l",
    "A+AE12 S+A+AE12": "×÷",
    "S+A+AE01 AB01": "ż",
    "S+A+AE02 AD09": "ő",
    "S+A+AE03 AC01": "ā",
    "S+A+AE02 SPCE": "˝",
    "S+A+AE02 S+A+AE02": "˝",
    "S+A+AE03 SPCE": "¯",
    "S+A+AB10 AC09": "ł",
    "S+A+AB10 AC06": "ħ",
    "S+A+AB10 AE12": "≠",
    "A+AE07 S+A+AE07 A+AE11 S+A+AE11": "„‚–—",
}


def test_diacra_windows_sequences():
    layout = build_layout("diacra")
    klc_text = klc.klc(layout)
    c_text = klc.klc_c(layout)
    c_rows = c_text.splitlines()
    iso_row = next(i for i, line in enumerate(c_rows) if "{VK_OEM_102" in line)
    assert c_rows[iso_row].endswith(",WCH_DEAD\t,WCH_DEAD},")
    assert c_rows[iso_row + 1].endswith(",0x002a\t,0x00b5},")

    def value(cell):
        if len(cell) == 1:
            return ord(cell), False
        return int(cell.rstrip("@"), 16), cell.endswith("@")

    rows = {
        line.split()[0].lower(): line.split()[3:9]
        for line in klc_text.splitlines()
        if re.match(r"^[0-9a-fA-F]{2}\t\w+\t[01]\t", line)
    }
    tables = {}
    for match in re.finditer(
        r"^DEADKEY\t([0-9a-f]+)\n((?:[0-9a-f]{4}\t[^\n]*\n)+)", klc_text, re.M
    ):
        dead_id = int(match[1], 16)
        tables[dead_id] = {}
        for line in match[2].splitlines():
            base, result = line.split()[:2]
            tables[dead_id][int(base, 16)] = value(result)
            result_hex, chained = value(result)
            assert (
                f"DEADTRANS(0x{base}\t, 0x{match[1]}\t, 0x{result_hex:04x}\t, 0x{int(chained):04x})"
                in c_text
            )

    for sequence, expected in SEQUENCES.items():
        output = ""
        pending = None
        for stroke in sequence.split():
            *mods, key = stroke.split("+")
            index = (4 if "A" in mods else 0) + ("S" in mods)
            code = SCAN_CODES["klc"][key.lower()].lower()
            char, dead = value(rows[code][index])
            if pending is not None:
                char, dead = tables[pending][char]
            if not dead:
                output += chr(char)
            pending = char if dead else None
        assert output == expected, sequence


@pytest.mark.skipif(sys.platform != "linux", reason="requires Linux XKB data")
@pytest.mark.parametrize("installed", [False, True], ids=["keymap", "symbols"])
def test_diacra_xkb_sequences(tmp_path, installed, monkeypatch):
    lib = find_library("xkbcommon")
    stock_compose = Path("/usr/share/X11/locale/en_US.UTF-8/Compose")
    if not lib or not stock_compose.is_file():
        pytest.skip("requires libxkbcommon and stock en_US.UTF-8 Compose data")
    monkeypatch.setenv("XCOMPOSEFILE", str(stock_compose))
    x = C.CDLL(lib)
    ptr, uint, text = C.c_void_p, C.c_uint, C.c_char_p

    def bind(name, result, *args):
        fn = getattr(x, "xkb_" + name)
        fn.restype, fn.argtypes = result, args
        return fn

    context = bind("context_new", ptr, uint)(0)
    layout = build_layout("diacra")
    keymap = xkb.xkb_keymap(layout)
    if installed:
        symbols = tmp_path / "symbols"
        symbols.mkdir()
        (symbols / "kalamine_diacra_test").write_text(
            xkb.xkb_symbols(layout), encoding="utf-8"
        )
        bind("context_include_path_append", C.c_int, ptr, text)(
            context, bytes(tmp_path)
        )
        keymap = (
            'xkb_keymap { xkb_keycodes { include "evdev" }; '
            'xkb_types { include "complete" }; xkb_compatibility { include "complete" }; '
            'xkb_symbols { include "pc+kalamine_diacra_test(standard)" }; };'
        )
    km = bind("keymap_new_from_string", ptr, ptr, text, uint, uint)(
        context, keymap.encode(), 1, 0
    )
    assert km, "generated XKB keymap must compile"
    table = bind("compose_table_new_from_locale", ptr, ptr, text, uint)(
        context, b"en_US.UTF-8", 0
    )
    assert table, "en_US.UTF-8 Compose table must load"
    state_new = bind("state_new", ptr, ptr)
    compose_new = bind("compose_state_new", ptr, ptr, uint)
    update = bind("state_update_key", uint, ptr, uint, uint)
    keysym = bind("state_key_get_one_sym", uint, ptr, uint)
    keycode = bind("keymap_key_by_name", uint, ptr, text)
    feed = bind("compose_state_feed", uint, ptr, uint)
    status = bind("compose_state_get_status", uint, ptr)
    composed = bind("compose_state_get_utf8", C.c_int, ptr, ptr, C.c_size_t)
    reset = bind("compose_state_reset", None, ptr)
    direct = bind("keysym_to_utf8", C.c_int, uint, ptr, C.c_size_t)
    buf = C.create_string_buffer(16)
    try:
        for sequence, expected in SEQUENCES.items():
            state, compose = state_new(km), compose_new(table, 0)
            try:
                output = ""
                for stroke in sequence.split():
                    *mods, key = stroke.split("+")
                    modifiers = [
                        keycode(km, {"A": b"RALT", "S": b"LFSH"}[mod]) for mod in mods
                    ]
                    code = keycode(km, key.encode())
                    for mod in modifiers:
                        update(state, mod, 1)
                    sym = keysym(state, code)
                    update(state, code, 1)
                    update(state, code, 0)
                    for mod in reversed(modifiers):
                        update(state, mod, 0)
                    feed(compose, sym)
                    if status(compose) == 2:  # composed
                        composed(compose, buf, len(buf))
                        output += buf.value.decode()
                        reset(compose)
                    elif status(compose) == 0 and direct(sym, buf, len(buf)):
                        output += buf.value.decode()
                assert output == expected, sequence
            finally:
                bind("compose_state_unref", None, ptr)(compose)
                bind("state_unref", None, ptr)(state)
    finally:
        bind("compose_table_unref", None, ptr)(table)
        bind("keymap_unref", None, ptr)(km)
        bind("context_unref", None, ptr)(context)
