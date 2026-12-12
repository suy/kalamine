"""Regenerate the five standalone SVG key charts: python3 docs/diacra-atlas/render.py."""
from pathlib import Path
from xml.etree import ElementTree as ET

ROWS = ['`1234567890-=', 'qwertyuiop[]', "asdfghjkl;'\\", 'Izxcvbnm,./']
# Cells are lower/upper. Colon marks a dead key; @ is the custom one-shot key.
COMMON = dict(zip('qwertyuiopasdfghjkl;zxcvbnm.', 'åæëèøùüïöòäàéêîûúíóôáâçãõñìœ', strict=True))
COMMON.update({'[': '«/‹', ']': '»/›', "'": ':acute/:diaer.', ',': ':cedilla/:ogonek', '`': ':grave/:tilde'})
VARIABLE = '1234567890-=\\/I'
PLANS = {
    'A': ('Direct access', '¡/¹ ²/ª ³/º ¢/¥ €/£ :circ./:caron „/‚ ß/ẞ “/‘ ”/’ –/— °/± ×/÷ ¿/… ·/:Greek'),
    'B': ('Writer’s prefix', '¡/† “/‘ ”/’ ¢/¥ €/£ :circ./:caron …/• ß/ẞ ×/≤ ÷/≥ –/— ±/≠ °/:ring ¿/‡ @/:Greek'),
    # Keep B's first draft for the historical Markdown atlas.
    'B2': ('Writer’s prefix, revised', '¡/:dot ½/:dbl.ac. ·/:macron ¢/¥ €/£ :circ./:caron „/‚ ß/ẞ “/‘ ”/’ –/— ×/÷ °/:ring ¿/:stroke @/:Greek'),
    'C': ('Math first', '¡/≠ ²/ª ³/º ¥/¢ €/£ :circ./√ ∑/∏ ß/ẞ ≤/← ≥/→ −/± ≈/≡ ×/÷ ¿/∞ :Greek/@'),
    'D': ('The facing page', '¡/† ¢/© £/¥ ×/÷ €/™ :circ./:Greek …/• ß/ẞ ←/≤ →/≥ –/— °/± ·/≠ ¿/‡ :Open/:Close'),
    'E': ('Raised and lowered', '¡/∫ ×/ª ÷/º ¢/¥ €/£ :circ./:Greek √/∞ ß/ẞ ≤/← ≥/→ −/± ≠/≈ °/… ¿/∑ :circ./:caron'),
}
# Open and Close are two proposed one-shot banks, not stock XKB dead keys.


SHIFT = dict(zip("`1234567890-=[];'\\,./I", '~!@#$%^&*()_+{}:"|<>?>', strict=True))
PREFIX = {':circ.': 'circumflex', ':diaer.': 'diaeresis', '@': 'Symbols'}


def name(value):
    return PREFIX.get(value, value.removeprefix(':'))


def chart(letter, title, tokens):
    cells = COMMON | dict(zip(VARIABLE, tokens.split(), strict=True))
    assert set(cells) == set(''.join(ROWS))
    draw(letter, f'{letter}   /   {title}', cells)


def draw(filename, heading, cells, *, next_key=False, shared_only=False):
    # The linked images in Asciidoctor have a shrink-to-fit parent. A viewBox
    # alone gives Firefox an aspect ratio but no intrinsic size for that layout.
    root = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width='1372', height='530',
                      viewBox='0 0 1372 530', role='img', **{'font-family': 'DejaVu Sans, sans-serif'})
    ET.SubElement(root, 'title').text = f'{heading}, ISO keyboard'
    def text(parent, x, y, value, size, color, anchor='start'):
        ET.SubElement(parent, 'text', x=str(x), y=str(y), fill=color,
                      **{'font-size': str(size), 'text-anchor': anchor}).text = value

    ET.SubElement(root, 'rect', width='100%', height='100%', fill='#f4f6f7')
    text(root, 12, 38, heading, 28, '#182e37')
    # Miniature keycap: the legend uses the same four anchors as the keys.
    ET.SubElement(root, 'rect', x='1106', y='4', width='252', height='55', rx='7',
                  fill='white', stroke='#acbac0')
    for y, left, right in ((25, 'Shift input', 'Result'), (50, 'Plain input', 'Result')) if next_key else (
            (25, 'Shift', 'Shift + AltGr'), (50, 'Base', 'AltGr')):
        text(root, 1118, y, left, 17, '#44565f')
        text(root, 1346, y, right, 17, '#005967', 'end')
    for r, (offset, row) in enumerate(zip((0, 1, 1, 0), ROWS, strict=True)):
        for c, k in enumerate(row):
            x, y = 12 + 104*(c+offset), 66 + 104*r
            plain, shifted = '<' if k == 'I' else k, SHIFT.get(k, k.upper())
            if next_key:
                low, high = cells.get(plain, ''), cells.get(shifted, '')
            elif isinstance(cells[k], tuple):
                low, high = cells[k]  # explicit levels from a parsed layout
            else:
                cell = cells[k]
                low, high = cell.split('/') if '/' in cell else (cell, cell.upper())
            inactive = (shared_only and not (low and high)) or (next_key and not (low or high))
            key = ET.SubElement(root, 'g', transform=f'translate({x} {y})', **{'data-key': k})
            ET.SubElement(key, 'rect', width='98', height='98', rx='8',
                          fill='#e8edef' if inactive else '#fff4d6' if k == 'I' else '#ffffff',
                          stroke='#a87418' if k == 'I' else '#acbac0')
            ink = '#74838a' if inactive else '#44565f'
            text(key, 9, 33, shifted, 25, ink)
            text(key, 9, 85, plain, 25, ink)
            for v, baseline in ((high, 33), (low, 85)):
                if not v:
                    continue
                prefix = v.startswith(':') or v == '@'
                # A word doesn't fit beside a large glyph; use a compact name and smaller type.
                label = 'circ.' if v == ':circ.' else name(v)
                text(key, 90, baseline, label, (15 if len(label)>6 else 17) if prefix else 29,
                     '#843813' if prefix else '#005967', 'end')
            if k == 'I':
                # Empty column above the extra ISO key, not another key legend.
                text(root, x+49, y-28, 'ISO key', 17, '#7b5014', 'middle')
                ET.SubElement(root, 'path', d=f'M{x+49} {y-20} v15 m-4 -5 l4 5 4 -5',
                              fill='none', stroke='#a87418', **{'stroke-width': '2'})

    # Right-align the strip; only explain colors actually used on this chart.
    legend = [('Input', '#44565f', 89), ('Output', '#005967', 103)]
    legend += [('No entry', '#e8edef', 119)] if next_key else [('Prefix', '#843813', 94)]
    if shared_only:
        legend += [('Different binding', '#e8edef', 192)]
    legend += [('ISO key', '#fff4d6', 101)]
    x = 1360 - sum(width for _, _, width in legend)
    for label, color, width in legend:
        ET.SubElement(root, 'rect', x=str(x), y='495', width='16', height='16', rx='3', fill=color,
                      stroke='#a87418' if label == 'ISO key' else '#acbac0' if label == 'No entry' else color)
        text(root, x+24, 509, label, 17, '#334751')
        x += width
    ET.ElementTree(root).write(Path(__file__).with_name(f'{filename}.svg'), encoding='utf-8', xml_declaration=True)


def pairs(inputs, outputs):
    return dict(zip(inputs, outputs, strict=True))


greek = pairs('abdefghijklmnopqrstuwxyz', 'αβδεφγηιθκλμνοπχρστυωξψζ')
indices = '0123456789()+-='
BANKS = {
    'B-symbols': ('B   /   Symbols (1dk)   ·   after AltGr + ISO',
                  pairs('.aodDtTcrmsp7&<>~-', '·ªºðÐþÞ©®™§¶„‚←→≈−')),
    'B2-symbols': ('B2   /   Symbols (1dk)   ·   after AltGr + ISO',
                   pairs('.aodDtTcrmsp7&<>~-12x/[]{}+', '·ªºðÐþÞ©®™§¶…•←→≈−†‡×÷≤≥≰≱±')),
    'C-symbols': ('C   /   Symbols (1dk)   ·   after Shift + AltGr + ISO',
                  pairs('[]{}-_.dDtT0sb', '“”‘’–—…ðÐþÞ°§•')),
    'D-open': ('D   /   Open   ·   after AltGr + ISO', pairs("'2,[<?!", '‘“„«‹¿¡')),
    'D-close': ('D   /   Close   ·   after Shift + AltGr + ISO', pairs("'2,[<?!ao", '’”“»›?!ªº')),
    'E-raised': ('E   /   Raised   ·   after AltGr + ISO', pairs(indices + '.', '⁰¹²³⁴⁵⁶⁷⁸⁹⁽⁾⁺⁻⁼·')),
    'E-lowered': ('E   /   Lowered   ·   after Shift + AltGr + ISO', pairs(indices, '₀₁₂₃₄₅₆₇₈₉₍₎₊₋₌')),
    'Greek': ('Greek   /   after the Greek prefix   ·   Space → µ',
              greek | {k.upper(): v.upper() for k, v in greek.items()}),
}


if __name__ == '__main__':
    for key, (title, tokens) in PLANS.items():
        chart(key, title, tokens)
    for key, (title, cells) in BANKS.items():
        draw(key, title, cells, next_key=True)
