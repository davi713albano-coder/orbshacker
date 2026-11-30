"""
clyde_art.py – Ícone oficial do Discord (Clyde) animado em Pixel-Art 2D TrueColor.

Frames pré-rasterizados do SVG oficial (viewBox 0 0 127.14 96.36) em 24x24 pixels
(12 linhas de terminal usando blocos duplos ▀/▄/█) com cache em memória.
"""

from __future__ import annotations

from rich.text import Text

BLURPLE = "#5865F2"
BLURPLE_LIGHT = "#7983F5"

_BASE_ROWS: tuple[tuple[str | None, ...], ...] = (
    (None, None, None, None, '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', '#6874fc', None, None, None, None),
    (None, None, '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', '#6672fa', None, None),
    (None, '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', '#6571f9', None),
    (None, '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', '#646ff8', None),
    ('#626ef7', '#626ef7', '#626ef7', '#626ef7', '#626ef7', '#626ef7', '#626ef7', '#626ef7', '#737ef8', '#717cf8', '#626ef7', '#626ef7', '#626ef7', '#626ef7', '#717cf8', '#737ef8', '#626ef7', '#626ef7', '#626ef7', '#626ef7', '#626ef7', '#626ef7', '#626ef7', '#626ef7'),
    ('#616df6', '#616df6', '#616df6', '#616df6', '#616df6', '#7782f7', '#b2b8fb', '#e9eafe', '#ffffff', '#d3d6fc', '#959df9', '#9ca4f9', '#9ca4f9', '#959df9', '#d3d6fc', '#ffffff', '#e9eafe', '#b5bbfb', '#7782f7', '#616df6', '#616df6', '#616df6', '#616df6', '#616df6'),
    ('#606bf5', '#606bf5', '#606bf5', '#606bf5', '#6f79f6', '#f5f6fe', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#f5f6fe', '#6f79f6', '#606bf5', '#606bf5', '#606bf5', '#606bf5'),
    ('#5e6af4', '#5e6af4', '#5e6af4', '#5e6af4', '#c3c7fb', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#c3c7fb', '#5e6af4', '#5e6af4', '#5e6af4', '#5e6af4'),
    ('#5d68f2', '#5d68f2', '#5d68f2', '#747df4', '#fcfdff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#fcfdff', '#747df4', '#5d68f2', '#5d68f2', '#5d68f2'),
    ('#5c67f1', '#5c67f1', '#5c67f1', '#b5baf9', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#b5baf9', '#5c67f1', '#5c67f1', '#5c67f1'),
    ('#5a66f0', '#5a66f0', '#5a66f0', '#edeefd', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#e5e7fd', '#f5f5fe', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#f5f5fe', '#e5e7fd', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#edeefd', '#5a66f0', '#5a66f0', '#5a66f0'),
    ('#5964ef', '#5964ef', '#7881f2', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#acb2f7', '#5964ef', '#636ef0', '#e2e4fc', '#ffffff', '#ffffff', '#e2e4fc', '#636ef0', '#5964ef', '#acb2f7', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#7881f2', '#5964ef', '#5964ef'),
    ('#5863ee', '#5863ee', '#979ef4', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#6d76f0', '#5863ee', '#5863ee', '#acb1f6', '#ffffff', '#ffffff', '#aeb3f7', '#5863ee', '#5863ee', '#6d76f0', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#979ef4', '#5863ee', '#5863ee'),
    ('#5761ed', '#5761ed', '#abb0f6', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#848bf2', '#5761ed', '#5761ed', '#c3c6f9', '#ffffff', '#ffffff', '#c3c6f9', '#5761ed', '#5761ed', '#848bf2', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#abb0f6', '#5761ed', '#5761ed'),
    ('#5560ec', '#5560ec', '#bfc3f8', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#eff0fd', '#9da3f4', '#b5b9f7', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#b5b9f7', '#9aa1f4', '#eff0fd', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#bdc1f8', '#5560ec', '#5560ec'),
    ('#545feb', '#545feb', '#bfc3f8', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#bfc3f8', '#545feb', '#545feb'),
    ('#535de9', '#535de9', '#acb1f4', '#ffffff', '#ffffff', '#ffffff', '#f7f7fe', '#c9ccf8', '#fcfcff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#fcfcff', '#c9ccf8', '#f7f7fe', '#ffffff', '#ffffff', '#ffffff', '#acb1f4', '#535de9', '#535de9'),
    ('#515ce8', '#515ce8', '#5661e9', '#adb3f4', '#fafafe', '#ffffff', '#ffffff', '#d9dbfa', '#747ded', '#878fef', '#a5abf3', '#bbbff6', '#bbbff6', '#a5abf3', '#878fef', '#747ded', '#d9dbfa', '#ffffff', '#ffffff', '#fcfcff', '#adb3f4', '#5661e9', '#515ce8', '#515ce8'),
    ('#505ae7', '#505ae7', '#505ae7', '#505ae7', '#6971ea', '#b8bcf5', '#f7f7fe', '#e4e5fb', '#535de7', '#505ae7', '#505ae7', '#505ae7', '#505ae7', '#505ae7', '#505ae7', '#535de7', '#e4e5fb', '#f7f7fe', '#b8bcf5', '#6971ea', '#505ae7', '#505ae7', '#505ae7', '#505ae7'),
    ('#4f59e6', '#4f59e6', '#4f59e6', '#4f59e6', '#4f59e6', '#4f59e6', '#5761e7', '#626be9', '#4f59e6', '#4f59e6', '#4f59e6', '#4f59e6', '#4f59e6', '#4f59e6', '#4f59e6', '#4f59e6', '#626be9', '#5761e7', '#4f59e6', '#4f59e6', '#4f59e6', '#4f59e6', '#4f59e6', '#4f59e6'),
    (None, '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', '#4d58e5', None),
    (None, '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', '#4c56e4', None),
    (None, None, '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', '#4b55e3', None, None),
    (None, None, None, None, '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', '#4a54e2', None, None, None, None),
)

_FRAME_DIFFS: dict[str, dict[int, tuple[str | None, ...]]] = {
    'half': {
        10: ('#5a66f0', '#5a66f0', '#5a66f0', '#edeefd', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#edeefd', '#5a66f0', '#5a66f0', '#5a66f0'),
        11: ('#5964ef', '#5964ef', '#7881f2', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#7881f2', '#5964ef', '#5964ef'),
        12: ('#5863ee', '#5863ee', '#979ef4', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#8c94f3', '#5d68ef', '#6872f0', '#c0c4f9', '#ffffff', '#ffffff', '#c3c7f9', '#6872f0', '#5d68ef', '#8c94f3', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#979ef4', '#5863ee', '#5863ee'),
        13: ('#5761ed', '#5761ed', '#abb0f6', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#b6baf7', '#848bf2', '#8e95f3', '#dadcfb', '#ffffff', '#ffffff', '#dadcfb', '#9197f3', '#848bf2', '#b6baf7', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#abb0f6', '#5761ed', '#5761ed'),
        14: ('#5560ec', '#5560ec', '#bfc3f8', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#bdc1f8', '#5560ec', '#5560ec'),
    },
    'closed': {
        10: ('#5a66f0', '#5a66f0', '#5a66f0', '#edeefd', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#edeefd', '#5a66f0', '#5a66f0', '#5a66f0'),
        11: ('#5964ef', '#5964ef', '#7881f2', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#7881f2', '#5964ef', '#5964ef'),
        12: ('#5863ee', '#5863ee', '#979ef4', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#e8e9fd', '#cbcefa', '#d3d6fa', '#f7f8fe', '#ffffff', '#ffffff', '#f7f8fe', '#d3d6fa', '#cbcefa', '#e5e7fc', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#979ef4', '#5863ee', '#5863ee'),
        13: ('#5761ed', '#5761ed', '#abb0f6', '#ffffff', '#ffffff', '#ffffff', '#fafafe', '#8e95f3', '#747cf0', '#7c84f1', '#b8bcf7', '#ffffff', '#ffffff', '#b8bcf7', '#7c84f1', '#747cf0', '#8e95f3', '#fafafe', '#ffffff', '#ffffff', '#ffffff', '#abb0f6', '#5761ed', '#5761ed'),
        14: ('#5560ec', '#5560ec', '#bfc3f8', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#bdc1f8', '#5560ec', '#5560ec'),
    },
    'look_right': {
        10: ('#5a66f0', '#5a66f0', '#5a66f0', '#edeefd', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#e5e7fd', '#f7f8fe', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#f5f5fe', '#eaecfd', '#ffffff', '#ffffff', '#ffffff', '#edeefd', '#5a66f0', '#5a66f0', '#5a66f0'),
        11: ('#5964ef', '#5964ef', '#7881f2', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#9fa5f6', '#5964ef', '#6973f0', '#eff0fe', '#ffffff', '#ffffff', '#d8dbfb', '#5e69f0', '#5964ef', '#c1c5f9', '#ffffff', '#ffffff', '#ffffff', '#7881f2', '#5964ef', '#5964ef'),
        12: ('#5863ee', '#5863ee', '#979ef4', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#5b65ee', '#5863ee', '#5863ee', '#b9bdf8', '#ffffff', '#ffffff', '#99a0f5', '#5863ee', '#5863ee', '#7a83f1', '#ffffff', '#ffffff', '#ffffff', '#979ef4', '#5863ee', '#5863ee'),
        13: ('#5761ed', '#5761ed', '#abb0f6', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#717af0', '#5761ed', '#5761ed', '#d2d5fa', '#ffffff', '#ffffff', '#b0b5f7', '#5761ed', '#5761ed', '#939af3', '#ffffff', '#ffffff', '#ffffff', '#abb0f6', '#5761ed', '#5761ed'),
        14: ('#5560ec', '#5560ec', '#bfc3f8', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#e7e9fc', '#9aa1f4', '#b7bcf7', '#ffffff', '#ffffff', '#ffffff', '#fcfdff', '#adb2f6', '#9fa6f4', '#eff0fd', '#ffffff', '#ffffff', '#ffffff', '#bdc1f8', '#5560ec', '#5560ec'),
    },
    'wink': {
        10: ('#5a66f0', '#5a66f0', '#5a66f0', '#edeefd', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#e5e7fd', '#f5f5fe', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#edeefd', '#5a66f0', '#5a66f0', '#5a66f0'),
        11: ('#5964ef', '#5964ef', '#7881f2', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#acb2f7', '#5964ef', '#636ef0', '#e2e4fc', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#7881f2', '#5964ef', '#5964ef'),
        12: ('#5863ee', '#5863ee', '#979ef4', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#6d76f0', '#5863ee', '#5863ee', '#acb1f6', '#ffffff', '#ffffff', '#f7f8fe', '#d3d6fa', '#cbcefa', '#e5e7fc', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#979ef4', '#5863ee', '#5863ee'),
        13: ('#5761ed', '#5761ed', '#abb0f6', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#848bf2', '#5761ed', '#5761ed', '#c3c6f9', '#ffffff', '#ffffff', '#b8bcf7', '#7c84f1', '#747cf0', '#8e95f3', '#fafafe', '#ffffff', '#ffffff', '#ffffff', '#abb0f6', '#5761ed', '#5761ed'),
        14: ('#5560ec', '#5560ec', '#bfc3f8', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#eff0fd', '#9da3f4', '#b5b9f7', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#ffffff', '#bdc1f8', '#5560ec', '#5560ec'),
    },
}


_ASCII_FALLBACK: dict[str, list[tuple[str, str]]] = {
    "open": [
        ("    .--------------.    ", BLURPLE),
        ("  .'                '.  ", BLURPLE),
        (" /    ___      ___    \\ ", BLURPLE),
        ("|    ( O )    ( O )    |", BLURPLE),
        ("|                      |", BLURPLE),
        (" \\    '----------'    / ", BLURPLE),
        ("  '.   ''      ''   .'  ", BLURPLE),
        ("    ''            ''    ", BLURPLE_LIGHT),
    ],
    "closed": [
        ("    .--------------.    ", BLURPLE),
        ("  .'                '.  ", BLURPLE),
        (" /                    \\ ", BLURPLE),
        ("|     ---      ---     |", BLURPLE),
        ("|                      |", BLURPLE),
        (" \\    '----------'    / ", BLURPLE),
        ("  '.   ''      ''   .'  ", BLURPLE),
        ("    ''            ''    ", BLURPLE_LIGHT),
    ],
}

_FRAME_CACHE: dict[tuple[str, bool], Text] = {}


def _build_halfblock_text(rows: list[tuple[str | None, ...]]) -> Text:
    art = Text()
    for y in range(0, len(rows), 2):
        top_row = rows[y]
        bot_row = rows[y + 1] if y + 1 < len(rows) else (None,) * len(top_row)
        for top_col, bot_col in zip(top_row, bot_row):
            if top_col is None and bot_col is None:
                art.append(" ")
            elif top_col is not None and bot_col is None:
                art.append("▀", style=top_col)
            elif top_col is None and bot_col is not None:
                art.append("▄", style=bot_col)
            elif top_col == bot_col:
                art.append("█", style=top_col)
            else:
                art.append("▀", style=f"{top_col} on {bot_col}")
        if y + 2 < len(rows):
            art.append("\n")
    return art


def get_clyde_frame(frame: str = "open", unicode_ok: bool = True) -> Text:
    """Retorna o frame pré-renderizado e cacheado do ícone do Discord."""
    key = (frame, unicode_ok)
    cached = _FRAME_CACHE.get(key)
    if cached is not None:
        return cached

    if unicode_ok:
        rows = list(_BASE_ROWS)
        for y, row in _FRAME_DIFFS.get(frame, {}).items():
            rows[y] = row
        art = _build_halfblock_text(rows)
    else:
        fallback_key = "closed" if frame in ("closed", "wink") else "open"
        art = Text()
        lines = _ASCII_FALLBACK[fallback_key]
        for idx, (line, color) in enumerate(lines):
            art.append(line, style=f"bold {color}")
            if idx < len(lines) - 1:
                art.append("\n")

    _FRAME_CACHE[key] = art
    return art


def get_clyde_frame_name(elapsed: float, has_completed: bool = False) -> str:
    """Escolhe o frame atual de forma sutil e orgânica (ciclo de 11,5s)."""
    t = elapsed % 11.5
    # Piscada natural #1
    if 3.80 <= t < 3.88:
        return "half"
    if 3.88 <= t < 4.00:
        return "closed"
    if 4.00 <= t < 4.07:
        return "half"
    # Olhadinha discreta p/ direita (ou piscadinha comemorativa se missão concluiu!)
    if 7.35 <= t < 8.15:
        return "wink" if has_completed else "look_right"
    # Piscada natural #2
    if 11.15 <= t < 11.23:
        return "half"
    if 11.23 <= t < 11.35:
        return "closed"
    if 11.35 <= t < 11.42:
        return "half"
    return "open"
