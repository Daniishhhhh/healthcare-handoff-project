"""What of a piece of text a reader can see."""

import unicodedata

# letters, symbols and marks that show as nothing and are not in a control, format or
# space category
_BLANK = frozenset(map(chr, [
    0x034F, 0x115F, 0x1160, 0x17B4, 0x17B5, 0x180B, 0x180C, 0x180D, 0x180F, 0x2800, 0x3164,
    0xFFA0, *range(0xFE00, 0xFE10), *range(0xE0100, 0xE01F0)]))


def visible_length(text: str) -> int:
    """Characters that show: no spaces, control or format characters, or blank look-alikes.

    Combining marks count, as the vowel signs of many scripts are marks, but not in a text
    that holds nothing for them to sit on."""
    shown = [unicodedata.category(c)[0] for c in text
             if unicodedata.category(c)[0] not in "CZ" and c not in _BLANK]
    return len(shown) if any(kind != "M" for kind in shown) else 0
