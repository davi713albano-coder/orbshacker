"""
faker.py – GameFaker class, manual_mode, and fake game executable launching.

In frozen (.exe) mode:   copies orbshacker.exe itself → GameName.exe (GUI timer window)
In source mode:          copies pythonw.exe → GameName.exe + _orbshacker_timer.pyw (GUI timer window)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from . import config
from .path_utils import sanitize_relative_path
from .ui import (
    BLURPLE,
    DISCORD_GREEN,
    Colors,
    ask_confirm,
    clear_screen,
    loading_animation,
    pause,
    print_boxed_title,
    print_error,
    print_info,
    print_success,
    print_summary_card,
    print_warning,
    prompt_text,
)

# Worker com janela GUI leve para modo código-fonte: no Windows, o detector de jogos
# do Discord exige uma janela visível (HWND) para reconhecer o processo e contar Orbs.
_TIMER_PYW_CODE = '''\
import sys
import time
import subprocess
import tkinter as tk
from pathlib import Path

# Baked configurations
AUTO_DELETE = False
TIMER_MINUTES = 15
TIMER_EXTRA_SECONDS = 5
STEAM_MANIFEST_PATH = None
GAME_NAME = None


def trigger_self_destruction():
    exe_path = Path(sys.executable)
    script_path = Path(sys.argv[0])
    dir_path = exe_path.parent

    exe_str = str(exe_path).replace("/", "\\\\")
    script_str = str(script_path).replace("/", "\\\\")
    dir_str = str(dir_path).replace("/", "\\\\")

    cmd_parts = [
        "ping 127.0.0.1 -n 3 > nul",
        f'del /f /q "{exe_str}" "{script_str}"',
    ]
    if STEAM_MANIFEST_PATH:
        manifest_str = str(Path(STEAM_MANIFEST_PATH)).replace("/", "\\\\")
        cmd_parts.append(f'del /f /q "{manifest_str}"')
    cmd_parts.append(f'rmdir "{dir_str}"')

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
    def __init__(self, root, total_seconds, game_name):
        self.root = root
        self.remaining = max(1, int(total_seconds))
        title = f"{game_name} · Orbshacker" if game_name else "Orbshacker · Cronômetro"
        root.title(title)
        root.geometry("380x210")
        root.resizable(False, False)
        root.configure(bg="#1e1f22")
        root.protocol("WM_DELETE_WINDOW", self._finish)

        top_bar = tk.Frame(root, bg="#5865f2", height=4)
        top_bar.pack(fill="x", side="top")

        tk.Label(
            root,
            text=game_name or Path(sys.executable).stem,
            font=("Segoe UI", 11, "bold"),
            fg="#f2f3f5",
            bg="#1e1f22",
        ).pack(pady=(16, 4))

        m, s = divmod(self.remaining, 60)
        self.label = tk.Label(
            root,
            text=f"{m:02d}:{s:02d}",
            font=("Consolas", 46, "bold"),
            fg="#f2f3f5",
            bg="#1e1f22",
        )
        self.label.pack(expand=True)

        self.status = tk.Label(
            root,
            text="Ativo para o Discord detectar · pode minimizar",
            font=("Segoe UI", 9),
            fg="#949ba4",
            bg="#1e1f22",
        )
        self.status.pack(side="bottom", pady=(0, 14))
        self._tick()

    def _tick(self):
        m, s = divmod(max(0, self.remaining), 60)
        self.label.config(text=f"{m:02d}:{s:02d}")
        if self.remaining > 0:
            self.remaining -= 1
            self.root.after(1000, self._tick)
        else:
            self.label.config(text="00:00", fg="#57f287")
            self.status.config(text="Missão concluída!", fg="#57f287")
            self.root.update()
            self._finish()

    def _finish(self):
        if AUTO_DELETE:
            trigger_self_destruction()
        try:
            self.root.destroy()
        except Exception:
            pass
        sys.exit(0)


def main():
    total_seconds = max(1, int(TIMER_MINUTES) * 60 + int(TIMER_EXTRA_SECONDS))
    game_name = GAME_NAME or Path(sys.executable).stem
    try:
        root = tk.Tk()
        TimerApp(root, total_seconds, game_name)
        root.mainloop()
    except tk.TclError:
        end_time = time.monotonic() + total_seconds
        try:
            while True:
                remaining = end_time - time.monotonic()
                if remaining <= 0:
                    break
                time.sleep(min(1.0, remaining))
        except KeyboardInterrupt:
            sys.exit(0)
        if AUTO_DELETE:
            trigger_self_destruction()
        sys.exit(0)


if __name__ == "__main__":
    main()
'''


def _is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def _find_source_exe() -> Path:
    """Find the executable to copy for fake game processes."""
    if _is_frozen():
        return Path(sys.executable)

    base_dir = Path(sys.base_prefix)
    pythonw = base_dir / "pythonw.exe"
    if pythonw.exists():
        return pythonw
    python = base_dir / "python.exe"
    if python.exists():
        return python

    pythonw_fallback = Path(sys.executable).parent / "pythonw.exe"
    if pythonw_fallback.exists():
        return pythonw_fallback
    return Path(sys.executable)


class GameFaker:
    def __init__(self):
        self._frozen = _is_frozen()
        self._source_exe = _find_source_exe()
        self._created_files: list[Path] = []
        self._created_dirs: list[Path] = []
        self._processes: list[subprocess.Popen] = []
        self._sessions: list[dict[str, Any]] = []

    @property
    def chosen_path(self) -> Path:
        return config.CHOSEN_FOLDER

    def register_created_file(self, path: Path) -> None:
        """Register a file to be deleted on cleanup."""
        self._created_files.append(Path(path))

    def register_parent_dirs(self, path: Path, limit_dir: Path) -> None:
        """Register parent directories of *path* up to *limit_dir* to check for deletion on cleanup."""
        parent = path.parent
        limit_dir_res = limit_dir.resolve()
        while parent.resolve() != limit_dir_res and parent != parent.parent:
            if parent not in self._created_dirs:
                self._created_dirs.append(parent)
            parent = parent.parent

    def copy_exe_to(self, target_path: Path, game_name: str | None = None) -> None:
        """Copy the faker executable to *target_path*."""
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self._source_exe, target_path)
        self.register_created_file(target_path)

        target_path_str = str(target_path).replace("\\", "/")
        if "steamapps/common" in target_path_str:
            parts = target_path_str.split("steamapps/common")
            limit_dir = Path(parts[0] + "steamapps/common")
        else:
            limit_dir = self.chosen_path

        self.register_parent_dirs(target_path, limit_dir)

        target_config = {
            "CHOSEN_FOLDER": str(config.CHOSEN_FOLDER).replace("\\", "/"),
            "AUTO_DELETE": config.AUTO_DELETE,
            "TIMER_MINUTES": config.TIMER_MINUTES,
            "TIMER_EXTRA_SECONDS": config.TIMER_EXTRA_SECONDS,
        }
        manifest_path = getattr(config, "STEAM_MANIFEST_PATH", None)
        if manifest_path:
            target_config["STEAM_MANIFEST_PATH"] = str(manifest_path).replace("\\", "/")
        if game_name:
            target_config["GAME_NAME"] = str(game_name)

        if self._frozen:
            try:
                json_data = json.dumps(target_config).encode("utf-8")
                marker = b"__ORBSHACKER_BAKED_CONFIG__"
                with open(target_path, "ab") as f:
                    f.write(marker + json_data + marker)
            except Exception:
                pass
        else:
            timer_script = target_path.parent / "_orbshacker_timer.pyw"
            code = _TIMER_PYW_CODE
            code = code.replace("AUTO_DELETE = False", f"AUTO_DELETE = {config.AUTO_DELETE}")
            code = code.replace("TIMER_MINUTES = 15", f"TIMER_MINUTES = {config.TIMER_MINUTES}")
            code = code.replace(
                "TIMER_EXTRA_SECONDS = 5",
                f"TIMER_EXTRA_SECONDS = {config.TIMER_EXTRA_SECONDS}",
            )
            if manifest_path:
                code = code.replace(
                    "STEAM_MANIFEST_PATH = None",
                    f"STEAM_MANIFEST_PATH = {repr(str(manifest_path))}",
                )
            if game_name:
                code = code.replace(
                    "GAME_NAME = None",
                    f"GAME_NAME = {repr(str(game_name))}",
                )
            timer_script.write_text(code, encoding="utf-8")
            self.register_created_file(timer_script)

    def create_fake_game(self, exe_name: str, game_name: str | None = None) -> Path | None:
        """Create fake game executable under CHOSEN_FOLDER/<FAKE_EXE_DIR>/."""
        exe_name = sanitize_relative_path(exe_name)
        if not exe_name.lower().endswith(".exe"):
            exe_name += ".exe"
        target_path = self.chosen_path / config.FAKE_EXE_DIR / exe_name
        try:
            loading_animation(f"Preparando {exe_name.split('/')[-1]}", 0.4)
            self.copy_exe_to(target_path, game_name=game_name)
            print_success(f"Arquivo criado em: {target_path}")
            return target_path
        except Exception as e:
            print_error(f"Não foi possível criar o executável: {e}")
            print_warning("Verifique permissões da pasta ou espaço em disco.")
            return None

    def launch_executable(self, exe_path: Path, game_name: str | None = None) -> bool:
        """Launch the fake game process with a lightweight GUI window for Discord detection."""
        try:
            loading_animation("Iniciando processo do jogo para o Discord detectar", 0.4)

            if self._frozen:
                args = [str(exe_path)]
                # Limpa _PYI_* para o processo falso do jogo não depender do _MEI do orbshacker.exe
                env = os.environ.copy()
                for key in list(env.keys()):
                    if key.startswith("_PYI_") or key in ("_MEIPASS2", "TCL_LIBRARY", "TK_LIBRARY"):
                        env.pop(key, None)
            else:
                timer_script = exe_path.parent / "_orbshacker_timer.pyw"
                args = [str(exe_path), str(timer_script)]
                env = os.environ.copy()
                base_prefix = Path(sys.base_prefix)
                env["PYTHONHOME"] = str(base_prefix)

                path_parts = [str(base_prefix), env.get("PATH", "")]
                env["PATH"] = os.pathsep.join(part for part in path_parts if part)

            if sys.platform == "win32":
                DETACHED_PROCESS = 0x00000008
                proc = subprocess.Popen(
                    args,
                    env=env,
                    creationflags=DETACHED_PROCESS,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL,
                )
            else:
                proc = subprocess.Popen(
                    args,
                    env=env,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    stdin=subprocess.DEVNULL,
                    start_new_session=True,
                )

            self._processes.append(proc)
            self._sessions.append(
                {
                    "name": game_name or exe_path.stem,
                    "exe_name": exe_path.name,
                    "exe_path": exe_path,
                    "started_at": time.time(),
                    "duration_seconds": config.get_timer_total_seconds(),
                    "stopped_manually": False,
                    "process": proc,
                }
            )

            print_success(f"Processo iniciado ({config.format_timer_setting()}) — janela aberta para o Discord detectar!")
            print_info("Mantenha a janela aberta (pode minimizar) e acompanhe o cronômetro no painel.")
            return True
        except Exception as e:
            print_warning(f"Não consegui abrir automaticamente: {e}")
            print_info(f"Você pode abrir manualmente em: {exe_path}")
            return False

    def get_all_sessions(self) -> list[dict[str, Any]]:
        """Retorna sessões ativas + concluídas (excluindo encerradas manualmente), auto-organizadas."""
        now = time.time()
        items: list[dict[str, Any]] = []
        for s in self._sessions:
            if s.get("stopped_manually"):
                continue
            proc = s["process"]
            running = proc.poll() is None
            elapsed = max(0.0, now - s["started_at"])
            total = max(1, int(s["duration_seconds"]))
            remaining = max(0.0, total - elapsed) if running else 0.0
            done = (not running) or remaining <= 0
            items.append(
                {
                    **s,
                    "running": running and not done,
                    "done": done,
                    "elapsed": min(elapsed, float(total)) if done else elapsed,
                    "remaining": remaining,
                    "progress": 1.0 if done else min(1.0, elapsed / total),
                }
            )
        # Auto-organização: rodando primeiro (menor tempo restante no topo), concluídos depois
        items.sort(key=lambda x: (0 if x["running"] else 1, x["remaining"], x["name"].lower()))
        return items

    def get_active_sessions(self) -> list[dict[str, Any]]:
        """Retorna apenas as sessões que ainda estão em execução."""
        return [s for s in self.get_all_sessions() if s["running"]]

    def get_active_game_names(self) -> list[str]:
        return [s["name"] for s in self.get_active_sessions()]

    def clear_finished_sessions(self) -> int:
        """Remove da lista os jogos já concluídos."""
        before = len(self._sessions)
        self._sessions = [
            s for s in self._sessions
            if not s.get("stopped_manually") and s["process"].poll() is None
        ]
        return before - len(self._sessions)

    def stop_session(self, session: dict[str, Any]) -> bool:
        """Encerra um processo específico."""
        proc = session.get("process")
        for orig in self._sessions:
            if orig.get("process") is proc:
                orig["stopped_manually"] = True
        if proc is None or proc.poll() is not None:
            return False
        try:
            proc.terminate()
            try:
                proc.wait(timeout=1.5)
            except Exception:
                proc.kill()
            return True
        except Exception:
            return False

    def stop_all_sessions(self) -> int:
        """Encerra todos os processos ativos e retorna quantos foram parados."""
        stopped = 0
        for s in self.get_active_sessions():
            if self.stop_session(s):
                stopped += 1
        return stopped

    def cleanup(self) -> None:
        """Clean up all launched processes and created files if AUTO_DELETE is enabled."""
        if not config.AUTO_DELETE:
            return

        print_info("Auto-limpeza ativada: encerrando processos e removendo arquivos temporários...")

        for proc in self._processes:
            try:
                proc.terminate()
            except Exception:
                pass

        if self._processes:
            time.sleep(0.8)
            for proc in self._processes:
                try:
                    proc.kill()
                except Exception:
                    pass

        for file_path in self._created_files:
            deleted = False
            for _ in range(5):
                try:
                    if file_path.exists():
                        file_path.unlink()
                    deleted = True
                    break
                except Exception:
                    time.sleep(0.2)
            if not deleted and file_path.exists():
                print_warning(f"Arquivo ainda em uso (não foi possível apagar): {file_path}")

        sorted_dirs = sorted(self._created_dirs, key=lambda p: len(p.parts), reverse=True)
        for dir_path in sorted_dirs:
            try:
                if dir_path.exists() and not any(dir_path.iterdir()):
                    dir_path.rmdir()
            except Exception:
                pass

        print_success("Limpeza concluída!")


def manual_mode(faker: GameFaker) -> None:
    """Modo manual – o usuário digita o nome exato do .exe para simular."""
    clear_screen()
    print_boxed_title(
        "MODO MANUAL",
        subtitle="Use quando o jogo não aparece na busca do Discord ou não tem .exe cadastrado",
        color=Colors.CYAN,
    )
    print_info("Exemplos: TslGame.exe (PUBG) · Overwatch.exe · League of Legends.exe")
    print()

    exe_name = prompt_text("Nome do executável", hint="vazio ou 'voltar' para cancelar")
    if not exe_name or exe_name.lower() in ("voltar", "back", "b"):
        return

    clean_name = sanitize_relative_path(exe_name)
    if not clean_name.lower().endswith(".exe"):
        clean_name += ".exe"

    print_summary_card(
        "Resumo antes de iniciar",
        [
            ("Executável", clean_name),
            ("Destino", str(faker.chosen_path / config.FAKE_EXE_DIR / clean_name)),
            ("Cronômetro", f"{config.format_timer_setting()} (direto no PowerShell)"),
        ],
        border_style=BLURPLE,
    )

    if not ask_confirm("Criar e iniciar agora?"):
        print_warning("Operação cancelada.")
        time.sleep(0.5)
        return

    result = faker.create_fake_game(clean_name, game_name=Path(clean_name).stem)
    if result:
        if faker.launch_executable(result, game_name=Path(clean_name).stem):
            config.record_recent_game(Path(clean_name).stem, clean_name, mode="manual")
        print_summary_card(
            "Tudo pronto!",
            [
                ("Status", "Rodando silenciosamente — acompanhe o cronômetro no menu principal"),
                ("Dica", "Você pode iniciar vários jogos ao mesmo tempo no painel"),
            ],
            border_style=DISCORD_GREEN,
        )

    pause()
