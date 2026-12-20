from types import SimpleNamespace

import pytest

from src.game import Game
from src.ui_manager import HUD_HEIGHT


@pytest.fixture
def game():
    item = Game.__new__(Game)
    item.gold = 200
    item.towers = []
    item.tower_map = {}
    item.path_tiles = {(0, 0)}
    item.selected_tower_type = None
    item._invalid_placement_flashes = []
    item.stats_tracker = SimpleNamespace(record_gold_spent=lambda amount: None)
    return item


@pytest.mark.parametrize("cost,refund", [(100, 60), (125, 75), (150, 90)])
def test_sale_refunds_sixty_percent_and_removes_tower(game, cost, refund):
    tower = SimpleNamespace(cost=cost)
    game.towers.append(tower)
    game.tower_map[(1, 1)] = tower
    assert game.sell_tower_at((1, 1)) == refund
    assert game.gold == 200 + refund
    assert game.towers == []
    assert game.tower_map == {}


def test_sale_on_empty_tile_changes_nothing(game):
    before = (game.gold, list(game.towers), dict(game.tower_map))
    assert game.sell_tower_at((2, 2)) == 0
    assert (game.gold, game.towers, game.tower_map) == before


def test_second_sale_does_not_refund_again(game):
    tower = SimpleNamespace(cost=100)
    game.towers.append(tower)
    game.tower_map[(1, 1)] = tower
    assert game.sell_tower_at((1, 1)) == 60
    assert game.sell_tower_at((1, 1)) == 0
    assert game.gold == 260


def test_placement_rejects_insufficient_gold_without_state_change(game):
    game.selected_tower_type = "archer"
    game.gold = 99
    game._try_place_tower((60, 100))
    assert game.gold == 99
    assert game.towers == []
    assert game.tower_map == {}


def test_placement_rejects_path_tile_without_spending_gold(game):
    game.selected_tower_type = "archer"
    game._try_place_tower((20, 60))
    assert game.gold == 200
    assert game.towers == []


def test_placement_rejects_occupied_tile_without_spending_gold(game, monkeypatch):
    class FakeTower:
        def __init__(self, position):
            self.position = position
            self.cost = 100

    monkeypatch.setitem(__import__("src.game", fromlist=["TOWER_CLASSES"]).TOWER_CLASSES, "archer", FakeTower)
    game.selected_tower_type = "archer"
    existing = SimpleNamespace(cost=100)
    game.towers.append(existing)
    game.tower_map[(60 // 40, (100 - HUD_HEIGHT) // 40)] = existing
    game._try_place_tower((60, 100))
    assert game.gold == 200
    assert game.towers == [existing]


def test_placement_spends_gold_and_records_tower(game, monkeypatch):
    class FakeTower:
        def __init__(self, position):
            self.position = position
            self.cost = 100

    monkeypatch.setitem(__import__("src.game", fromlist=["TOWER_CLASSES"]).TOWER_CLASSES, "archer", FakeTower)
    game.selected_tower_type = "archer"
    game._try_place_tower((60, 100))
    assert game.gold == 100
    assert len(game.towers) == 1
    tile = next(iter(game.tower_map))
    assert game.tower_map[tile] is game.towers[0]
