"""
ui.py – Interface moderna de terminal (Rich) com arte ASCII do Discord,
navegação por setas e mensagens humanizadas em português.
"""

from __future__ import annotations

import os
import sys
import time
from typing import Callable, Sequence

from rich import box
from rich.console import Console, Group, RenderableType
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from . import config
from .clyde_art import get_clyde_frame, get_clyde_frame_name, get_clyde_mood

# ── Paleta inspirada no Discord ───────────────────────────────────────────────
BLURPLE       = "#5865F2"
BLURPLE_LIGHT = "#7983F5"
DISCORD_GREEN = "#57F287"
DISCORD_GOLD  = "#FEE75C"
DISCORD_RED   = "#ED4245"
DISCORD_PINK  = "#EB459E"
TEXT_PRIMARY  = "#F2F3F5"
TEXT_MUTED    = "#949BA4"
BORDER_DIM    = "#4E5058"


def _enable_windows_vt_and_utf8() -> bool:
    """Ativa UTF-8 e TrueColor (VT100) no terminal do Windows 10/11."""
    if sys.platform != "win32":
        return True
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
            if kernel32.SetConsoleMode(handle, mode.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING):
                return True
    except Exception:
        pass
    return bool(os.environ.get("WT_SESSION") or os.environ.get("TERM_PROGRAM"))


_TRUECOLOR_OK = _enable_windows_vt_and_utf8()
console = Console(
    color_system="truecolor" if _TRUECOLOR_OK else "auto",
    highlight=False,
)


def _supports_unicode() -> bool:
    encoding = (getattr(sys.stdout, "encoding", None) or "").lower()
    return "utf" in encoding or _TRUECOLOR_OK


def _is_modern_terminal() -> bool:
    """Retorna True no Windows Terminal / VS Code (suportam half-blocks ▀/▄ sem fresta)."""
    if sys.platform != "win32":
        return True
    return bool(os.environ.get("WT_SESSION") or os.environ.get("TERM_PROGRAM"))


def _pointer_glyph() -> str:
    if _is_modern_terminal():
        return "❯" if _supports_unicode() else ">"
    return "❯" if (_supports_unicode() and getattr(sys, "frozen", False)) else ">"


# ── Ícone animado oficial do Discord (Clyde 24×24 TrueColor) ─────────────────
_DEC_SYNC_START = "\x1b[?2026h"
_DEC_SYNC_END   = "\x1b[?2026l"


def _sync_live_update(live: Live, renderable: RenderableType) -> None:
    """Atualiza o Rich Live de forma atômica (DEC Mode 2026) para zero flicker."""
    try:
        console.file.write(_DEC_SYNC_START)
        live.update(renderable, refresh=True)
    finally:
        try:
            console.file.write(_DEC_SYNC_END)
            console.file.flush()
        except Exception:
            pass


def _build_clyde_art(frame: str = "open") -> Text:
    """Retorna o frame pré-renderizado e cacheado do ícone oficial do Discord."""
    return get_clyde_frame(
        frame=frame,
        unicode_ok=_supports_unicode(),
        half_blocks=_is_modern_terminal(),
    )


# ── Compatibilidade com códigos ANSI antigos ──────────────────────────────────
class Colors:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    BLUE    = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    GRAY    = "\033[90m"


_ANSI_TO_RICH = {
    Colors.RED: DISCORD_RED,
    Colors.GREEN: DISCORD_GREEN,
    Colors.YELLOW: DISCORD_GOLD,
    Colors.BLUE: BLURPLE,
    Colors.MAGENTA: DISCORD_PINK,
    Colors.CYAN: BLURPLE_LIGHT,
    Colors.WHITE: TEXT_PRIMARY,
    Colors.GRAY: TEXT_MUTED,
}


def print_color(text: str, color: str = Colors.WHITE, bold: bool = False) -> None:
    """Imprime texto estilizado (compatível com chamadas antigas)."""
    rich_color = _ANSI_TO_RICH.get(color, TEXT_PRIMARY)
    style = f"bold {rich_color}" if bold else rich_color
    console.print(text, style=style, markup=False)


def print_success(text: str) -> None:
    prefix = "✔" if _supports_unicode() else "[OK]"
    console.print(f"[bold {DISCORD_GREEN}]{prefix}[/] [{TEXT_PRIMARY}]{text}[/]")


def print_warning(text: str) -> None:
    prefix = "▲" if _supports_unicode() else "[!]"
    console.print(f"[bold {DISCORD_GOLD}]{prefix}[/] [{DISCORD_GOLD}]{text}[/]")


def print_error(text: str) -> None:
    prefix = "✖" if _supports_unicode() else "[ERRO]"
    console.print(f"[bold {DISCORD_RED}]{prefix}[/] [{DISCORD_RED}]{text}[/]")


def print_info(text: str) -> None:
    prefix = "•" if _supports_unicode() else "[*]"
    console.print(f"[bold {BLURPLE_LIGHT}]{prefix}[/] [{TEXT_MUTED}]{text}[/]")


def clear_screen() -> None:
    """Limpa a tela do terminal de forma limpa."""
    os.system("cls" if os.name == "nt" else "clear")


def pause(message: str = "Aperte Enter para continuar...") -> None:
    """Pausa aguardando Enter."""
    try:
        console.print()
        console.input(f"[{TEXT_MUTED}]{message}[/] ")
    except (EOFError, KeyboardInterrupt):
        pass


def print_boxed_title(title: str, width: int = 56, color: str = Colors.CYAN, subtitle: str | None = None) -> None:
    """Exibe um cabeçalho elegante em painel arredondado."""
    rich_color = _ANSI_TO_RICH.get(color, BLURPLE)
    body = Text(title, style=f"bold {TEXT_PRIMARY}")
    if subtitle:
        body.append(f"\n{subtitle}", style=TEXT_MUTED)
    panel = Panel(
        body,
        box=box.ROUNDED,
        border_style=rich_color,
        padding=(0, 2),
        expand=False,
    )
    console.print()
    console.print(panel)
    console.print()


def build_banner_panel(
    db_source: str | None = None,
    total_games: int = 0,
    active_games: Sequence[str] | None = None,
    clyde_frame: str = "open",
    discord_running: bool | None = None,
    has_completed: bool = False,
) -> Panel:
    """Monta o painel principal com o Clyde 2D interativo e tema sincronizado ao humor."""
    running = list(active_games or [])
    mood = get_clyde_mood(
        discord_running=discord_running,
        is_playing=bool(running),
        has_completed=has_completed,
    )

    if mood == "sleeping":
        border_color = DISCORD_RED
        wordmark_accent = "#F07175"
        badge_text = "  DORMINDO zZz"
        badge_color = DISCORD_RED
    elif mood == "victory":
        border_color = DISCORD_GREEN
        wordmark_accent = DISCORD_GOLD
        badge_text = "  MISSÃO PRONTA!"
        badge_color = DISCORD_GOLD
    elif mood == "playing":
        border_color = DISCORD_GREEN
        wordmark_accent = DISCORD_GREEN
        badge_text = "  EM ATIVIDADE"
        badge_color = DISCORD_GREEN
    else:
        border_color = BLURPLE
        wordmark_accent = BLURPLE_LIGHT
        badge_text = f"  v{config.VERSION}"
        badge_color = DISCORD_GREEN

    grid = Table.grid(padding=(0, 3))
    grid.add_column(justify="left", vertical="middle")
    grid.add_column(justify="left", vertical="middle")

    info = Text()
    if _supports_unicode():
        info.append("█▀█ █▀█ █▄▄ █▀ █ █ ▄▀█ █▀▀ █▄▀ █▀▀ █▀█\n", style=f"bold {TEXT_PRIMARY}")
        info.append("█▄█ █▀▄ █▄█ ▄█ █▀█ █▀█ █▄▄ █ █ ██▄ █▀▄", style=f"bold {wordmark_accent}")
        info.append(f"{badge_text}\n", style=f"bold {badge_color}")
    else:
        info.append("ORBSHACKER", style=f"bold {TEXT_PRIMARY}")
        info.append(f"{badge_text}\n", style=f"bold {badge_color}")
    info.append("Simulador leve para Missões de Orbs do Discord\n", style=TEXT_MUTED)
    info.append("─" * 46 + "\n", style=BORDER_DIM)

    dot = "●" if _supports_unicode() else "*"
    warn = "▲" if _supports_unicode() else "!"
    check = "✔" if _supports_unicode() else "OK"

    # Status real do Discord / humor
    if mood == "sleeping":
        info.append(f"{warn} ", style=f"bold {DISCORD_RED}")
        info.append("Discord:      ", style=TEXT_MUTED)
        info.append("Fechado — Clyde dormindo zZz\n", style=f"bold {DISCORD_RED}")
    elif mood == "victory":
        info.append(f"{check} ", style=f"bold {DISCORD_GREEN}")
        info.append("Status:       ", style=TEXT_MUTED)
        info.append("Missão concluída! Resgate os Orbs\n", style=f"bold {DISCORD_GOLD}")
    elif mood == "playing":
        info.append(f"{dot} ", style=f"bold {DISCORD_GREEN}")
        info.append("Discord:      ", style=TEXT_MUTED)
        info.append("Aberto · Modo Gamer ativo\n", style=f"bold {DISCORD_GREEN}")
    elif discord_running is True:
        info.append(f"{dot} ", style=f"bold {DISCORD_GREEN}")
        info.append("Discord:      ", style=TEXT_MUTED)
        info.append("Aberto e pronto\n", style=f"bold {DISCORD_GREEN}")

    # Base de jogos
    if db_source:
        games_fmt = f"{total_games:,}".replace(",", ".")
        src_clean = db_source.replace("Discord Oficial (cache)", "Discord (cache)")
        info.append(f"{dot} ", style=f"bold {DISCORD_GREEN}")
        info.append("Base ativa:   ", style=TEXT_MUTED)
        info.append(f"{src_clean} · {games_fmt} jogos\n", style=TEXT_PRIMARY)
    else:
        info.append(f"{dot} ", style=f"bold {DISCORD_GOLD}")
        info.append("Base ativa:   ", style=TEXT_MUTED)
        info.append("Conectando...\n", style=DISCORD_GOLD)

    # Jogos em execução
    if running:
        preview = ", ".join(running[:2])
        if len(running) > 2:
            preview += f" (+{len(running) - 2})"
        info.append(f"{dot} ", style=f"bold {DISCORD_GREEN}")
        info.append("Rodando agora:", style=TEXT_MUTED)
        info.append(f" {len(running)} ({preview})\n", style=f"bold {DISCORD_GREEN}")
    else:
        info.append(f"{dot} ", style=TEXT_MUTED)
        info.append("Rodando agora:", style=TEXT_MUTED)
        info.append(" nenhum jogo ativo\n", style=TEXT_MUTED)

    # Timer & auto-limpeza
    auto_label = "Ativada" if config.AUTO_DELETE else "Desativada"
    auto_color = DISCORD_GREEN if config.AUTO_DELETE else TEXT_MUTED
    info.append(f"{dot} ", style=f"bold {wordmark_accent}")
    info.append("Timer:        ", style=TEXT_MUTED)
    info.append(config.format_timer_setting(), style=TEXT_PRIMARY)
    info.append(" · Limpeza: ", style=TEXT_MUTED)
    info.append(auto_label, style=auto_color)

    grid.add_row(_build_clyde_art(clyde_frame), info)

    if mood == "sleeping":
        sub = f"[{DISCORD_RED}]Abra o Discord no PC para acordar o Clyde e contar a missão![/]"
    elif mood == "victory":
        sub = f"[{DISCORD_GOLD}]Missão concluída! Já pode resgatar seus Orbs no Discord![/]"
    elif mood == "playing":
        sub = f"[{DISCORD_GREEN}]Jogando em segundo plano — cronômetro atualiza ao vivo[/]"
    else:
        sub = f"[{TEXT_MUTED}]Use ↑/↓ + Enter · cronômetros atualizam ao vivo[/]"

    return Panel(
        grid,
        box=box.ROUNDED,
        border_style=border_color,
        padding=(0, 2),
        subtitle=sub,
        subtitle_align="right",
    )


def print_banner(
    db_source: str | None = None,
    total_games: int = 0,
    active_games: Sequence[str] | None = None,
    discord_running: bool | None = None,
) -> None:
    """Exibe o banner principal com a arte 2D do Discord e status ao vivo."""
    console.print(
        build_banner_panel(
            db_source=db_source,
            total_games=total_games,
            active_games=active_games,
            discord_running=discord_running,
        )
    )


def _format_mmss(seconds: float) -> str:
    sec = max(0, int(round(seconds)))
    m, s = divmod(sec, 60)
    return f"{m:02d}:{s:02d}"


def _build_progress_bar(ratio: float, done: bool, width: int = 18) -> Text:
    """Cria uma barra de progresso visual limpa em Blurple/Verde."""
    ratio = max(0.0, min(1.0, ratio))
    filled = int(round(ratio * width))
    empty = width - filled
    bar = Text()
    fill_ch = "━" if _supports_unicode() else "#"
    empty_ch = "─" if _supports_unicode() else "-"
    fill_color = DISCORD_GREEN if done else BLURPLE_LIGHT
    bar.append(fill_ch * filled, style=f"bold {fill_color}")
    bar.append(empty_ch * empty, style=BORDER_DIM)
    pct = int(round(ratio * 100))
    bar.append(f" {pct:3d}%", style=f"bold {DISCORD_GREEN}" if done else TEXT_MUTED)
    return bar


def build_timers_panel(sessions: Sequence[dict]) -> Panel | None:
    """Monta o painel ao vivo de cronômetros auto-organizado direto no PowerShell."""
    if not sessions:
        return None

    running_count = sum(1 for s in sessions if s.get("running"))
    done_count = sum(1 for s in sessions if s.get("done"))

    table = Table(
        box=None,
        expand=True,
        show_header=True,
        header_style=f"bold {TEXT_MUTED}",
        padding=(0, 1),
    )
    table.add_column("#", style=f"bold {BLURPLE_LIGHT}", justify="right", width=2)
    table.add_column("Status", width=11, no_wrap=True)
    table.add_column("Jogo", style=f"bold {TEXT_PRIMARY}", ratio=2, no_wrap=True)
    table.add_column("Progresso", width=24, no_wrap=True)
    table.add_column("Restante", justify="right", width=9, no_wrap=True)

    dot = "●" if _supports_unicode() else "*"
    check = "✔" if _supports_unicode() else "OK"

    for idx, s in enumerate(sessions, 1):
        done = bool(s.get("done"))
        if done:
            status = Text(f"{check} Pronto!", style=f"bold {DISCORD_GREEN}")
            rem_text = Text("00:00", style=f"bold {DISCORD_GREEN}")
        else:
            status = Text(f"{dot} Rodando", style=f"bold {DISCORD_GREEN}")
            rem_text = Text(_format_mmss(float(s.get("remaining", 0.0))), style=f"bold {TEXT_PRIMARY}")

        name = str(s.get("name", "Jogo"))
        exe = str(s.get("exe_name", ""))
        label = Text(name, style=f"bold {TEXT_PRIMARY}")
        if exe and exe.lower() != f"{name.lower()}.exe":
            label.append(f" ({exe})", style=TEXT_MUTED)

        bar = _build_progress_bar(float(s.get("progress", 0.0)), done=done)
        table.add_row(str(idx), status, label, bar, rem_text)

    parts = []
    if running_count:
        parts.append(f"{running_count} rodando")
    if done_count:
        parts.append(f"{done_count} concluído(s) — já pode resgatar no Discord!")
    subtitle = " · ".join(parts) if parts else "atualiza ao vivo"

    border = DISCORD_GREEN if (running_count == 0 and done_count > 0) else BLURPLE_LIGHT
    title_icon = "⏱" if _supports_unicode() else "*"
    return Panel(
        table,
        title=f"[bold {TEXT_PRIMARY}]{title_icon} Cronômetros ao vivo[/]",
        title_align="left",
        subtitle=f"[{DISCORD_GREEN if done_count and not running_count else TEXT_MUTED}]{subtitle}[/]",
        subtitle_align="right",
        box=box.ROUNDED,
        border_style=border,
        padding=(0, 1),
    )


def loading_animation(text: str, duration: float = 0.8) -> None:
    """Exibe um spinner suave enquanto uma etapa carrega."""
    try:
        with console.status(f"[{BLURPLE_LIGHT}]{text}...[/]", spinner="dots", spinner_style=BLURPLE):
            time.sleep(max(0.15, min(duration, 1.2)))
    except Exception:
        time.sleep(0.15)


def ask_confirm(prompt: str = "Criar e iniciar agora?", default: bool = True) -> bool:
    """Pergunta de confirmação amigável em português (aceita S/N e Y/N)."""
    suffix = "[S/n]" if default else "[s/N]"
    try:
        answer = console.input(
            f"\n[bold {TEXT_PRIMARY}]{prompt}[/] [{TEXT_MUTED}]{suffix}:[/] "
        ).strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False

    if not answer:
        return default
    return answer in ("s", "sim", "y", "yes")


def prompt_text(label: str, hint: str | None = None, default: str = "") -> str:
    """Campo de entrada de texto estilizado."""
    hint_part = f" [{TEXT_MUTED}]({hint})[/]" if hint else ""
    try:
        val = console.input(f"[bold {TEXT_PRIMARY}]{label}[/]{hint_part}: ").strip()
    except (EOFError, KeyboardInterrupt):
        return ""
    return val if val else default


def print_summary_card(title: str, rows: Sequence[tuple[str, str]], border_style: str = BLURPLE) -> None:
    """Mostra um card resumido com chave/valor antes de confirmar uma ação."""
    table = Table.grid(padding=(0, 2))
    table.add_column(style=f"bold {TEXT_MUTED}", justify="right")
    table.add_column(style=TEXT_PRIMARY, justify="left")

    for k, v in rows:
        table.add_row(f"{k}:", v)

    panel = Panel(
        table,
        title=f"[bold {TEXT_PRIMARY}]{title}[/]",
        title_align="left",
        box=box.ROUNDED,
        border_style=border_style,
        padding=(0, 2),
    )
    console.print()
    console.print(panel)


def print_games_table(
    matches: Sequence[dict],
    has_exe_fn: Callable[[dict], bool] | None = None,
) -> None:
    """Renderiza resultados da busca do Discord em uma tabela limpa."""
    table = Table(
        box=box.ROUNDED,
        border_style=BORDER_DIM,
        header_style=f"bold {BLURPLE_LIGHT}",
        show_lines=False,
        padding=(0, 1),
    )
    table.add_column("#", style=f"bold {BLURPLE_LIGHT}", justify="right", width=3)
    table.add_column("Jogo", style=f"bold {TEXT_PRIMARY}")
    table.add_column("Apelidos", style=TEXT_MUTED)
    if has_exe_fn is not None:
        table.add_column("Executável", justify="center", width=12)

    for idx, game in enumerate(matches, 1):
        name = str(game.get("name", "Desconhecido"))
        aliases = game.get("aliases") or []
        alias_str = ", ".join(aliases[:3])
        if len(aliases) > 3:
            alias_str += f" (+{len(aliases) - 3})"
        if not alias_str:
            alias_str = "—"

        if has_exe_fn is not None:
            ok = has_exe_fn(game)
            status = f"[bold {DISCORD_GREEN}]Pronto[/]" if ok else f"[{DISCORD_GOLD}]Manual[/]"
            table.add_row(str(idx), name, alias_str, status)
        else:
            table.add_row(str(idx), name, alias_str)

    console.print()
    console.print(table)
    console.print()


def print_steam_table(results: Sequence[dict]) -> None:
    """Renderiza resultados da busca da Steam em uma tabela limpa."""
    table = Table(
        box=box.ROUNDED,
        border_style=BORDER_DIM,
        header_style=f"bold {BLURPLE_LIGHT}",
        padding=(0, 1),
    )
    table.add_column("#", style=f"bold {BLURPLE_LIGHT}", justify="right", width=3)
    table.add_column("Jogo na Steam", style=f"bold {TEXT_PRIMARY}")
    table.add_column("AppID", style=TEXT_MUTED, justify="right")

    for idx, game in enumerate(results, 1):
        table.add_row(str(idx), str(game.get("name", "Desconhecido")), str(game.get("id", "N/A")))

    console.print()
    console.print(table)
    console.print()


def _render_selectable_table(
    title: str,
    columns: Sequence[str],
    rows: Sequence[Sequence[str]],
    visible_indices: Sequence[int],
    selected_pos: int,
    checked: set[int],
    allow_multi: bool,
    subtitle: str | None = None,
    can_filter: bool = False,
    filter_active: bool = False,
    filter_label: str = "Só Prontos",
) -> Panel:
    pointer = _pointer_glyph()
    chk_on = "[✓]" if _supports_unicode() else "[x]"
    chk_off = "[ ]"

    table = Table(
        box=None,
        expand=True,
        show_header=True,
        header_style=f"bold {BLURPLE_LIGHT}",
        padding=(0, 1),
    )
    table.add_column("", width=2, no_wrap=True)
    if allow_multi:
        table.add_column("", width=3, no_wrap=True)
    table.add_column("#", style=TEXT_MUTED, justify="right", width=2, no_wrap=True)
    for col in columns:
        table.add_column(col, no_wrap=False)

    for pos, orig_idx in enumerate(visible_indices):
        row_vals = rows[orig_idx]
        is_sel = pos == selected_pos
        is_chk = orig_idx in checked
        ptr_cell = Text(pointer if is_sel else " ", style=f"bold {BLURPLE_LIGHT}")
        num_cell = Text(str(pos + 1), style=f"bold {BLURPLE_LIGHT}" if is_sel else TEXT_MUTED)

        styled_vals = [
            Text.from_markup(v) if ("[" in v and "]" in v) else Text(v, style=f"bold {TEXT_PRIMARY}" if is_sel else TEXT_PRIMARY)
            for v in row_vals
        ]
        if is_sel and styled_vals:
            styled_vals[0].stylize(f"bold {TEXT_PRIMARY}")

        row_cells: list[RenderableType] = [ptr_cell]
        if allow_multi:
            row_cells.append(
                Text(chk_on if is_chk else chk_off, style=f"bold {DISCORD_GREEN}" if is_chk else TEXT_MUTED)
            )
        row_cells.append(num_cell)
        row_cells.extend(styled_vals)
        table.add_row(*row_cells)

    hint_parts = ["↑/↓ mover"]
    if allow_multi:
        count_txt = f" ({len(checked)} marcado(s))" if checked else ""
        hint_parts.append(f"Espaço marcar vários{count_txt}")
    if can_filter:
        hint_parts.append("F mostrar todos" if filter_active else f"F {filter_label.lower()}")
    hint_parts.append("Enter iniciar" if allow_multi else "Enter escolher")
    hint_parts.append("Esc voltar")
    hint = " · ".join(hint_parts)

    title_str = f"[bold {TEXT_PRIMARY}]{title}[/]"
    if subtitle:
        title_str += f"  [{TEXT_MUTED}]{subtitle}[/]"
    if can_filter and filter_active:
        title_str += f"  [bold {DISCORD_GREEN}][{filter_label}: {len(visible_indices)}/{len(rows)}][/]"

    return Panel(
        table,
        title=title_str,
        title_align="left",
        subtitle=f"[{TEXT_MUTED}]{hint}[/]",
        subtitle_align="left",
        box=box.ROUNDED,
        border_style=DISCORD_GREEN if (can_filter and filter_active) else BLURPLE,
        padding=(0, 1),
    )


def select_from_table(
    title: str,
    columns: Sequence[str],
    rows: Sequence[Sequence[str]],
    allow_multi: bool = False,
    subtitle: str | None = None,
    filter_mask: Sequence[bool] | None = None,
    filter_label: str = "Só Prontos",
) -> list[int]:
    """Seleção interativa com setas ↑/↓, Espaço (multi-seleção) e F (filtro rápido).
    Retorna lista de índices originais (0-based) escolhidos, ou [] se cancelado."""
    if not rows:
        return []

    can_filter = (
        filter_mask is not None
        and len(filter_mask) == len(rows)
        and any(filter_mask)
        and not all(filter_mask)
    )

    def _visible(active: bool) -> list[int]:
        if active and can_filter and filter_mask is not None:
            return [i for i, keep in enumerate(filter_mask) if keep]
        return list(range(len(rows)))

    can_use_arrows = (
        sys.platform == "win32"
        and sys.stdin is not None
        and sys.stdin.isatty()
        and sys.stdout is not None
        and sys.stdout.isatty()
    )

    if can_use_arrows:
        try:
            import msvcrt

            pos = 0
            checked: set[int] = set()
            filter_active = False

            def _frame() -> Panel:
                vis = _visible(filter_active)
                nonlocal pos
                pos = pos % len(vis)
                return _render_selectable_table(
                    title, columns, rows, vis, pos, checked, allow_multi,
                    subtitle=subtitle,
                    can_filter=can_filter,
                    filter_active=filter_active,
                    filter_label=filter_label,
                )

            with Live(
                _frame(),
                console=console,
                screen=True,
                auto_refresh=False,
            ) as live:
                _sync_live_update(live, _frame())
                while True:
                    ch = msvcrt.getwch()
                    vis = _visible(filter_active)

                    if ch in ("\x00", "\xe0"):
                        code = msvcrt.getwch()
                        if code == "H":
                            pos = (pos - 1) % len(vis)
                        elif code == "P":
                            pos = (pos + 1) % len(vis)
                        _sync_live_update(live, _frame())
                        continue

                    if ch == " " and allow_multi:
                        orig = vis[pos]
                        if orig in checked:
                            checked.remove(orig)
                        else:
                            checked.add(orig)
                        _sync_live_update(live, _frame())
                        continue

                    if ch in ("\r", "\n"):
                        if allow_multi and checked:
                            return sorted(checked)
                        return [vis[pos]]

                    if ch == "\x03":
                        raise KeyboardInterrupt

                    if ch == "\x1b":
                        return []

                    lower = ch.lower()
                    if lower == "f" and can_filter:
                        filter_active = not filter_active
                        pos = 0
                        _sync_live_update(live, _frame())
                    elif lower in ("w", "k"):
                        pos = (pos - 1) % len(vis)
                        _sync_live_update(live, _frame())
                    elif lower in ("s", "j"):
                        pos = (pos + 1) % len(vis)
                        _sync_live_update(live, _frame())
        except KeyboardInterrupt:
            raise
        except Exception:
            pass

    # Fallback para terminais não interativos
    vis = _visible(False)
    console.print(_render_selectable_table(title, columns, rows, vis, 0, set(), allow_multi, subtitle))
    hint = "ex: 1 ou 1,2,3 · vazio para voltar" if allow_multi else f"1-{len(rows)} · vazio para voltar"
    raw = prompt_text("Escolha o número", hint=hint)
    if not raw or raw.lower() in ("voltar", "back", "b"):
        return []
    result: list[int] = []
    tokens = [p.strip() for p in raw.replace(" ", ",").split(",") if p.strip()]
    for tok in tokens:
        if tok.isdigit():
            n = int(tok)
            if 1 <= n <= len(rows) and (n - 1) not in result:
                result.append(n - 1)
                if not allow_multi:
                    break
    return result


def _render_menu_panel(
    title: str,
    options: Sequence[tuple[str, str, str]],
    selected_idx: int,
    subtitle: str | None = None,
    allow_back: bool = False,
) -> Panel:
    pointer = _pointer_glyph()
    body = Text()

    if subtitle:
        body.append(f"{subtitle}\n\n", style=TEXT_MUTED)

    for idx, (key, label, desc) in enumerate(options):
        is_sel = idx == selected_idx
        if is_sel:
            body.append(f" {pointer} ", style=f"bold {BLURPLE_LIGHT}")
            body.append(f"[{key}] ", style=f"bold {BLURPLE_LIGHT}")
            body.append(label, style=f"bold {TEXT_PRIMARY}")
            if desc:
                body.append(f"  — {desc}", style=TEXT_MUTED)
        else:
            body.append("   ", style=TEXT_MUTED)
            body.append(f"[{key}] ", style=TEXT_MUTED)
            body.append(label, style=TEXT_PRIMARY)
            if desc:
                body.append(f"  — {desc}", style=BORDER_DIM)
        if idx < len(options) - 1:
            body.append("\n")

    hint = "↑/↓ para mover · Enter para escolher · número direto"
    if allow_back:
        hint += " · Esc para voltar"

    return Panel(
        body,
        title=f"[bold {TEXT_PRIMARY}]{title}[/]",
        title_align="left",
        subtitle=f"[{TEXT_MUTED}]{hint}[/]",
        subtitle_align="left",
        box=box.ROUNDED,
        border_style=BORDER_DIM,
        padding=(0, 2),
    )


def select_menu(
    title: str,
    options: Sequence[tuple[str, str, str]],
    subtitle: str | None = None,
    allow_back: bool = False,
) -> str | None:
    """Menu interativo com setas ↑/↓ no Windows e fallback automático para input()."""
    if not options:
        return None

    can_use_arrows = (
        sys.platform == "win32"
        and sys.stdin is not None
        and sys.stdin.isatty()
        and sys.stdout is not None
        and sys.stdout.isatty()
    )

    if can_use_arrows:
        try:
            import msvcrt

            idx = 0
            key_map = {opt[0].lower(): opt[0] for opt in options}

            with Live(
                _render_menu_panel(title, options, idx, subtitle=subtitle, allow_back=allow_back),
                console=console,
                auto_refresh=False,
                transient=True,
            ) as live:
                live.refresh()
                while True:
                    ch = msvcrt.getwch()

                    # Teclas especiais no Windows (setas começam com \x00 ou \xe0)
                    if ch in ("\x00", "\xe0"):
                        code = msvcrt.getwch()
                        if code == "H":  # Seta cima
                            idx = (idx - 1) % len(options)
                        elif code == "P":  # Seta baixo
                            idx = (idx + 1) % len(options)
                        live.update(
                            _render_menu_panel(title, options, idx, subtitle=subtitle, allow_back=allow_back),
                            refresh=True,
                        )
                        continue

                    if ch in ("\r", "\n"):
                        return options[idx][0]

                    if ch == "\x03":  # Ctrl+C
                        raise KeyboardInterrupt

                    if ch == "\x1b":  # Esc
                        if allow_back:
                            return None
                        continue

                    lower = ch.lower()
                    if lower in ("w", "k"):
                        idx = (idx - 1) % len(options)
                        live.update(
                            _render_menu_panel(title, options, idx, subtitle=subtitle, allow_back=allow_back),
                            refresh=True,
                        )
                    elif lower in ("s", "j"):
                        idx = (idx + 1) % len(options)
                        live.update(
                            _render_menu_panel(title, options, idx, subtitle=subtitle, allow_back=allow_back),
                            refresh=True,
                        )
                    elif lower in key_map:
                        return key_map[lower]
        except KeyboardInterrupt:
            raise
        except Exception:
            pass

    # Fallback clássico (quando não é TTY ou fora do Windows)
    console.print(_render_menu_panel(title, options, 0, subtitle=subtitle, allow_back=allow_back))
    valid_keys = {opt[0].lower(): opt[0] for opt in options}
    raw = prompt_text("Escolha uma opção", hint="ou 'voltar'" if allow_back else None).lower()
    if allow_back and raw in ("", "voltar", "back", "b"):
        return None
    return valid_keys.get(raw, raw)


def select_menu_live(
    title: str,
    options_fn: Callable[[], Sequence[tuple[str, str, str]]],
    header_fn: Callable[[], RenderableType],
    subtitle: str | None = None,
    allow_back: bool = False,
    should_tick_fn: Callable[[], bool] | None = None,
    frame_state_fn: Callable[[], str] | None = None,
) -> str | None:
    """Menu interativo sem flicker (screen=True + auto_refresh=False + DEC Mode 2026),
    redesenhando apenas em tecla, transição de frame do Clyde ou tick de 1s de cronômetro."""
    can_use_arrows = (
        sys.platform == "win32"
        and sys.stdin is not None
        and sys.stdin.isatty()
        and sys.stdout is not None
        and sys.stdout.isatty()
    )

    if can_use_arrows:
        try:
            import msvcrt

            idx = 0

            def _build_frame() -> RenderableType:
                nonlocal idx
                opts = list(options_fn())
                if opts:
                    idx = idx % len(opts)
                menu_panel = _render_menu_panel(title, opts, idx, subtitle=subtitle, allow_back=allow_back)
                return Group(header_fn(), menu_panel)

            last_sec = int(time.monotonic())
            was_running = bool(should_tick_fn()) if should_tick_fn is not None else True
            last_anim = frame_state_fn() if frame_state_fn is not None else None
            with Live(
                _build_frame(),
                console=console,
                screen=True,
                auto_refresh=False,
            ) as live:
                _sync_live_update(live, _build_frame())
                while True:
                    if msvcrt.kbhit():
                        ch = msvcrt.getwch()
                        opts = list(options_fn())
                        key_map = {opt[0].lower(): opt[0] for opt in opts}

                        if ch in ("\x00", "\xe0"):
                            code = msvcrt.getwch()
                            if opts:
                                if code == "H":
                                    idx = (idx - 1) % len(opts)
                                elif code == "P":
                                    idx = (idx + 1) % len(opts)
                            _sync_live_update(live, _build_frame())
                            last_sec = int(time.monotonic())
                            continue

                        if ch in ("\r", "\n"):
                            return opts[idx][0] if opts else None

                        if ch == "\x03":
                            raise KeyboardInterrupt

                        if ch == "\x1b":
                            if allow_back:
                                return None
                            continue

                        lower = ch.lower()
                        if lower in ("w", "k") and opts:
                            idx = (idx - 1) % len(opts)
                            _sync_live_update(live, _build_frame())
                            last_sec = int(time.monotonic())
                        elif lower in ("s", "j") and opts:
                            idx = (idx + 1) % len(opts)
                            _sync_live_update(live, _build_frame())
                            last_sec = int(time.monotonic())
                        elif lower in key_map:
                            return key_map[lower]
                    else:
                        needs_redraw = False
                        now_mono = time.monotonic()

                        # 1. Verifica se o frame da animação do Clyde mudou
                        if frame_state_fn is not None:
                            cur_anim = frame_state_fn()
                            if cur_anim != last_anim:
                                last_anim = cur_anim
                                needs_redraw = True

                        # 2. Verifica se passou 1 segundo com cronômetro rodando
                        cur_sec = int(now_mono)
                        if cur_sec != last_sec:
                            last_sec = cur_sec
                            is_running = bool(should_tick_fn()) if should_tick_fn is not None else True
                            if is_running or was_running:
                                needs_redraw = True
                            was_running = is_running

                        if needs_redraw:
                            _sync_live_update(live, _build_frame())

                        time.sleep(0.03)
        except KeyboardInterrupt:
            raise
        except Exception:
            pass

    # Fallback para terminais não interativos
    console.print(header_fn())
    opts = list(options_fn())
    console.print(_render_menu_panel(title, opts, 0, subtitle=subtitle, allow_back=allow_back))
    valid_keys = {opt[0].lower(): opt[0] for opt in opts}
    raw = prompt_text("Escolha uma opção", hint="ou 'voltar'" if allow_back else None).lower()
    if allow_back and raw in ("", "voltar", "back", "b"):
        return None
    return valid_keys.get(raw, raw)


def print_menu() -> None:
    """Compatibilidade: exibe o menu principal estático."""
    options = [
        ("1", "Buscar jogo no Discord", "Jeito mais fácil para completar missões"),
        ("2", "Modo Steam Quest", "Para jogos que também verificam a Steam"),
        ("3", "Digitar .exe manualmente", "Quando o jogo não aparece na busca"),
        ("4", "Cronômetros e jogos ativos", "Encerrar ou limpar lista"),
        ("5", "Configurações", "Tempo do cronômetro (padrão 15:05) e limpeza"),
        ("6", "Sobre e ajuda rápida", "Como funciona e créditos"),
        ("7", "Sair", "Fechar o programa"),
    ]
    console.print(_render_menu_panel("O que você quer fazer agora?", options, 0))


def show_credits() -> None:
    """Exibe guia rápido de uso e créditos em formato limpo."""
    clear_screen()
    print_boxed_title(
        "SOBRE E AJUDA RÁPIDA",
        subtitle=f"Orbshacker v{config.VERSION} · {config.DEVELOPER}",
    )

    how_to = (
        f"[bold {TEXT_PRIMARY}]Como completar uma missão do Discord em 4 passos:[/]\n"
        f"  [bold {BLURPLE_LIGHT}]1.[/] Abra o Discord e aceite a missão (Quest) que deseja fazer.\n"
        f"  [bold {BLURPLE_LIGHT}]2.[/] Escolha [bold]Buscar jogo no Discord[/] aqui no menu e procure o jogo.\n"
        f"  [bold {BLURPLE_LIGHT}]3.[/] Confirme — o jogo inicia silenciosamente em segundo plano (sem janelas extras).\n"
        f"  [bold {BLURPLE_LIGHT}]4.[/] Acompanhe o cronômetro ao vivo direto aqui no PowerShell até zerar ({config.format_timer_setting()}).\n\n"
        f"[bold {TEXT_PRIMARY}]Quando usar cada modo:[/]\n"
        f"  • [bold {DISCORD_GREEN}]Buscar jogo no Discord[/]: funciona para a maioria das missões.\n"
        f"  • [bold {DISCORD_GOLD}]Modo Steam Quest[/]: use se o Discord exigir que o jogo esteja na Steam\n"
        f"    (ex: Marathon, Toxic Commando). Se for Demo, busque com a palavra 'Demo'.\n"
        f"  • [bold {BLURPLE_LIGHT}]Modo Manual[/]: quando o jogo não tem `.exe` cadastrado no Discord.\n\n"
        f"[bold {TEXT_PRIMARY}]Dica:[/] você pode iniciar vários jogos ao mesmo tempo — o painel organiza\n"
        f"todos os cronômetros e barras de progresso automaticamente aqui no terminal.\n\n"
        f"[bold {DISCORD_RED}]Aviso:[/] [{TEXT_MUTED}]Uso educacional por sua conta e risco. Simular jogos pode\n"
        f"violar os Termos de Serviço do Discord.[/]"
    )

    console.print(
        Panel(
            how_to,
            box=box.ROUNDED,
            border_style=BLURPLE,
            padding=(1, 2),
        )
    )
    pause("Aperte Enter para voltar ao menu...")
