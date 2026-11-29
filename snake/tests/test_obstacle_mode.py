"""Unit tests for the Obstacle Course mode of Neon Serpent (pure logic, no pygame).

Run from the snake/ folder:

    python -m unittest discover -s tests -t . -v

Conventions used below: every test follows arrange -> act -> assert, random
behaviour is always seeded, and no test needs a window, sound or real time.
"""

import os
import sys
import unittest
from collections import deque

# Make `import snake` work however the tests are started.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import snake  # noqa: E402
from snake import MODES, OBSTACLE_CLEAR_AHEAD, OBSTACLE_COUNT, SnakeGame  # noqa: E402

SEEDS = range(200)          # many seeds -> a layout bug is very unlikely to hide


def run_until_dead(game, max_steps=600):
    """Advance 1/60 s frames until the game ends. Returns every event seen."""
    events = []
    for _ in range(max_steps):
        events.extend(game.step())
        if game.phase != "playing":
            break
    return events


def tick_once(game):
    """Force exactly one grid step (bypasses the frame timer)."""
    return game._tick()


class ObstacleLayoutTests(unittest.TestCase):
    """Generating obstacles at the start of a run."""

    def test_same_seed_gives_same_layout(self):
        a = SnakeGame("obstacle", seed=42)
        b = SnakeGame("obstacle", seed=42)
        self.assertEqual(a.obstacles, b.obstacles)

    def test_different_seeds_give_different_layouts(self):
        layouts = {frozenset(SnakeGame("obstacle", seed=s).obstacles)
                   for s in range(10)}
        self.assertGreater(len(layouts), 1)

    def test_layout_has_the_configured_number_of_obstacles(self):
        game = SnakeGame("obstacle", seed=3)
        self.assertEqual(len(game.obstacles), OBSTACLE_COUNT)

    def test_all_obstacles_are_inside_the_board(self):
        for seed in SEEDS:
            game = SnakeGame("obstacle", seed=seed)
            for x, y in game.obstacles:
                self.assertTrue(0 <= x < game.cols and 0 <= y < game.rows,
                                f"seed {seed}: {(x, y)} is outside the board")

    def test_no_obstacle_overlaps_the_starting_snake(self):
        for seed in SEEDS:
            game = SnakeGame("obstacle", seed=seed)
            self.assertFalse(game.obstacles & set(game.body),
                             f"seed {seed}: obstacle on the snake")

    def test_no_obstacle_overlaps_the_apple(self):
        for seed in SEEDS:
            game = SnakeGame("obstacle", seed=seed)
            self.assertIsNotNone(game.apple)
            self.assertNotIn(game.apple, game.obstacles,
                             f"seed {seed}: apple spawned on an obstacle")

    def test_no_obstacle_overlaps_special_pickups(self):
        for seed in range(50):
            game = SnakeGame("obstacle", seed=seed)
            game.specials.clear()
            for _ in range(3):                       # spawn the maximum
                game.since_special = snake.SPECIAL_EVERY
                game._maybe_spawn_special()
            self.assertGreater(len(game.specials), 0)
            for pickup in game.specials:
                self.assertNotIn(pickup.pos, game.obstacles,
                                 f"seed {seed}: {pickup.kind} on an obstacle")

    def test_lane_in_front_of_the_head_is_clear(self):
        # Edge: the snake must not die before the player can react.
        for seed in SEEDS:
            game = SnakeGame("obstacle", seed=seed)
            hx, hy = game.body[0]
            for i in range(1, OBSTACLE_CLEAR_AHEAD + 1):
                self.assertNotIn((hx + i, hy), game.obstacles,
                                 f"seed {seed}: obstacle {i} cells ahead")

    def test_every_free_cell_is_reachable_from_the_head(self):
        # Stretch goal: BFS proves the apple can never be walled off.
        for seed in SEEDS:
            game = SnakeGame("obstacle", seed=seed)
            seen = {game.body[0]}
            queue = deque(seen)
            while queue:
                x, y = queue.popleft()
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    cell = (x + dx, y + dy)
                    inside = 0 <= cell[0] < game.cols and 0 <= cell[1] < game.rows
                    if inside and cell not in game.obstacles and cell not in seen:
                        seen.add(cell)
                        queue.append(cell)
            self.assertEqual(len(seen), game.cols * game.rows - len(game.obstacles),
                             f"seed {seed}: walled-off area")

    def test_smallest_board_still_gets_a_valid_layout(self):
        # Edge: 6x6 is the minimum board; obstacles must not fill it up.
        for seed in range(50):
            game = SnakeGame("obstacle", seed=seed, cols=6, rows=6)
            self.assertLess(len(game.obstacles), 6 * 6 // 4)
            self.assertFalse(game.obstacles & set(game.body))
            self.assertNotIn(game.apple, game.obstacles)


class ObstacleCollisionTests(unittest.TestCase):
    """Moving into (or next to) obstacles."""

    def make_game(self, obstacles, body=((5, 5), (4, 5), (3, 5), (2, 5)),
                  mode="obstacle"):
        game = SnakeGame(mode, seed=1)
        game.set_state(body, direction=(1, 0), apple=(20, 15), obstacles=obstacles)
        return game

    def test_hitting_an_obstacle_ends_the_game_with_reason_obstacle(self):
        game = self.make_game(obstacles={(8, 5)})
        events = run_until_dead(game)
        self.assertEqual(game.phase, "dead")
        self.assertEqual(game.death_reason, "obstacle")
        die = [e for e in events if e["type"] == "die"]
        self.assertEqual(len(die), 1)
        self.assertEqual(die[0]["reason"], "obstacle")
        self.assertEqual(game.final_stats["reason"], "obstacle")

    def test_head_never_enters_the_obstacle_cell(self):
        game = self.make_game(obstacles={(6, 5)})
        before = list(game.body)
        tick_once(game)
        self.assertEqual(game.phase, "dead")
        self.assertEqual(list(game.body), before)       # snake did not move in

    def test_moving_without_hitting_an_obstacle_keeps_playing(self):
        game = self.make_game(obstacles={(25, 15), (26, 15)})
        for _ in range(5):
            tick_once(game)
        self.assertEqual(game.phase, "playing")
        self.assertIsNone(game.death_reason)
        self.assertEqual(game.body[0], (10, 5))

    def test_passing_right_next_to_an_obstacle_is_safe(self):
        # Edge: adjacent but not on the path -> no collision.
        game = self.make_game(obstacles={(7, 4), (7, 6)})
        for _ in range(4):
            tick_once(game)
        self.assertEqual(game.phase, "playing")
        self.assertEqual(game.body[0], (9, 5))

    def test_turning_into_an_obstacle_also_ends_the_game(self):
        game = self.make_game(obstacles={(7, 6)})
        tick_once(game)                                  # head -> (6, 5)
        self.assertTrue(game.queue_dir((0, 1)))          # turn down
        tick_once(game)                                  # head -> (6, 6), still safe
        self.assertEqual(game.phase, "playing")
        game.queue_dir((1, 0))                           # turn right into (7, 6)
        tick_once(game)
        self.assertEqual(game.death_reason, "obstacle")

    def test_walls_still_report_wall_in_obstacle_mode(self):
        game = self.make_game(obstacles=set(), body=((28, 5), (27, 5), (26, 5), (25, 5)))
        run_until_dead(game)
        self.assertEqual(game.death_reason, "wall")

    def test_no_more_events_after_the_run_has_ended(self):
        # Negative: a dead game must ignore further frames and turns.
        game = self.make_game(obstacles={(6, 5)})
        tick_once(game)
        frozen = (list(game.body), game.score, game.death_reason)
        self.assertEqual(game.step(), [])
        self.assertFalse(game.queue_dir((0, 1)))
        self.assertEqual((list(game.body), game.score, game.death_reason), frozen)


class ObstacleResetTests(unittest.TestCase):
    def test_reset_builds_a_fresh_valid_state(self):
        game = SnakeGame("obstacle", seed=5)
        original = set(game.obstacles)
        run_until_dead(game)
        game.score = 123
        game.obstacles = {(0, 0)}                        # corrupt the layout

        game.reset()

        self.assertEqual(game.phase, "playing")
        self.assertIsNone(game.death_reason)
        self.assertEqual(game.score, 0)
        self.assertEqual(game.obstacles, original)       # same seed -> same layout
        self.assertFalse(game.obstacles & set(game.body))
        self.assertNotIn(game.apple, game.obstacles)

    def test_reset_clears_leftover_pickups_and_progress(self):
        game = SnakeGame("obstacle", seed=6)
        game.specials.append(snake.Pickup("golden", 1, 1, 5.0))
        game.eaten = 9
        game.reset()
        self.assertEqual(game.specials, [])
        self.assertEqual(game.eaten, 0)


class ExistingModesUnchangedTests(unittest.TestCase):
    """Regression: the new mode must not change Classic, Wrap or Sprint."""

    def test_old_modes_have_no_obstacles(self):
        for mode in ("classic", "wrap", "sprint"):
            game = SnakeGame(mode, seed=1)
            self.assertEqual(game.obstacles, set(), mode)
            self.assertEqual(MODES[mode].obstacles, 0, mode)

    def test_old_modes_keep_their_apple_sequence(self):
        # Pinned values recorded before the feature: obstacle generation must
        # not consume random numbers in modes without obstacles.
        self.assertEqual(SnakeGame("classic", seed=7).apple, (17, 15))
        self.assertEqual(SnakeGame("classic", seed=8).apple, (11, 12))

    def test_classic_still_dies_on_the_wall(self):
        game = SnakeGame("classic", seed=1)
        game.set_state([(28, 5), (27, 5), (26, 5), (25, 5)], apple=(5, 15))
        run_until_dead(game)
        self.assertEqual(game.death_reason, "wall")

    def test_wrap_still_wraps_around_the_edge(self):
        game = SnakeGame("wrap", seed=1)
        game.set_state([(29, 5), (28, 5), (27, 5), (26, 5)], apple=(5, 15))
        tick_once(game)
        self.assertEqual(game.phase, "playing")
        self.assertEqual(game.body[0], (0, 5))

    def test_sprint_still_ends_on_time(self):
        game = SnakeGame("sprint", seed=1)
        game.elapsed = MODES["sprint"].duration - 0.001
        game.step()
        self.assertEqual(game.death_reason, "time")

    def test_old_mode_settings_are_untouched(self):
        self.assertEqual((MODES["classic"].base, MODES["classic"].floor), (0.140, 0.060))
        self.assertFalse(MODES["classic"].wrap)
        self.assertTrue(MODES["wrap"].wrap)
        self.assertEqual(MODES["sprint"].duration, 90.0)


class InvalidModeTests(unittest.TestCase):
    """Negative tests: bad input is rejected, not silently accepted."""

    def test_unknown_mode_name_is_rejected(self):
        for bad in ("obstacles", "Obstacle Course", "OBSTACLE", "", "nope"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                SnakeGame(bad)

    def test_non_string_mode_is_rejected(self):
        for bad in (None, 3, ["obstacle"]):
            with self.assertRaises((ValueError, TypeError), msg=repr(bad)):
                SnakeGame(bad)

    def test_board_too_small_is_still_rejected(self):
        with self.assertRaises(ValueError):
            SnakeGame("obstacle", cols=5, rows=5)


if __name__ == "__main__":
    unittest.main()
