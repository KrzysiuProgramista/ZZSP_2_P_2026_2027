from types import SimpleNamespace

import pytest

import src.game as game_module
from src.game import Game, MUSIC_PATH, MUSIC_VOLUME


@pytest.fixture
def game():
    item = Game.__new__(Game)
    item.music_muted = False
    item.music_available = False
    return item


@pytest.fixture
def fake_music(monkeypatch):
    calls = {"load": [], "volume": [], "play": []}
    music = SimpleNamespace(
        load=lambda path: calls["load"].append(path),
        set_volume=lambda volume: calls["volume"].append(volume),
        play=lambda loops: calls["play"].append(loops),
    )
    mixer = SimpleNamespace(get_init=lambda: True, music=music)
    monkeypatch.setattr(game_module.pygame, "mixer", mixer)
    return calls


def test_music_starts_and_loops_background_track(game, fake_music):
    game._start_background_music()

    assert fake_music["load"] == [MUSIC_PATH]
    assert fake_music["volume"] == [MUSIC_VOLUME]
    assert fake_music["play"] == [-1]
    assert game.music_available is True


def test_music_toggle_mutes_and_unmutes_without_restarting(game, fake_music):
    game.music_available = True

    assert game._toggle_music() is True
    assert game.music_muted is True
    assert game._toggle_music() is False
    assert game.music_muted is False
    assert fake_music["volume"] == [0.0, MUSIC_VOLUME]
    assert fake_music["play"] == []


def test_m_key_toggles_music_without_ui_controls(game, fake_music, monkeypatch):
    game.music_available = True
    key_event = SimpleNamespace(type=game_module.pygame.KEYDOWN, key=game_module.pygame.K_m)
    monkeypatch.setattr(game_module.pygame, "event", SimpleNamespace(get=lambda: [key_event]))

    game._handle_events()

    assert game.music_muted is True
    assert fake_music["volume"] == [0.0]


def test_music_toggle_is_safe_when_audio_is_unavailable(game, fake_music):
    game.music_available = False

    assert game._toggle_music() is False
    assert game.music_muted is False
    assert fake_music["volume"] == []
