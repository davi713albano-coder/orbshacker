"""Tests verifying that fake game processes create a visible GUI window for Discord detection."""

import ctypes
import sys
import time
from unittest.mock import patch

import pytest

from orbshacker import config
from orbshacker.faker import GameFaker, _TIMER_PYW_CODE


def test_timer_pyw_code_creates_tkinter_window():
    assert "import tkinter as tk" in _TIMER_PYW_CODE
    assert "tk.Tk()" in _TIMER_PYW_CODE
    assert "root.mainloop()" in _TIMER_PYW_CODE


def _has_visible_window(pid: int) -> tuple[bool, str]:
    """Check via Win32 EnumWindows + IsWindowVisible whether *pid* owns a visible top-level window."""
    user32 = ctypes.windll.user32
    found = {"visible": False, "title": ""}

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def _callback(hwnd, _lparam):
        proc_id = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc_id))
        if proc_id.value == pid and user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if buf.value:
                found["visible"] = True
                found["title"] = buf.value
                return False
        return True

    user32.EnumWindows(WNDENUMPROC(_callback), 0)
    return found["visible"], found["title"]


@pytest.mark.skipif(sys.platform != "win32", reason="Win32 window detection test")
def test_launched_fake_game_has_visible_window(tmp_path):
    faker = GameFaker()
    with patch.object(config, "CHOSEN_FOLDER", tmp_path), \
         patch.object(config, "AUTO_DELETE", False), \
         patch.object(config, "TIMER_MINUTES", 0), \
         patch.object(config, "TIMER_EXTRA_SECONDS", 10), \
         patch("orbshacker.faker.loading_animation"):
        exe_path = faker.create_fake_game("testgame.exe", game_name="Test Quest Game")
        assert exe_path is not None and exe_path.exists()

        ok = faker.launch_executable(exe_path, game_name="Test Quest Game")
        assert ok is True

        proc = faker._processes[-1]
        try:
            visible = False
            title = ""
            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline:
                assert proc.poll() is None, "Fake game process exited prematurely"
                visible, title = _has_visible_window(proc.pid)
                if visible:
                    break
                time.sleep(0.1)

            assert visible is True, "Fake game process must have a visible Win32 window for Discord detection"
            assert "Test Quest Game" in title
        finally:
            faker.stop_all_sessions()
