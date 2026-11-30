"""
timer.py – Processo falso silencioso em segundo plano (sem janela popup).

Quando o orbshacker copia a si mesmo (ou pythonw.exe) e renomeia para o executável
do jogo, a cópia roda de forma silenciosa pelo tempo configurado (padrão: 15:05)
enquanto o cronômetro visual em tempo real é exibido direto no PowerShell.
"""

from pathlib import Path
import subprocess
import sys
import time
import tkinter as tk

WINDOW_TITLE    = "Orbshacker · Cronômetro"
WINDOW_SIZE     = "440x285"
BG_COLOR        = "#1e1f22"
CARD_COLOR      = "#2b2d31"
TEXT_COLOR      = "#f2f3f5"
ACCENT_COLOR    = "#5865f2"
GREEN_COLOR     = "#23a55a"
SECONDARY_COLOR = "#949ba4"
DONE_COLOR      = "#57f287"
STOP_COLOR      = "#da373c"
TRACK_COLOR     = "#383a40"
TIMER_MINUTES   = 15
TIMER_EXTRA_SECONDS = 5


def _spawn_self_destruct() -> None:
    """Spawn a detached command to delete faked files and directories."""
    from orbshacker import config
    if not config.AUTO_DELETE:
        return

    if getattr(sys, "frozen", False):
        exe_path = Path(sys.executable)
    else:
        exe_path = Path(sys.argv[0])

    settings_path = exe_path.parent / "settings.json"
    dir_path = exe_path.parent

    exe_str = str(exe_path).replace("/", "\\")
    settings_str = str(settings_path).replace("/", "\\")
    dir_str = str(dir_path).replace("/", "\\")

    files_to_delete = [exe_str]
    if settings_path.exists():
        files_to_delete.append(settings_str)

    if not getattr(sys, "frozen", False):
        timer_script = dir_path / "_orbshacker_timer.pyw"
        if timer_script.exists():
            files_to_delete.append(str(timer_script).replace("/", "\\"))

    manifest_path = getattr(config, "STEAM_MANIFEST_PATH", None)
    if manifest_path:
        manifest_str = str(Path(manifest_path)).replace("/", "\\")
        files_to_delete.append(manifest_str)

    files_q = " ".join(f'"{f}"' for f in files_to_delete)
    cmd_parts = [
        "ping 127.0.0.1 -n 3 > nul",
        f"del /f /q {files_q}",
        f'rmdir "{dir_str}"',
    ]
    cmd = " && ".join(cmd_parts)

    subprocess.Popen(
        cmd,
        shell=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
    )


class TimerApp:
    """Mantido para compatibilidade com testes automatizados."""

    def __init__(self, root: tk.Tk, minutes: int = 15, extra_seconds: int = 5):
        self.root: tk.Tk = root
        self.remaining = max(1, int(minutes) * 60 + int(extra_seconds))
        self._tick()

    def _tick(self) -> None:
        if self.remaining > 0:
            self.remaining -= 1
            self.root.after(1000, self._tick)
        else:
            self.trigger_self_destruction()

    def trigger_self_destruction(self) -> None:
        from orbshacker import config
        if not config.AUTO_DELETE:
            return
        _spawn_self_destruct()
        self.root.destroy()
        sys.exit(0)


def run_timer(minutes: int = 15, extra_seconds: int | None = None) -> None:
    """Executa o processo falso de forma 100% silenciosa (sem abrir janela)."""
    from orbshacker import config

    if extra_seconds is None:
        extra_seconds = getattr(config, "TIMER_EXTRA_SECONDS", 5)

    total_seconds = max(1, int(minutes) * 60 + int(extra_seconds))
    end_time = time.monotonic() + total_seconds

    try:
        while True:
            remaining = end_time - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(1.0, remaining))
    except KeyboardInterrupt:
        sys.exit(0)

    if config.AUTO_DELETE:
        _spawn_self_destruct()
    sys.exit(0)
