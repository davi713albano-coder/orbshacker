#!/usr/bin/env python3
"""
Backward-compatible entry point.

Usage:
    python orbshacker.py         (main menu)
    python -m orbshacker         (package-style)

When launched with --timer-mode (by a renamed copy of itself),
it runs the 15-minute timer instead of the main menu.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

# ── Safety: redirect stdio to devnull when running without a console ──────────
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")
if sys.stdin is None:
    sys.stdin = open(os.devnull, "r")


def is_faked_game() -> bool:
    """Check if the currently running executable/script is a faked game copy."""
    if getattr(sys, "frozen", False):
        name = Path(sys.executable).name.lower()
        # Accept orbshacker.exe, orbshacker(1).exe, orbshacker-v2.3.2.exe, etc. as the main app
        return not name.startswith("orbshacker")
    else:
        name = Path(sys.argv[0]).name.lower()
        return name not in ("orbshacker.py", "__main__.py") and "pytest" not in name


def _hide_console_if_present() -> None:
    """Garante que processos falsos de jogos nunca exibam janela de console."""
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.kernel32.FreeConsole()
        except Exception:
            pass


def _configure_pretty_console(kernel32) -> None:
    """Configura fonte moderna (Cascadia Mono/Consolas), tamanho sem barra de rolagem
    e paleta escura estilo Windows Terminal para quando abrir via duplo clique."""
    import ctypes
    from ctypes import wintypes

    STD_OUTPUT_HANDLE = -11
    h_out = kernel32.GetStdHandle(STD_OUTPUT_HANDLE)
    if not h_out or h_out == -1:
        return

    # 1. Fonte TrueType moderna (suporta '❯' e blocos 2D perfeitamente)
    class COORD(ctypes.Structure):
        _fields_ = [("X", ctypes.c_short), ("Y", ctypes.c_short)]

    class CONSOLE_FONT_INFOEX(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.ULONG),
            ("nFont", wintypes.DWORD),
            ("dwFontSize", COORD),
            ("FontFamily", wintypes.UINT),
            ("FontWeight", wintypes.UINT),
            ("FaceName", wintypes.WCHAR * 32),
        ]

    for face in ("Cascadia Mono", "Consolas"):
        font = CONSOLE_FONT_INFOEX()
        font.cbSize = ctypes.sizeof(CONSOLE_FONT_INFOEX)
        font.dwFontSize = COORD(0, 18)
        font.FontFamily = 54  # FF_MODERN | FIXED_PITCH
        font.FontWeight = 400
        font.FaceName = face
        if kernel32.SetCurrentConsoleFontEx(h_out, False, ctypes.byref(font)):
            break

    # 2. Cores escuras estilo Windows Terminal (#0C0C0C) + tamanho exato (sem barra de rolagem!)
    class SMALL_RECT(ctypes.Structure):
        _fields_ = [
            ("Left", ctypes.c_short),
            ("Top", ctypes.c_short),
            ("Right", ctypes.c_short),
            ("Bottom", ctypes.c_short),
        ]

    class CONSOLE_SCREEN_BUFFER_INFOEX(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.ULONG),
            ("dwSize", COORD),
            ("dwCursorPosition", COORD),
            ("wAttributes", wintypes.WORD),
            ("srWindow", SMALL_RECT),
            ("dwMaximumWindowSize", COORD),
            ("wPopupAttributes", wintypes.WORD),
            ("bFullscreenSupported", wintypes.BOOL),
            ("ColorTable", wintypes.DWORD * 16),
        ]

    cols, rows = 98, 29
    csbi = CONSOLE_SCREEN_BUFFER_INFOEX()
    csbi.cbSize = ctypes.sizeof(CONSOLE_SCREEN_BUFFER_INFOEX)
    if kernel32.GetConsoleScreenBufferInfoEx(h_out, ctypes.byref(csbi)):
        max_w = max(80, min(cols, csbi.dwMaximumWindowSize.X or cols))
        max_h = max(25, min(rows, csbi.dwMaximumWindowSize.Y or rows))
        csbi.ColorTable[0] = 0x000C0C0C  # Fundo escuro (#0C0C0C)
        csbi.ColorTable[7] = 0x00F2F3F5  # Texto claro (#F2F3F5)
        kernel32.SetConsoleScreenBufferInfoEx(h_out, ctypes.byref(csbi))
        # Redimensiona janela -> buffer igualado para eliminar a barra de rolagem cinza
        tiny = SMALL_RECT(0, 0, 1, 1)
        kernel32.SetConsoleWindowInfo(h_out, True, ctypes.byref(tiny))
        kernel32.SetConsoleScreenBufferSize(h_out, COORD(max_w, max_h))
        win = SMALL_RECT(0, 0, max_w - 1, max_h - 1)
        kernel32.SetConsoleWindowInfo(h_out, True, ctypes.byref(win))


def show_console() -> None:
    """Allocate and show a styled Windows console window (works without admin)."""
    if sys.platform == "win32":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            allocated = False
            if not kernel32.GetConsoleWindow():
                if not kernel32.AttachConsole(-1):
                    kernel32.AllocConsole()
                    allocated = True
                sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace")
                sys.stderr = open("CONOUT$", "w", encoding="utf-8", errors="replace")
                sys.stdin = open("CONIN$", "r", encoding="utf-8", errors="replace")
            try:
                kernel32.SetConsoleOutputCP(65001)
                kernel32.SetConsoleCP(65001)
                kernel32.SetConsoleTitleW("Orbshacker BR")
                if allocated:
                    _configure_pretty_console(kernel32)
            except Exception:
                pass
        except Exception:
            pass


if __name__ == "__main__":
    if is_faked_game() or "--timer-mode" in sys.argv:
        _hide_console_if_present()
        from orbshacker.timer import run_timer
        from orbshacker import config
        try:
            idx = sys.argv.index("--timer-mode")
            minutes = int(sys.argv[idx + 1])
            extra_seconds = 0
        except (ValueError, IndexError):
            minutes = config.TIMER_MINUTES
            extra_seconds = config.TIMER_EXTRA_SECONDS
        run_timer(minutes, extra_seconds=extra_seconds)
    else:
        show_console()
        from orbshacker.main import main
        from orbshacker.ui import print_color, Colors

        try:
            main()
        except KeyboardInterrupt:
            print_color("\n\n[!] Interrupted", Colors.YELLOW)
            sys.exit(0)
        except Exception as e:
            print_color(f"\n[ERROR] Fatal error: {e}", Colors.RED, bold=True)
            import traceback
            traceback.print_exc()
            input("\nPress Enter to exit...")
            sys.exit(1)
