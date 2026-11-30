from pathlib import Path
# ╔═══════════════════════════════════════════════════════════╗
# ║             ORBSHACKER – USER SETTINGS                   ║
# ║  Edit values here. The app reads from this file.         ║
# ╚═══════════════════════════════════════════════════════════╝

# ── Destination folder for faked executables (defaults to Desktop) ──
CHOSEN_FOLDER = Path.home() / "Desktop"

# ── Automatically delete faked executables and processes on exit ──
AUTO_DELETE = False

# ── Duração do cronômetro (padrão: 15:05) ──
TIMER_MINUTES = 15
TIMER_EXTRA_SECONDS = 5
