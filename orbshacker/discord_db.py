"""
discord_db.py – DiscordGamesDB class and database search mode.
"""

from typing import TypedDict
import time

from . import config
from .path_utils import sanitize_relative_path
from .faker import GameFaker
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
    print_games_table,
    print_info,
    print_success,
    print_summary_card,
    print_warning,
    prompt_text,
)
from .net import fetch_json
from .errors import NetworkError, DatabaseLoadError


class ExecutableEntry(TypedDict, total=False):
    os: str
    name: str


class GameRecord(TypedDict, total=False):
    id: str
    name: str
    aliases: list[str]
    executables: list[ExecutableEntry]


class DiscordGamesDB:
    """Loads and searches the Discord-detectable games database."""

    def __init__(self):
        self.games: list[GameRecord] = []
        self.source: str | None = None
        self._load()

    def _load(self):
        """Load games from Discord API or GitHub backup."""
        if self._load_from_discord_api():
            return
        print_warning("API do Discord indisponível no momento, tentando backup do GitHub...")
        if self._load_from_github():
            return
        raise DatabaseLoadError("Não foi possível carregar a lista de jogos de nenhuma fonte.")

    def _load_from_discord_api(self) -> bool:
        try:
            loading_animation("Conectando à base oficial do Discord", 0.6)
            self.games = fetch_json(config.DISCORD_API_URL, headers=config.DISCORD_HEADERS)
            self.source = "Discord Oficial"
            return True
        except NetworkError as e:
            print_warning(f"Erro na API do Discord: {e}")
            return False

    def _load_from_github(self) -> bool:
        try:
            loading_animation("Carregando backup do GitHub", 0.6)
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

def _pick_discord_game(db: DiscordGamesDB, query: str) -> GameRecord | None:
    """Search the Discord DB and let the user choose a game."""
    loading_animation(f"Buscando '{query}'", 0.4)
    matches = db.search_games(query)
    if not matches:
        print_error(f"Nenhum jogo encontrado para '{query}'.")
        print_info("Tente outro nome, sigla (ex: PUBG, LoL) ou use o Modo Steam Quest.")
        time.sleep(1.2)
        return None

    print_success(f"Encontrei {len(matches)} resultado(s):")
    print_games_table(matches, has_exe_fn=lambda g: db.get_win32_executable(g) is not None)

    if len(matches) == 1:
        raw = prompt_text("Digite 1 para selecionar", hint="ou Enter para escolher, 'voltar' para cancelar", default="1")
    else:
        raw = prompt_text(f"Escolha o número [1-{len(matches)}]", hint="ou 'voltar' para cancelar")

    if raw.lower() in ("voltar", "back", "b", ""):
        return None
    try:
        idx = int(raw)
        if not 1 <= idx <= len(matches):
            raise ValueError
    except ValueError:
        print_error("Digite um número válido da lista.")
        time.sleep(0.9)
        return None
    return matches[idx - 1]


def _resolve_discord_exe(db: DiscordGamesDB, game: GameRecord) -> str | None:
    """Return the primary exe, prompting the user if none found."""
    exe_name = db.get_win32_executable(game)
    if exe_name:
        return exe_name

    print_warning("Esse item não tem um executável de Windows cadastrado na base do Discord.")
    print_info("Isso acontece com apps/navegadores ou jogos só de console. Você ainda pode digitar o .exe manualmente.")
    if ask_confirm("Quer digitar o nome do .exe manualmente?"):
        exe_name = prompt_text("Nome do executável", hint="ex: jogo.exe")
        if not exe_name:
            print_warning("Operação cancelada.")
            time.sleep(0.6)
            return None
        return sanitize_relative_path(exe_name)
    return None


def database_mode(db: DiscordGamesDB, faker: GameFaker) -> None:
    """Modo de busca na base oficial do Discord."""
    clear_screen()
    games_fmt = f"{len(db.games):,}".replace(",", ".")
    print_boxed_title(
        "BUSCAR JOGO NO DISCORD",
        subtitle=f"Base: {db.source} ({games_fmt} jogos) · Exemplos: Fortnite, Valorant, PUBG, Minecraft",
        color=Colors.CYAN,
    )

    query = prompt_text("Nome ou sigla do jogo", hint="vazio ou 'voltar' para cancelar")
    if query.lower() in ("voltar", "back", "b", ""):
        return

    selected = _pick_discord_game(db, query)
    if not selected:
        return

    exe_name = _resolve_discord_exe(db, selected)
    if not exe_name:
        return

    game_name = str(selected.get("name", "Jogo"))
    all_exes = db.get_all_executables(selected)

    rows = [
        ("Jogo", game_name),
        ("Executável", exe_name),
        ("Destino", str(faker.chosen_path / config.FAKE_EXE_DIR / exe_name)),
        ("Cronômetro", f"{config.format_timer_setting()} (direto no PowerShell)"),
    ]
    if len(all_exes) > 1:
        others = ", ".join(all_exes[1:3])
        if len(all_exes) > 3:
            others += f" (+{len(all_exes) - 3})"
        rows.append(("Outros .exe", others))

    print_summary_card("Resumo do jogo escolhido", rows, border_style=BLURPLE)

    if not ask_confirm("Criar e iniciar agora?"):
        print_warning("Operação cancelada.")
        time.sleep(0.6)
        return

    result = faker.create_fake_game(exe_name, game_name=game_name)
    if result:
        faker.launch_executable(result, game_name=game_name)
        print_summary_card(
            "Missão em andamento!",
            [
                ("Jogo", game_name),
                ("Status", "Cronômetro rodando em segundo plano"),
                ("Dica", "Confira no Discord se o progresso da missão começou a subir"),
            ],
            border_style=DISCORD_GREEN,
        )

    pause()
