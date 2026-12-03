"""
timer.py – Processo falso com janela GUI leve para detecção garantida no Discord.

Quando o orbshacker copia a si mesmo (ou pythonw.exe) e renomeia para o executável
do jogo, a cópia abre uma janela compacta (Tkinter) pelo tempo configurado
(padrão: 15:05). No Windows, o detector de jogos do Discord exige uma janela
visível (HWND) para reconhecer o processo e contar o progresso das Missões de Orbs.
"""

from pathlib import Path
import subprocess
import sys
import time
import tkinter as tk

WINDOW_TITLE    = "Orbshacker · Cronômetro"
WINDOW_SIZE     = "380x210"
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
    """Janela leve do processo simulado (necessária para o Discord detectar o jogo)."""

    def __init__(
        self,
        root: tk.Tk,
        minutes: int = 15,
        extra_seconds: int = 5,
        game_name: str | None = None,
    ):
        self.root: tk.Tk = root
        self.game_name = game_name or WINDOW_TITLE
        self.remaining = max(1, int(minutes) * 60 + int(extra_seconds))

        title = f"{game_name} · Orbshacker" if game_name else WINDOW_TITLE
        self.root.title(title)
        self.root.geometry(WINDOW_SIZE)
        self.root.resizable(False, False)
        self.root.configure(bg=BG_COLOR)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        top_bar = tk.Frame(root, bg=ACCENT_COLOR, height=4)
        top_bar.pack(fill="x", side="top")

        self.title_label = tk.Label(
            root,
            text=self.game_name,
            font=("Segoe UI", 11, "bold"),
            fg=TEXT_COLOR,
            bg=BG_COLOR,
        )
        self.title_label.pack(pady=(16, 4))

        m, s = divmod(self.remaining, 60)
        self.timer_label = tk.Label(
            root,
            text=f"{m:02d}:{s:02d}",
            font=("Consolas", 46, "bold"),
            fg=TEXT_COLOR,
            bg=BG_COLOR,
        )
        self.timer_label.pack(expand=True)

        self.status_label = tk.Label(
            root,
            text="Ativo para o Discord detectar · pode minimizar",
            font=("Segoe UI", 9),
            fg=SECONDARY_COLOR,
            bg=BG_COLOR,
        )
        self.status_label.pack(side="bottom", pady=(0, 14))

        self._tick()

    def _on_close(self) -> None:
        self.trigger_self_destruction()

    def _tick(self) -> None:
        m, s = divmod(max(0, self.remaining), 60)
        self.timer_label.config(text=f"{m:02d}:{s:02d}")
        if self.remaining > 0:
            self.remaining -= 1
            self.root.after(1000, self._tick)
        else:
            self.timer_label.config(text="00:00", fg=DONE_COLOR)
            self.status_label.config(text="Missão concluída!", fg=DONE_COLOR)
            self.root.update()
            self.trigger_self_destruction()

    def trigger_self_destruction(self) -> None:
        from orbshacker import config
        if config.AUTO_DELETE:
            _spawn_self_destruct()
        try:
            self.root.destroy()
        except Exception:
            pass
        sys.exit(0)


def _run_headless_fallback(total_seconds: int) -> None:
    """Fallback sem GUI caso o ambiente não tenha display disponível."""
    from orbshacker import config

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


def run_timer(
    minutes: int = 15,
    extra_seconds: int | None = None,
    game_name: str | None = None,
) -> None:
    """Executa o processo falso com janela GUI visível para detecção no Discord."""
    from orbshacker import config

    if extra_seconds is None:
        extra_seconds = getattr(config, "TIMER_EXTRA_SECONDS", 5)
    if game_name is None:
        game_name = getattr(config, "GAME_NAME", None)
    if not game_name and getattr(sys, "frozen", False):
        game_name = Path(sys.executable).stem

    total_seconds = max(1, int(minutes) * 60 + int(extra_seconds))
    try:
        root = tk.Tk()
        TimerApp(root, minutes=minutes, extra_seconds=extra_seconds, game_name=game_name)
        root.mainloop()
    except tk.TclError:
        _run_headless_fallback(total_seconds)
