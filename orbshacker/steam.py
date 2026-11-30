"""
steam.py – Steam quest helpers: registry, API, appmanifest, and quest mode UI.
"""

import os
import sys
import time
from typing import Any, TypedDict, cast
from pathlib import Path

from . import config
from .path_utils import sanitize_filename, sanitize_path_segment, sanitize_relative_path
from .faker import GameFaker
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
    print_steam_table,
    print_success,
    print_summary_card,
    print_warning,
    prompt_text,
)
from .net import fetch_json
from .errors import NetworkError


class SteamAppInfo(TypedDict):
    name: str
    installdir: str
    executable: str
    depot_id: str | None


class SteamStoreItem(TypedDict):
    id: int
    name: str


class SteamLaunchEntry(TypedDict, total=False):
    executable: str
    config: dict[str, str]


SteamLaunchMap = dict[str, SteamLaunchEntry]
SteamDataMap = dict[str, Any]

# Windows registry – optional
try:
    import winreg as _winreg
except ImportError:
    _winreg = None


# ── Registry helpers ──────────────────────────────────────────────────────────

def get_steam_path() -> Path | None:
    """Read Steam installation path from Windows registry."""
    if sys.platform != "win32" or _winreg is None:
        return None
    try:
        key = _winreg.OpenKey(_winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        value, _ = _winreg.QueryValueEx(key, "SteamPath")
        _winreg.CloseKey(key)
        return Path(value)
    except Exception:
        fallback = Path("C:/Program Files (x86)/Steam")
        return fallback if fallback.exists() else None


def get_steam_user_id() -> str:
    """Read the currently logged-in Steam user ID from registry."""
    if sys.platform != "win32" or _winreg is None:
        return "0"
    try:
        key = _winreg.OpenKey(_winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\ActiveProcess")
        value, _ = _winreg.QueryValueEx(key, "ActiveUser")
        _winreg.CloseKey(key)
        steam_id_64 = int(value) + 76561197960265728
        return str(steam_id_64)
    except Exception:
        return "0"


# ── API helpers ───────────────────────────────────────────────────────────────

def _pick_windows_exe(launch: SteamLaunchMap) -> str | None:
    """Return the first Windows .exe found in a SteamCMD launch dict."""
    for key in sorted(launch.keys()):
        entry = launch[key]
        oslist = entry.get("config", {}).get("oslist", "windows")
        if "windows" in oslist or oslist == "":
            exe = entry.get("executable", "")
            if exe.endswith(".exe"):
                return exe.replace("\\", "/")
    return None


def _resolve_executable(appid: int, installdir: str, launch: SteamLaunchMap) -> str:
    """Resolve the executable path, including known games with nonstandard launch metadata."""
    if appid == 4080220:
        return "fc27.exe"

    executable = _pick_windows_exe(launch)
    if not executable:
        executable = installdir.split("/")[-1] + ".exe"
    return sanitize_relative_path(executable)


def fetch_steam_app_info(appid: int) -> SteamAppInfo | None:
    """Fetch app info from SteamCMD API. Returns dict or None on failure."""
    url = f"{config.STEAMCMD_API_URL}/{appid}"
    try:
        loading_animation(f"Consultando metadados do AppID {appid}", 0.6)
        data = cast(SteamDataMap, fetch_json(url))

        data_root = cast(dict[str, SteamDataMap], data.get("data", {}))
        app_data = data_root.get(str(appid), {})
        common_cfg = cast(dict[str, str], app_data.get("common", {}))
        app_cfg = cast(dict[str, Any], app_data.get("config", {}))

        raw_name = common_cfg.get("name", f"App {appid}")
        name = sanitize_filename(raw_name)
        raw_installdir = str(app_cfg.get("installdir", raw_name))
        installdir = sanitize_path_segment(raw_installdir) or name
        launch_map = cast(SteamLaunchMap, app_cfg.get("launch", {}))
        executable = _resolve_executable(appid, installdir, launch_map)

        depots = cast(dict[str, Any], app_data.get("depots", {}))
        depot_id = next((key for key in depots.keys() if key.isdigit()), None)
        return {"name": name, "installdir": installdir, "executable": executable, "depot_id": depot_id}

    except NetworkError as e:
        print_warning(f"Erro na API SteamCMD: {e}")
        return None


def search_steam_games(query: str) -> list[SteamStoreItem]:
    """Search Steam store. Returns list of {id, name} dicts."""
    try:
        loading_animation(f"Pesquisando '{query}' na Steam", 0.5)
        data = cast(dict[str, Any], fetch_json(
            config.STEAM_STORE_SEARCH_URL,
            params={"term": query, "l": "english", "cc": "US"},
        ))
        return cast(list[SteamStoreItem], data.get("items", []))
    except NetworkError as e:
        print_warning(f"Erro na busca da Steam: {e}")
        return []


# ── Appmanifest generation ────────────────────────────────────────────────────

_ACF_TEMPLATE = '''"AppState"
{{
\t"appid"\t\t"{appid}"
\t"universe"\t\t"1"
\t"LauncherPath"\t\t"{launcher}"
\t"name"\t\t"{name}"
\t"StateFlags"\t\t"1026"
\t"installdir"\t\t"{installdir}"
\t"LastUpdated"\t\t"0"
\t"LastPlayed"\t\t"0"
\t"SizeOnDisk"\t\t"0"
\t"StagingSize"\t\t"1073741824"
\t"buildid"\t\t"0"
\t"LastOwner"\t\t"{owner}"
\t"DownloadType"\t\t"1"
\t"UpdateResult"\t\t"4"
\t"BytesToDownload"\t\t"1073741824"
\t"BytesDownloaded"\t\t"27262976"
\t"BytesToStage"\t\t"1073741824"
\t"BytesStaged"\t\t"27262976"
\t"TargetBuildID"\t\t"0"
\t"AutoUpdateBehavior"\t\t"0"
\t"AllowOtherDownloadsWhileRunning"\t\t"0"
\t"ScheduledAutoUpdate"\t\t"0"
\t"InstalledDepots"
\t{{
\t}}
\t"StagedDepots"
\t{{{staged}
\t}}
\t"UserConfig"
\t{{
\t}}
\t"MountedConfig"
\t{{
\t}}
}}
'''

_STAGED_DEPOT_TEMPLATE = '''
\t\t"{depot_id}"
\t\t{{
\t\t\t"manifest"\t\t"0"
\t\t\t"size"\t\t"1073741824"
\t\t\t"dlcappid"\t\t"0"
\t\t}}'''


def generate_appmanifest(
    appid: int,
    name: str,
    installdir: str,
    steam_path: Path,
    depot_id: str | None = None,
) -> Path | None:
    """Generate a realistic appmanifest_<appid>.acf (StateFlags 1026)."""
    acf_content = _ACF_TEMPLATE.format(
        appid=appid,
        launcher=str(steam_path / "steam.exe").replace("/", "\\\\"),
        name=name,
        installdir=installdir,
        owner=get_steam_user_id(),
        staged=_STAGED_DEPOT_TEMPLATE.format(depot_id=depot_id) if depot_id else "",
    )
    acf_path = steam_path / "steamapps" / f"appmanifest_{appid}.acf"
    try:
        acf_path.parent.mkdir(parents=True, exist_ok=True)
        with open(acf_path, "w", encoding="utf-8") as f:
            f.write(acf_content)
        print_success(f"Manifesto criado: {acf_path}")
        return acf_path
    except Exception as e:
        print_error(f"Não foi possível criar o appmanifest: {e}")
        return None


# ── Interactive UI for Steam Quest Mode ───────────────────────────────────────

def _resolve_steam_path() -> Path | None:
    """Auto-detect or prompt for Steam path."""
    steam_path = get_steam_path()
    if steam_path and steam_path.exists():
        return steam_path
    print_warning("Não encontrei a pasta da Steam automaticamente.")
    manual = prompt_text("Caminho da pasta da Steam", hint="ex: C:/Program Files (x86)/Steam")
    if not manual:
        print_error("Nenhum caminho informado. Cancelando.")
        return None
    return Path(manual)


def _pick_steam_game(query: str) -> SteamStoreItem | None:
    """Search Steam and let the user choose a game."""
    results = search_steam_games(query)
    if not results:
        print_error(f"Nenhum resultado encontrado na Steam para '{query}'.")
        print_info("Tente outro termo de busca.")
        time.sleep(1.0)
        return None

    print_success(f"Encontrei {len(results)} resultado(s) na Steam:")
    print_steam_table(results)

    if len(results) == 1:
        raw = prompt_text("Digite 1 para selecionar", hint="ou Enter para confirmar, 'voltar' para cancelar", default="1")
    else:
        raw = prompt_text(f"Escolha o número [1-{len(results)}]", hint="ou 'voltar' para cancelar")

    if raw.lower() in ("voltar", "back", "b", ""):
        return None
    try:
        idx = int(raw)
        if not 1 <= idx <= len(results):
            raise ValueError
    except ValueError:
        print_error("Seleção inválida.")
        time.sleep(0.8)
        return None
    return results[idx - 1]


def _prompt_app_info_manually(appid: int) -> SteamAppInfo:
    """Fallback: ask user to type Steam app info."""
    print_warning("Não foi possível puxar os detalhes automaticamente. Preencha abaixo:")
    name_raw = prompt_text("Nome do jogo", default=f"App {appid}")
    install_raw = prompt_text("Pasta em steamapps/common", default=f"App{appid}")
    exe_raw = prompt_text("Executável", hint="ex: Bin/Game.exe", default="Game.exe")
    return {
        "name": sanitize_filename(name_raw),
        "installdir": sanitize_path_segment(install_raw),
        "executable": sanitize_relative_path(exe_raw),
        "depot_id": None,
    }


def steam_quest_mode(faker: GameFaker) -> None:
    """Modo Steam Quest – gera appmanifest + exe falso dentro da pasta da Steam."""
    clear_screen()
    print_boxed_title(
        "MODO STEAM QUEST",
        subtitle="Para missões que checam a Steam (ex: Marathon, Toxic Commando). Dica: se for Demo, inclua 'Demo' na busca.",
        color=Colors.YELLOW,
    )

    steam_path = _resolve_steam_path()
    if not steam_path:
        pause()
        return
    print_success(f"Steam encontrada em: {steam_path}")
    print()

    query = prompt_text("Nome do jogo na Steam", hint="vazio ou 'voltar' para cancelar")
    if query.lower() in ("voltar", "back", "b", ""):
        return

    game = _pick_steam_game(query)
    if not game:
        return

    appid = int(game["id"])
    print_success(f"Selecionado: {game['name']} (AppID: {appid})")
    info = fetch_steam_app_info(appid) or _prompt_app_info_manually(appid)

    print_summary_card(
        "Dados detectados",
        [
            ("Jogo", info["name"]),
            ("Pasta na Steam", info["installdir"]),
            ("Executável", info["executable"]),
        ],
        border_style=DISCORD_GOLD,
    )

    override = prompt_text("Trocar caminho do executável?", hint="deixe vazio para manter")
    if override:
        info["executable"] = sanitize_relative_path(override)
    info["installdir"] = sanitize_path_segment(info["installdir"])

    exe_full_path = f"{info['installdir']}/{info['executable']}"
    fake_exe_path = steam_path / "steamapps" / "common" / exe_full_path.replace("/", os.sep)
    manifest_target = steam_path / "steamapps" / f"appmanifest_{appid}.acf"

    print_summary_card(
        "Resumo da simulação Steam",
        [
            ("AppManifest", str(manifest_target)),
            ("Executável falso", str(fake_exe_path)),
            ("Cronômetro", f"{config.format_timer_setting()} (direto no PowerShell)"),
        ],
        border_style=BLURPLE,
    )

    if not ask_confirm("Criar arquivos e iniciar agora?"):
        print_warning("Operação cancelada.")
        time.sleep(0.6)
        return

    acf = generate_appmanifest(
        appid, info["name"], info["installdir"], steam_path, depot_id=info.get("depot_id")
    )
    if not acf:
        print_error("Falha ao criar o appmanifest. Abortando.")
        pause()
        return

    faker.register_created_file(acf)

    try:
        loading_animation(f"Criando {info['executable'].split('/')[-1]}", 0.5)
        config.STEAM_MANIFEST_PATH = acf
        faker.copy_exe_to(fake_exe_path, game_name=info["name"])
        print_success(f"Executável criado em: {fake_exe_path}")
    except Exception as e:
        print_error(f"Falha ao copiar executável: {e}")
        pause()
        return
    finally:
        if hasattr(config, "STEAM_MANIFEST_PATH"):
            delattr(config, "STEAM_MANIFEST_PATH")

    faker.launch_executable(fake_exe_path, game_name=info["name"])
    print_summary_card(
        "Steam Quest em andamento!",
        [
            ("Jogo", info["name"]),
            ("Status", "Manifesto + processo rodando"),
            ("Dica", "Deixe o cronômetro aberto até o Discord concluir a missão"),
        ],
        border_style=DISCORD_GREEN,
    )
    pause()
