import pytest

from src.enemies.enemy import Enemy
from src.towers.tower import Tower


@pytest.fixture
def waypoints():
    return [(0, 0), (100, 0), (100, 100)]


@pytest.fixture
def tower():
    item = Tower((0, 0), cost=100)
    item.damage = 10
    item.attack_range = 100
    item.attack_speed = 2
    return item


@pytest.fixture
def enemy(waypoints):
    item = Enemy(waypoints)
    item.hp = item.max_hp = 50
    item.speed = 100
    item.path_index = 0
    return item
