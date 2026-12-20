from unittest.mock import patch

import pytest

from src.enemies.enemy import Enemy
from src.wave import Wave


class DummyEnemy(Enemy):
    def __init__(self, waypoints):
        super().__init__(waypoints)
        self.hp = self.max_hp = 10
        self.speed = 10


class DummyBoss(DummyEnemy):
    pass


@pytest.fixture
def wave(waypoints):
    with patch.object(Wave, "_pick_enemy_type", side_effect=lambda index=0: DummyEnemy(waypoints)):
        return Wave(1, waypoints)


def test_wave_one_has_five_enemies(wave):
    assert len(wave.enemy_queue) == 5


@pytest.mark.parametrize("number,quantity,boss", [(1, 5, False), (5, 14, True), (10, 24, True)])
def test_wave_size_and_boss_presence(waypoints, number, quantity, boss):
    with patch.object(Wave, "_pick_enemy_type", side_effect=lambda index=0: DummyEnemy(waypoints)), \
         patch("src.wave.BossEnemy", side_effect=lambda points: DummyBoss(points)):
        current = Wave(number, waypoints)
    assert len(current.enemy_queue) == quantity
    assert any(isinstance(e, DummyBoss) for e in current.enemy_queue) is boss


def test_wave_scaling_increases_health_and_speed(waypoints):
    with patch.object(Wave, "_pick_enemy_type", side_effect=lambda index=0: DummyEnemy(waypoints)):
        current = Wave(2, waypoints)
    assert current.enemy_queue[0].hp == 12
    assert current.enemy_queue[0].speed == 11


def test_spawn_next_removes_first_enemy(wave):
    first = wave.enemy_queue[0]
    assert wave.spawn_next() is first
    assert len(wave.enemy_queue) == 4


def test_spawn_next_returns_none_for_empty_queue(wave):
    wave.enemy_queue.clear()
    assert wave.spawn_next() is None


def test_first_update_spawns_immediately(wave):
    assert isinstance(wave.update(0), DummyEnemy)


def test_update_waits_for_spawn_interval(wave):
    wave.update(0)
    assert wave.update(1) is None


def test_wave_completion_means_queue_is_empty(wave):
    wave.enemy_queue.clear()
    assert wave.is_wave_complete()
