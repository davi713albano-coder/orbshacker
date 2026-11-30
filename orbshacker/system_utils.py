"""
system_utils.py – Utilitários nativos do Windows (detecção do Discord e notificações).

Usa apenas biblioteca padrão do Python (ctypes, winsound, subprocess) sem
dependências extras e sem abrir janelas visíveis.
"""

from __future__ import annotations

import ctypes
import subprocess
import sys
import threading
import time
from ctypes import wintypes

_DISCORD_EXE_NAMES = frozenset(
    {
        "discord.exe",
        "discordptb.exe",
        "discordcanary.exe",
        "discorddevelopment.exe",
    }
)

_discord_cache_result: bool = False
_discord_cache_ts: float = 0.0
_DISCORD_CACHE_TTL: float = 3.0


class _PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


def _scan_windows_processes_for_discord() -> bool:
    """Verifica rapidamente (<1ms) se algum processo do Discord está aberto no Windows."""
    if sys.platform != "win32":
        return False

    TH32CS_SNAPPROCESS = 0x00000002
    INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

    kernel32 = ctypes.windll.kernel32
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel32.Process32FirstW.restype = wintypes.BOOL
    kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    kernel32.Process32NextW.restype = wintypes.BOOL
    kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]

    snapshot = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snapshot == INVALID_HANDLE_VALUE or not snapshot:
        return False

    try:
        entry = _PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
        if not kernel32.Process32FirstW(snapshot, ctypes.byref(entry)):
            return False
        while True:
            if entry.szExeFile.lower() in _DISCORD_EXE_NAMES:
                return True
            if not kernel32.Process32NextW(snapshot, ctypes.byref(entry)):
                break
        return False
    finally:
        kernel32.CloseHandle(snapshot)


def is_discord_running(use_cache: bool = True) -> bool:
    """Retorna True se o Discord (estável, PTB ou Canary) estiver aberto."""
    global _discord_cache_result, _discord_cache_ts
    now = time.monotonic()
    if use_cache and (now - _discord_cache_ts) < _DISCORD_CACHE_TTL:
        return _discord_cache_result
    try:
        result = _scan_windows_processes_for_discord()
    except Exception:
        result = False
    _discord_cache_result = result
    _discord_cache_ts = now
    return result


def _sanitize_ps_string(text: str) -> str:
    return text.replace("'", "''").replace("\r", " ").replace("\n", " ")


def _send_windows_toast(title: str, message: str) -> None:
    """Envia uma notificação nativa discreta no Windows em background."""
    if sys.platform != "win32":
        return

    safe_title = _sanitize_ps_string(title)
    safe_msg = _sanitize_ps_string(message)

    ps_script = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$n = New-Object System.Windows.Forms.NotifyIcon; "
        "$n.Icon = [System.Drawing.SystemIcons]::Information; "
        "$n.BalloonTipTitle = '" + safe_title + "'; "
        "$n.BalloonTipText = '" + safe_msg + "'; "
        "$n.Visible = $true; "
        "$n.ShowBalloonTip(5000); "
        "Start-Sleep -Seconds 6; "
        "$n.Dispose()"
    )
    try:
        subprocess.Popen(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script],
            creationflags=subprocess.CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
    except Exception:
        pass


def notify_quest_complete(game_name: str, play_sound: bool = True, show_toast: bool = True) -> None:
    """Toca um aviso sonoro discreto e exibe notificação do Windows ao concluir missão."""
    if sys.platform != "win32":
        return

    if play_sound:
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            pass

    if show_toast:
        title = "Orbshacker — Missão concluída!"
        msg = f"{game_name} zerou o cronômetro. Já pode resgatar os Orbs no Discord!"
        threading.Thread(
            target=_send_windows_toast,
            args=(title, msg),
            daemon=True,
        ).start()
