import pytest


class Target:
    def __init__(self, x, path_index, hp=10):
        self.position = (x, 0)
        self.path_index = path_index
        self.hp = hp
        self.damage_taken = 0

    def take_damage(self, amount):
        self.damage_taken += amount


def test_targeting_mode_cycles_in_declared_order(tower):
    modes = []
    for _ in range(4):
        tower.cycle_targeting_mode()
        modes.append(tower.targeting_mode)
    assert modes == ["last", "strongest", "closest", "first"]


@pytest.mark.parametrize("mode,expected_index", [("first", 1), ("last", 0), ("strongest", 2), ("closest", 2)])
def test_find_target_obeys_each_priority(tower, mode, expected_index):
    targets = [Target(30, 1, 20), Target(20, 5, 10), Target(10, 3, 40)]
    tower.targeting_mode = mode
    assert tower.find_target(targets) is targets[expected_index]


def test_find_target_returns_none_for_empty_enemies(tower):
    assert tower.find_target([]) is None


def test_find_target_returns_none_when_all_enemies_are_out_of_range(tower):
    assert tower.find_target([Target(101, 1)]) is None


def test_find_target_includes_enemy_at_exact_range(tower):
    target = Target(100, 1)
    assert tower.find_target([target]) is target


def test_attack_waits_for_remaining_cooldown(tower):
    target = Target(1, 1)
    tower._attack_cooldown = 1
    assert tower.attack([target], 0.25) is None
    assert target.damage_taken == 0


def test_attack_deals_damage_and_resets_cooldown(tower):
    target = Target(1, 1)
    assert tower.attack([target], 0) is None
    assert target.damage_taken == 10
    assert tower._attack_cooldown == 0.5


def test_attack_does_not_set_cooldown_without_target(tower):
    assert tower.attack([], 0) is None
    assert tower._attack_cooldown == 0


def test_upgrade_increases_level_damage_and_range(tower):
    assert tower.upgrade() is True
    assert (tower.level, tower.damage, tower.attack_range) == (2, 15, 120)


def test_repeated_upgrade_fails_without_changing_stats(tower):
    tower.upgrade()
    before = (tower.level, tower.damage, tower.attack_range)
    assert tower.upgrade() is False
    assert (tower.level, tower.damage, tower.attack_range) == before
