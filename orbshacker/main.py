"""
main.py – Application entry point, live PowerShell timers dashboard, and main loop.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

from rich.console import Group

from . import config
from .clyde_art import get_clyde_frame_name
from .discord_db import DiscordGamesDB, database_mode
from .errors import DatabaseLoadError
from .faker import GameFaker, manual_mode
from .steam import steam_quest_mode
from .ui import (
    Colors,
    build_banner_panel,
    build_timers_panel,
    clear_screen,
    console,
    pause,
    print_banner,
    print_boxed_title,
    print_error,
    print_info,
    print_success,
    print_warning,
    prompt_text,
    select_menu,
    select_menu_live,
    show_credits,
)
from .updater import auto_update


def _parse_duration_input(raw: str) -> tuple[int, int] | None:
    """Aceita '15:05', '15' (minutos) ou '0:30' e retorna (minutos, segundos)."""
    val = raw.strip()
    if not val:
        return None
    if ":" in val:
        parts = val.split(":")
        if len(parts) != 2:
            return None
        try:
            mins = int(parts[0])
            secs = int(parts[1])
        except ValueError:
            return None
        if mins < 0 or secs < 0 or secs >= 60 or (mins == 0 and secs == 0) or mins > 600:
            return None
        return mins, secs
    try:
        mins = int(val)
    except ValueError:
        return None
    if mins < 1 or mins > 600:
        return None
    return mins, 0


def active_games_mode(faker: GameFaker) -> None:
    """Monitor em tempo real dos cronômetros com ações rápidas no PowerShell."""
    while True:
        clear_screen()
        sessions = faker.get_all_sessions()
        if not sessions:
            print_boxed_title(
                "CRONÔMETROS E JOGOS ATIVOS",
                subtitle="Acompanhe em tempo real ou encerre processos em andamento",
                color=Colors.GREEN,
            )
            print_info("Nenhum jogo falso está rodando no momento.")
            print_info("Volte ao menu e escolha 'Buscar jogo no Discord' para iniciar uma missão.")
            pause("Aperte Enter para voltar ao menu...")
            return

        def _header():
            current = faker.get_all_sessions()
            panel = build_timers_panel(current)
            if panel is not None:
                return panel
            return build_banner_panel()

        def _options():
            current = faker.get_all_sessions()
            done_count = sum(1 for s in current if s["done"])
            running_count = sum(1 for s in current if s["running"])
            opts: list[tuple[str, str, str]] = []
            if running_count:
                opts.append(("1", "Encerrar um jogo específico", "Escolher pelo número na lista acima"))
                opts.append(("2", "Encerrar TODOS os jogos ativos", "Para todos os processos imediatamente"))
            if done_count:
                opts.append(("3", f"Limpar concluídos ({done_count})", "Remove da lista os que já zeraram"))
            opts.append(("0", "Voltar ao menu principal", "Os cronômetros continuam rodando lá também"))
            return opts

        choice = select_menu_live(
            "Gerenciar cronômetros",
            options_fn=_options,
            header_fn=_header,
            allow_back=True,
            should_tick_fn=lambda: bool(faker.get_active_sessions()),
        )

        if choice in (None, "0"):
            return
        if choice == "1":
            current = faker.get_all_sessions()
            raw = prompt_text(f"Qual número encerrar [1-{len(current)}]?", hint="vazio para cancelar")
            if raw.isdigit() and 1 <= int(raw) <= len(current):
                target = current[int(raw) - 1]
                if faker.stop_session(target):
                    print_success(f"{target['name']} encerrado.")
                else:
                    print_warning("Esse processo já tinha terminado.")
                time.sleep(0.7)
        elif choice == "2":
            count = faker.stop_all_sessions()
            print_success(f"{count} processo(s) encerrado(s).")
            time.sleep(0.7)
        elif choice == "3":
            cleared = faker.clear_finished_sessions()
            print_success(f"{cleared} item(ns) concluído(s) removido(s) da lista.")
            time.sleep(0.7)


def settings_mode() -> None:
    """Menu interativo para ajustar configurações sem editar arquivos na mão."""
    while True:
        clear_screen()
        auto_txt = (
            "Ativada (apaga arquivos ao sair/terminar)"
            if config.AUTO_DELETE
            else "Desativada (mantém arquivos na pasta)"
        )
        print_boxed_title(
            "CONFIGURAÇÕES",
            subtitle="As alterações são salvas automaticamente em settings.json",
            color=Colors.CYAN,
        )

        options = [
            ("1", f"Auto-limpeza: {'ATIVADA' if config.AUTO_DELETE else 'DESATIVADA'}", auto_txt),
            ("2", f"Tempo do cronômetro: {config.format_timer_setting()}", "Padrão 15:05 — aceita MM:SS ou minutos"),
            ("3", f"Pasta de destino: {config.CHOSEN_FOLDER}", "Onde a subpasta Win64 será criada"),
            ("0", "Voltar ao menu principal", ""),
        ]

        choice = select_menu("O que você quer alterar?", options, allow_back=True)
        if choice in (None, "0"):
            return

        if choice == "1":
            config.AUTO_DELETE = not config.AUTO_DELETE
            config.save_user_settings()
            estado = "ativada" if config.AUTO_DELETE else "desativada"
            print_success(f"Auto-limpeza {estado}!")
            time.sleep(0.7)
        elif choice == "2":
            raw = prompt_text(
                "Novo tempo (MM:SS ou minutos)",
                hint="ex: 15:05, 16:00, 20",
                default=config.format_timer_setting(),
            )
            parsed = _parse_duration_input(raw)
            if parsed is not None:
                config.TIMER_MINUTES, config.TIMER_EXTRA_SECONDS = parsed
                config.save_user_settings()
                print_success(f"Cronômetro ajustado para {config.format_timer_setting()}!")
            else:
                print_error("Formato inválido. Use algo como 15:05 ou 20.")
            time.sleep(0.8)
        elif choice == "3":
            raw = prompt_text(
                "Nova pasta de destino",
                hint="ex: C:/Users/seu_user/Desktop (vazio para cancelar)",
            )
            if raw:
                new_path = Path(raw).expanduser()
                config.CHOSEN_FOLDER = new_path
                config.save_user_settings()
                print_success(f"Pasta alterada para: {new_path}")
                time.sleep(0.8)


def main() -> None:
    """Main application loop."""
    try:
        auto_update()
    except Exception:
        pass

    clear_screen()
    print_banner()

    try:
        db = DiscordGamesDB()
    except DatabaseLoadError as e:
        print_error(str(e))
        pause("Aperte Enter para sair...")
        sys.exit(1)

    faker = GameFaker()
    anim_start = time.monotonic()

    try:
        while True:
            try:
                clear_screen()

                def _current_clyde_frame() -> str:
                    has_done = any(s["done"] for s in faker.get_all_sessions())
                    return get_clyde_frame_name(time.monotonic() - anim_start, has_completed=has_done)

                def _build_main_header():
                    sessions = faker.get_all_sessions()
                    active_names = [s["name"] for s in sessions if s["running"]]
                    has_done = any(s["done"] for s in sessions)
                    frame = get_clyde_frame_name(time.monotonic() - anim_start, has_completed=has_done)
                    banner = build_banner_panel(
                        db_source=db.source,
                        total_games=len(db.games),
                        active_games=active_names,
                        clyde_frame=frame,
                    )
                    timers = build_timers_panel(sessions)
                    if timers is not None:
                        return Group(banner, timers)
                    return banner

                def _build_main_options():
                    sessions = faker.get_all_sessions()
                    running_n = sum(1 for s in sessions if s["running"])
                    done_n = sum(1 for s in sessions if s["done"])
                    if running_n and done_n:
                        badge = f"{running_n} rodando · {done_n} pronto(s)"
                    elif running_n:
                        badge = f"{running_n} rodando"
                    elif done_n:
                        badge = f"{done_n} concluído(s)"
                    else:
                        badge = "nenhum ativo"

                    return [
                        ("1", "Buscar jogo no Discord", "Jeito mais fácil para completar missões"),
                        ("2", "Modo Steam Quest", "Para jogos que também verificam a Steam"),
                        ("3", "Digitar .exe manualmente", "Quando o jogo não aparece na busca"),
                        ("4", f"Cronômetros ({badge})", "Encerrar ou limpar lista"),
                        ("5", "Configurações", f"Tempo ({config.format_timer_setting()}) e auto-limpeza"),
                        ("6", "Sobre e ajuda rápida", "Como funciona e dicas"),
                        ("7", "Sair", "Fechar o Orbshacker"),
                    ]

                choice = select_menu_live(
                    "O que você quer fazer agora?",
                    options_fn=_build_main_options,
                    header_fn=_build_main_header,
                    should_tick_fn=lambda: bool(faker.get_active_sessions()),
                    frame_state_fn=_current_clyde_frame,
                )

                if choice == "1":
                    database_mode(db, faker)
                elif choice == "2":
                    steam_quest_mode(faker)
                elif choice == "3":
                    manual_mode(faker)
                elif choice == "4":
                    active_games_mode(faker)
                elif choice == "5":
                    settings_mode()
                elif choice == "6":
                    show_credits()
                elif choice == "7":
                    clear_screen()
                    print_success("Obrigado por usar o Orbshacker! Boas missões de Orbs.")
                    break
                else:
                    print_error("Opção inválida — use as setinhas ↑/↓ ou digite de 1 a 7.")
                    time.sleep(0.8)

            except KeyboardInterrupt:
                console.print()
                print_warning("Encerrado pelo usuário. Até a próxima!")
                break
    finally:
        faker.cleanup()
