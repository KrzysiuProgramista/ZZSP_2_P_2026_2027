import pytest


def test_enemy_starts_at_first_waypoint(waypoints):
    from src.enemies.enemy import Enemy
    item = Enemy(waypoints)
    assert tuple(item.position) == waypoints[0]
    assert item.path_index == 0


def test_enemy_moves_partial_distance(enemy):
    enemy.move(0.25)
    assert tuple(enemy.position) == (25, 0)
    assert enemy.path_index == 0


def test_enemy_arrives_at_waypoint_and_advances_index(enemy):
    enemy.move(1)
    assert tuple(enemy.position) == (100, 0)
    assert enemy.path_index == 1


def test_enemy_reaches_final_waypoint(enemy):
    enemy.move(1)
    enemy.move(1)
    assert enemy.has_reached_end()
    assert tuple(enemy.position) == (100, 100)


def test_spawn_offset_places_enemy_behind_start(waypoints):
    from src.enemies.enemy import Enemy
    item = Enemy(waypoints)
    item.set_spawn_offset(20)
    assert tuple(item.position) == (-20, 0)


@pytest.mark.parametrize("distance", [0, -4])
def test_nonpositive_spawn_offset_leaves_position_unchanged(waypoints, distance):
    from src.enemies.enemy import Enemy
    item = Enemy(waypoints)
    item.set_spawn_offset(distance)
    assert tuple(item.position) == (0, 0)


def test_zero_length_segment_advances_without_moving():
    from src.enemies.enemy import Enemy
    item = Enemy([(0, 0), (0, 0), (10, 0)])
    item.move(0.1)
    assert item.path_index == 1
    assert tuple(item.position) == (0, 0)


def test_zero_damage_preserves_health(enemy):
    enemy.take_damage(0)
    assert enemy.hp == 50


def test_lethal_damage_marks_enemy_dead(enemy):
    enemy.take_damage(50)
    assert enemy.hp == 0
    assert enemy.is_dead()


def test_overkill_clamps_health_to_zero(enemy):
    enemy.take_damage(100)
    assert enemy.hp == 0
