"""
discord_db.py – DiscordGamesDB class (with 24h local cache) and database search mode.
"""

from __future__ import annotations

import json
import time
from typing import TypedDict

from . import config
from .errors import DatabaseLoadError, NetworkError
from .faker import GameFaker
from .net import fetch_json
from .path_utils import sanitize_relative_path
from .ui import (
    BLURPLE,
    DISCORD_GOLD,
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
    select_from_table,
)


class ExecutableEntry(TypedDict, total=False):
    os: str
    name: str


class GameRecord(TypedDict, total=False):
    id: str
    name: str
    aliases: list[str]
    executables: list[ExecutableEntry]


class DiscordGamesDB:
    """Loads, caches (24h), and searches the Discord-detectable games database."""

    def __init__(self, force_refresh: bool = False):
        self.games: list[GameRecord] = []
        self.source: str | None = None
        self._load(force_refresh=force_refresh)

    def _load(self, force_refresh: bool = False):
        """Load games from 24h cache, Discord API, or GitHub backup."""
        if not force_refresh and self._load_from_cache():
            return
        if self._load_from_discord_api():
            self._save_cache("Discord Oficial")
            return
        print_warning("API do Discord indisponível no momento, tentando backup do GitHub...")
        if self._load_from_github():
            self._save_cache("Backup GitHub")
            return
        # Último recurso: cache expirado ainda é melhor que falhar offline
        if self._load_from_cache(ignore_ttl=True):
            return
        raise DatabaseLoadError("Não foi possível carregar a lista de jogos de nenhuma fonte.")

    def refresh(self) -> bool:
        """Força atualização online da base de jogos e renova o cache local."""
        if self._load_from_discord_api():
            self._save_cache("Discord Oficial")
            return True
        if self._load_from_github():
            self._save_cache("Backup GitHub")
            return True
        return False

    def _load_from_cache(self, ignore_ttl: bool = False) -> bool:
        try:
            cache_file = config.GAMES_CACHE_FILE
            if not cache_file.exists():
                return False
            payload = json.loads(cache_file.read_text(encoding="utf-8"))
            fetched_at = float(payload.get("fetched_at", 0))
            games = payload.get("games")
            if not isinstance(games, list) or not games:
                return False
            age = time.time() - fetched_at
            if not ignore_ttl and age > config.GAMES_CACHE_TTL_SECONDS:
                return False
            self.games = games
            base_src = payload.get("source", "Discord Oficial")
            self.source = f"{base_src} (cache)"
            return True
        except Exception:
            return False

    def _save_cache(self, source_label: str) -> None:
        try:
            config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
            payload = {
                "fetched_at": time.time(),
                "source": source_label,
                "games": self.games,
            }
            config.GAMES_CACHE_FILE.write_text(
                json.dumps(payload, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception:
            pass

    def _load_from_discord_api(self) -> bool:
        try:
            loading_animation("Conectando à base oficial do Discord", 0.5)
            self.games = fetch_json(config.DISCORD_API_URL, headers=config.DISCORD_HEADERS)
            self.source = "Discord Oficial"
            return True
        except NetworkError as e:
            print_warning(f"Erro na API do Discord: {e}")
            return False

    def _load_from_github(self) -> bool:
        try:
            loading_animation("Carregando backup do GitHub", 0.5)
            self.games = fetch_json(config.GITHUB_BACKUP_URL, timeout=config.REQUEST_TIMEOUT_LONG)
            self.source = "Backup GitHub"
            return True
        except NetworkError as e:
            print_error(f"Falha no backup do GitHub: {e}")
            return False

    def search_games(self, query: str) -> list[GameRecord]:
        """Search for games by name or alias, returning up to MAX_SEARCH_RESULTS matches."""
        query_lower = query.lower()
        exact: dict[str, GameRecord] = {}
        partial: dict[str, GameRecord] = {}
        for game in self.games:
            game_id = game.get("id", "")
            name = game.get("name", "").lower()
            aliases = [a.lower() for a in game.get("aliases", [])]
            if query_lower == name or query_lower in aliases:
                if game_id:
                    exact.setdefault(game_id, game)
            elif query_lower in name or any(query_lower in a for a in aliases):
                if game_id:
                    partial.setdefault(game_id, game)
        merged = list(exact.values()) + [g for g in partial.values() if g.get("id") not in exact]
        return merged[:config.MAX_SEARCH_RESULTS]

    # ── executable helpers ────────────────────────────────────────────────────
    _SKIP_EXE_PATTERNS = [
        "_be.exe", "_eac.exe", "launcher", "unins",
        "crash", "report", "update", "setup", "install",
    ]

    def _filter_win32_exes(self, game: GameRecord, skip_patterns: bool = True) -> list[str]:
        result: list[str] = []
        seen: set[str] = set()
        for exe in game.get("executables", []):
            if exe.get("os") != "win32":
                continue
            name = exe.get("name", "")
            if name.startswith(">"):
                name = name[1:]
            name = sanitize_relative_path(name)
            if not name or name in seen:
                continue
            if skip_patterns and any(p in name.lower() for p in self._SKIP_EXE_PATTERNS):
                continue
            seen.add(name)
            result.append(name)
        return result

    def get_win32_executable(self, game: GameRecord) -> str | None:
        candidates = self._filter_win32_exes(game, skip_patterns=True)
        return candidates[0] if candidates else None

    def get_all_executables(self, game: GameRecord) -> list[str]:
        return self._filter_win32_exes(game, skip_patterns=False)


# ── Interactive UI ────────────────────────────────────────────────────────────

def _pick_discord_games(db: DiscordGamesDB, query: str) -> list[GameRecord]:
    """Busca jogos e permite escolher 1 (Enter) ou vários (Espaço + Enter) com setinhas."""
    loading_animation(f"Buscando '{query}'", 0.3)
    matches = db.search_games(query)
    if not matches:
        print_error(f"Nenhum jogo encontrado para '{query}'.")
        print_info("Tente outro nome, sigla (ex: PUBG, LoL) ou use o Modo Steam Quest.")
        time.sleep(1.1)
        return []

    # Ordena de forma estável deixando jogos 'Pronto' sempre no topo
    matches.sort(key=lambda g: 0 if db.get_win32_executable(g) is not None else 1)

    rows: list[list[str]] = []
    ready_flags: list[bool] = []
    for game in matches:
        name = str(game.get("name", "Desconhecido"))
        aliases = game.get("aliases") or []
        alias_str = ", ".join(aliases[:2])
        if len(aliases) > 2:
            alias_str += f" (+{len(aliases) - 2})"
        if not alias_str:
            alias_str = "—"
        has_exe = db.get_win32_executable(game) is not None
        ready_flags.append(has_exe)
        status = f"[bold {DISCORD_GREEN}]Pronto[/]" if has_exe else f"[{DISCORD_GOLD}]Manual[/]"
        rows.append([name, alias_str, status])

    chosen_indices = select_from_table(
        title=f"Resultados para '{query}'",
        columns=["Jogo", "Apelidos", "Executável"],
        rows=rows,
        allow_multi=True,
        subtitle=f"{len(matches)} encontrado(s)",
        filter_mask=ready_flags,
        filter_label="Só Prontos",
    )
    return [matches[i] for i in chosen_indices]


def _resolve_discord_exe(db: DiscordGamesDB, game: GameRecord) -> str | None:
    """Return the primary exe, prompting the user if none found."""
    exe_name = db.get_win32_executable(game)
    if exe_name:
        return exe_name

    game_name = str(game.get("name", "Este item"))
    print_warning(f"'{game_name}' não tem executável de Windows cadastrado na base do Discord.")
    print_info("Isso acontece com apps/navegadores ou jogos de console. Você pode digitar o .exe manualmente.")
    if ask_confirm("Quer digitar o nome do .exe manualmente?"):
        exe_name = prompt_text("Nome do executável", hint="ex: jogo.exe")
        if not exe_name:
            print_warning("Operação cancelada.")
            time.sleep(0.5)
            return None
        return sanitize_relative_path(exe_name)
    return None


def database_mode(db: DiscordGamesDB, faker: GameFaker) -> None:
    """Modo de busca na base oficial do Discord (suporta iniciar 1 ou vários jogos de uma vez)."""
    clear_screen()
    games_fmt = f"{len(db.games):,}".replace(",", ".")
    print_boxed_title(
        "BUSCAR JOGO NO DISCORD",
        subtitle=f"Base: {db.source} ({games_fmt} jogos) · Dica: use Espaço na lista para marcar vários jogos",
        color=Colors.CYAN,
    )

    query = prompt_text("Nome ou sigla do jogo", hint="vazio ou 'voltar' para cancelar")
    if query.lower() in ("voltar", "back", "b", ""):
        return

    selected_games = _pick_discord_games(db, query)
    if not selected_games:
        return

    clear_screen()
    # Resolve .exe de cada jogo selecionado
    plan: list[tuple[str, str]] = []
    for game in selected_games:
        exe_name = _resolve_discord_exe(db, game)
        if exe_name:
            plan.append((str(game.get("name", "Jogo")), exe_name))

    if not plan:
        return

    if len(plan) == 1:
        game_name, exe_name = plan[0]
        rows = [
            ("Jogo", game_name),
            ("Executável", exe_name),
            ("Destino", str(faker.chosen_path / config.FAKE_EXE_DIR / exe_name)),
            ("Cronômetro", f"{config.format_timer_setting()} (direto no PowerShell)"),
        ]
        print_summary_card("Resumo do jogo escolhido", rows, border_style=BLURPLE)
    else:
        rows = [(f"Jogo {idx}", f"{gname}  ({exe})") for idx, (gname, exe) in enumerate(plan, 1)]
        rows.append(("Cronômetro", f"{config.format_timer_setting()} cada (rodando juntos no PowerShell)"))
        print_summary_card(f"Lançamento em lote ({len(plan)} jogos)", rows, border_style=BLURPLE)

    if not ask_confirm("Criar e iniciar agora?"):
        print_warning("Operação cancelada.")
        time.sleep(0.5)
        return

    started = 0
    for game_name, exe_name in plan:
        result = faker.create_fake_game(exe_name, game_name=game_name)
        if result and faker.launch_executable(result, game_name=game_name):
            config.record_recent_game(game_name, exe_name, mode="discord")
            started += 1

    if started:
        print_summary_card(
            "Missão em andamento!" if started == 1 else f"{started} missões em andamento!",
            [
                ("Status", "Cronômetro(s) rodando ao vivo no menu principal"),
                ("Dica", "Confira no Discord se o progresso da missão começou a subir"),
            ],
            border_style=DISCORD_GREEN,
        )

    pause()
