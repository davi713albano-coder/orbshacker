#!/usr/bin/env python3
"""
Backward-compatible entry point.

Usage:
    python orbshacker.py         (main menu)
    python -m orbshacker         (package-style)

When launched with --timer-mode (by a renamed copy of itself),
it runs the 15-minute timer instead of the main menu.
"""

import sys
import os
from pathlib import Path

# ── Safety: redirect stdio to devnull when running without a console ──────────
# PyInstaller --noconsole (or pythonw) sets sys.stdout/stderr/stdin to None.
# Redirect to devnull so print() / input() don't crash the whole app.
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
        # Accept orbshacker.exe, orbshacker(1).exe, orbshacker-v2.3.1.exe, etc. as the main app
        return not name.startswith("orbshacker")
    else:
        name = Path(sys.argv[0]).name.lower()
        return name not in ("orbshacker.py", "__main__.py") and "pytest" not in name


def show_console() -> None:
    """Allocate and show a Windows console window with UTF-8 & VT100 enabled."""
    if sys.platform == "win32":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            if not kernel32.GetConsoleWindow():
                if not kernel32.AttachConsole(-1):
                    kernel32.AllocConsole()

                # Force UTF-8 code page and friendly title for double-clicked .exe
                try:
                    kernel32.SetConsoleOutputCP(65001)
                    kernel32.SetConsoleCP(65001)
                    kernel32.SetConsoleTitleW("Orbshacker BR")
                except Exception:
                    pass

                # Reopen standard streams
                sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace")
                sys.stderr = open("CONOUT$", "w", encoding="utf-8", errors="replace")
                sys.stdin = open("CONIN$", "r", encoding="utf-8", errors="replace")
        except Exception:
            pass


if __name__ == "__main__":
    if is_faked_game() or "--timer-mode" in sys.argv:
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
