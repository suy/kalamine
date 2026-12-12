"""Draw ISO references and intersections with the current Diacra.

From the repo root on Linux: pixi run python -m docs.diacra-atlas.compare_weur
Requires libxkbcommon and xkeyboard-config (EurKEY is eu(basic)).
"""
import ctypes as C
from ctypes.util import find_library
from pathlib import Path

from kalamine.layout import KeyboardLayout, load_layout
from kalamine.utils import DK_INDEX, Layer

from .render import ROWS, draw

ROOT = Path(__file__).resolve().parents[2]


def keys(row, n):
    return [f'{row}{i:02}' for i in range(1, n + 1)]


POSITIONS = dict(zip(''.join(ROWS), ['tlde', *keys('ae', 12), *keys('ad', 12),
                                     *keys('ac', 11), 'bksl', 'lsgt', *keys('ab', 10)], strict=True))


def bindings(name):
    layout = KeyboardLayout(load_layout(ROOT / 'layouts' / f'{name}.toml'))
    return {k: tuple(layout.layers[layer].get(pos, '') for layer in (Layer.ALTGR, Layer.ALTGR_SHIFT))
            for k, pos in POSITIONS.items()}


def labels(cells):
    short = {'abovedot': 'dot', 'abovering': 'ring', 'doubleacute': 'dbl.ac.',
             'greek': 'Greek', 'diaeresis': 'diaer.', 'circumflex': 'circ.'}

    def label(value):
        if value not in DK_INDEX:
            return value
        name = DK_INDEX[value].name
        return ':' + short.get(name, name)

    return {k: tuple(map(label, pair)) for k, pair in cells.items()}


def eurkey_bindings():
    # Use the real resolved map, including the inherited ISO key. A Kalamine
    # transcription would have to invent a substitute for EurKEY's Compose key.
    lib = C.CDLL(find_library('xkbcommon') or 'libxkbcommon.so.0')
    ptr, uint, text = C.c_void_p, C.c_uint32, C.c_char_p

    def fn(name, result, *args):
        call = getattr(lib, 'xkb_' + name)
        call.restype, call.argtypes = result, args
        return call

    class Names(C.Structure):
        _fields_ = [(key, text) for key in ('rules', 'model', 'layout', 'variant', 'options')]

    names = Names(b'evdev', b'pc105', b'eu', b'basic', b'')
    ctx = fn('context_new', ptr, uint)(0)
    if not ctx:
        raise RuntimeError('Cannot create an XKB context')
    km = None
    try:
        km = fn('keymap_new_from_names', ptr, ptr, C.POINTER(Names), uint)(ctx, C.byref(names), 0)
        if not km:
            raise RuntimeError('Cannot load the stock eu(basic) layout')
        keycode = fn('keymap_key_by_name', uint, ptr, text)
        levels = fn('keymap_key_get_syms_by_level', C.c_int, ptr, uint, uint, uint,
                    C.POINTER(C.POINTER(uint)))
        from_name = fn('keysym_from_name', uint, text, uint)
        to_char = fn('keysym_to_utf32', uint, uint)
        special = {sym: key for key, dk in DK_INDEX.items()
                   if (sym := from_name(f'dead_{dk.name}'.encode(), 0))}
        special[from_name(b'Multi_key', 0)] = ':Compose'
        def output(pos, level):
            syms = C.POINTER(uint)()
            if levels(km, keycode(km, pos.upper().encode()), 0, level, C.byref(syms)) != 1:
                raise ValueError(f'Expected one EurKEY keysym at {pos}, level {level + 1}')
            sym = syms[0]
            if sym in special:
                return special[sym]
            if char := to_char(sym):
                return chr(char)
            raise ValueError(f'Unknown EurKEY keysym {sym:#x} at {pos}')
        return {key: (output(pos, 2), output(pos, 3)) for key, pos in POSITIONS.items()}
    finally:
        if km:
            fn('keymap_unref', None, ptr)(km)
        fn('context_unref', None, ptr)(ctx)


def intersection(filename, title, *layouts):
    shared = {key: tuple(level[0] if len(set(level)) == 1 else ''
                         for level in zip(*(layout[key] for layout in layouts), strict=True))
              for key in POSITIONS}
    count = sum(bool(v) for pair in shared.values() for v in pair)
    draw(filename, f'{title}   /   {count} of {2 * len(shared)} AltGr slots shared',
         labels(shared), shared_only=True)


if __name__ == '__main__':
    weur, current, eur = bindings('altgr-weur'), bindings('diacra'), eurkey_bindings()
    draw('altgr-weur', 'AltGr-WEur   /   ISO reference', labels(weur))
    draw('eurkey', 'EurKEY   /   ISO reference', labels(eur))
    intersection('diacra-weur-shared', 'Diacra ∩ AltGr-WEur', current, weur)
    intersection('diacra-eurkey-shared', 'Diacra ∩ EurKEY', current, eur)
    intersection('three-layouts-shared', 'Diacra ∩ AltGr-WEur ∩ EurKEY', current, weur, eur)
