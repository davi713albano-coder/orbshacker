"""Unit tests for v2.3.0 features: Clyde art, 24h cache, recents, duration parser, and Discord detection."""

import json
import time
from unittest.mock import patch

from orbshacker import config
from orbshacker.clyde_art import get_clyde_frame, get_clyde_frame_name, get_clyde_mood
from orbshacker.discord_db import DiscordGamesDB
from orbshacker.main import _parse_duration_input
from orbshacker.system_utils import _sanitize_ps_string, is_discord_running


def test_clyde_all_frames_have_exact_dimensions():
    all_frames = (
        "open", "half", "closed", "look_right", "wink",
        "sleep_1", "sleep_2", "sleep_3",
        "gamer_center", "gamer_left", "gamer_right", "gamer_blink",
        "victory_1", "victory_2",
    )
    for name in all_frames:
        art = get_clyde_frame(name, unicode_ok=True)
        lines = art.plain.splitlines()
        assert len(lines) == 12
        assert all(len(line) == 24 for line in lines)


def test_clyde_moods_and_schedule():
    assert get_clyde_mood(discord_running=False, is_playing=True) == "sleeping"
    assert get_clyde_mood(discord_running=True, is_playing=False, has_completed=False) == "idle"
    assert get_clyde_mood(discord_running=True, is_playing=True, has_completed=False) == "playing"
    assert get_clyde_mood(discord_running=True, is_playing=False, has_completed=True) == "victory"

    assert get_clyde_frame_name(1.0, discord_running=True) == "open"
    assert get_clyde_frame_name(3.84, discord_running=True) == "half"
    assert get_clyde_frame_name(3.92, discord_running=True) == "closed"
    assert get_clyde_frame_name(7.50, discord_running=True) == "look_right"
    assert get_clyde_frame_name(0.5, discord_running=False).startswith("sleep_")
    assert get_clyde_frame_name(1.2, discord_running=True, is_playing=True) == "gamer_left"
    assert get_clyde_frame_name(0.3, discord_running=True, has_completed=True) == "victory_1"
    assert get_clyde_frame_name(1.0, discord_running=True, has_completed=True) == "victory_2"


def test_parse_duration_input():
    assert _parse_duration_input("15:05") == (15, 5)
    assert _parse_duration_input("20") == (20, 0)
    assert _parse_duration_input("0:30") == (0, 30)
    assert _parse_duration_input("0:00") is None
    assert _parse_duration_input("15:60") is None
    assert _parse_duration_input("abc") is None
    assert _parse_duration_input("") is None


def test_recent_games_record_and_deduplicate(tmp_path):
    cache_dir = tmp_path / "cache"
    recent_file = cache_dir / "recent_games.json"
    with patch.object(config, "CACHE_DIR", cache_dir), \
         patch.object(config, "RECENT_GAMES_FILE", recent_file):
        assert config.load_recent_games() == []
        config.record_recent_game("Fortnite", "FortniteClient.exe", mode="discord")
        config.record_recent_game("PUBG", "TslGame.exe", mode="discord")
        config.record_recent_game("Fortnite", "FortniteClient.exe", mode="discord")

        recents = config.load_recent_games()
        assert len(recents) == 2
        assert recents[0]["name"] == "Fortnite"
        assert recents[1]["name"] == "PUBG"


def test_discord_db_loads_fresh_cache_without_network(tmp_path):
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    cache_file = cache_dir / "discord_games.json"
    cache_file.write_text(
        json.dumps(
            {
                "fetched_at": time.time(),
                "source": "Discord Oficial",
                "games": [{"id": "1", "name": "CachedGame", "executables": [{"os": "win32", "name": "cached.exe"}]}],
            }
        ),
        encoding="utf-8",
    )

    with patch.object(config, "CACHE_DIR", cache_dir), \
         patch.object(config, "GAMES_CACHE_FILE", cache_file), \
         patch("orbshacker.discord_db.fetch_json") as mock_fetch:
        db = DiscordGamesDB()
        mock_fetch.assert_not_called()
        assert len(db.games) == 1
        assert db.games[0]["name"] == "CachedGame"
        assert "cache" in (db.source or "")


def test_system_utils_helpers():
    assert _sanitize_ps_string("It's\nready") == "It''s ready"
    # Just verify is_discord_running returns a bool safely without raising
    assert isinstance(is_discord_running(use_cache=False), bool)
