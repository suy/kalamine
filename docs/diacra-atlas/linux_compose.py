"""Render the appendix from explicit two-keysym rules in the stock en_US Compose file."""
import ast
import re
from pathlib import Path

from render import draw

SOURCE = Path('/usr/share/X11/locale/en_US.UTF-8/Compose')
DEAD = 'circumflex caron acute grave diaeresis tilde cedilla ogonek abovering greek abovedot doubleacute macron stroke'.split()
# X11 names for US punctuation, in ASCII order (letters/digits name themselves).
PUNCT = dict(zip('!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~', '''exclam quotedbl numbersign dollar
percent ampersand apostrophe parenleft parenright asterisk plus comma minus period slash colon
semicolon less equal greater question at bracketleft backslash bracketright asciicircum
underscore grave braceleft bar braceright asciitilde'''.split(), strict=True))
RULE = re.compile(r'^<dead_(\w+)>\s+<(\w+)>\s*:\s*("(?:[^"\\]|\\.)*")')


def main():
    tables = {name: {} for name in DEAD}
    for line in SOURCE.read_text(encoding='utf-8').splitlines():
        match = RULE.match(line)
        if match and match[1] in tables:
            tables[match[1]][match[2]] = ast.literal_eval(match[3])
    for name, table in tables.items():
        cells = {}
        for code in range(33, 127):
            char = chr(code)
            if (sym := PUNCT.get(char, char)) in table:
                cells[char] = table[sym]
        heading = (f"Linux   /   dead_{name}      ·      Space → {table['space']}"
                   f"      ·      repeat → {table['dead_' + name]}")
        draw(f'linux-{name}', heading, cells, next_key=True)


if __name__ == '__main__':
    main()
