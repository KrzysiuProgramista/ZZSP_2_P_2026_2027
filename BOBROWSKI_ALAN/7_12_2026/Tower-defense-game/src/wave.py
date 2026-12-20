import random
from src.enemies.wolf import Wolf
from src.enemies.bat import Bat
from src.enemies.swordshield import SwordShield
from src.enemies.orc import Orc
from src.enemies.spider import Spider
from src.enemies.dark_knight import DarkKnight
from src.enemies.boss_enemy import BossEnemy
from src.enemies.slime import Slime


class Wave:
    SPAWN_INTERVAL = 1.5  # seconds between each enemy spawn

    def __init__(self, wave_number, waypoints):
        self.wave_number = wave_number
        self.waypoints = waypoints
        self.spawn_interval = self.SPAWN_INTERVAL
        self.spawn_timer = 0
        self.is_complete = False

        self.enemy_queue = self._build_queue()

    # ------------------------------------------------------------------
    # Queue building
    # ------------------------------------------------------------------

    def _build_queue(self):
        """Build the ordered list of enemies to spawn this wave."""
        quantity = 5 + (self.wave_number - 1) * 2
        hp_mult = 1.20 ** (self.wave_number - 1)
        spd_mult = 1.10 ** (self.wave_number - 1)

        queue = []
        for index in range(quantity):
            enemy = self._pick_enemy_type(index)
            self._apply_scaling(enemy, hp_mult, spd_mult)
            enemy.set_spawn_offset(index * enemy.spawn_spacing)
            queue.append(enemy)

        # Every 5th wave: insert a boss at the end of the queue
        if self.wave_number % 5 == 0:
            boss = BossEnemy(self.waypoints)
            self._apply_scaling(boss, hp_mult, spd_mult)
            boss.set_spawn_offset(len(queue) * boss.spawn_spacing)
            queue.append(boss)

        return queue

    def _pick_enemy_type(self, index=0):
        """Return a new enemy instance based on wave progression."""
        if self.wave_number == 1:
            # First wave: alternate slime and wolf for a gentle intro.
            choices = [Slime, Wolf]
            return choices[index % 2](self.waypoints)
        if self.wave_number <= 3:
            # Early waves: slime still present alongside bats.
            choices = [Slime, Wolf, SwordShield, Bat]
            weights = [2, 3, 2, 2]
        elif self.wave_number <= 5:
            # Mid waves: orcs join the mix.
            choices = [Wolf, SwordShield, Bat, Orc]
            weights = [3, 2, 2, 1]
        elif self.wave_number <= 8:
            # After wave 5: spiders appear.
            choices = [Wolf, SwordShield, Bat, Orc, Spider]
            weights = [2, 2, 2, 2, 2]
        else:
            # Late waves: full enemy roster including dark knights.
            choices = [Wolf, SwordShield, Bat, Orc, Spider, DarkKnight]
            weights = [2, 2, 1, 2, 2, 1]

        enemy_class = random.choices(choices, weights=weights)[0]
        return enemy_class(self.waypoints)

    def _apply_scaling(self, enemy, hp_mult, spd_mult):
        """Scale an enemy's hp and speed in place."""
        enemy.hp = int(enemy.hp * hp_mult)
        enemy.max_hp = enemy.hp
        enemy.speed = round(enemy.speed * spd_mult, 3)

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def spawn_next(self):
        """Pop and return the next enemy from the queue, or None if empty."""
        if self.enemy_queue:
            return self.enemy_queue.pop(0)
        return None

    def update(self, dt):
        """Tick the spawn timer. Returns a new enemy when it is time to spawn, else None."""
        if not self.enemy_queue:
            return None

        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self.spawn_timer = self.spawn_interval
            return self.spawn_next()

        return None

    def is_wave_complete(self):
        """True when all enemies have been spawned from the queue."""
        return len(self.enemy_queue) == 0

"""
1. __init__(self, wave_number, waypoints) – Initializes the wave with its number, enemy path, spawn interval, spawn timer, and completion status, then builds the enemy queue.

2. _build_queue(self) – Creates the ordered list of enemies for the wave, applies health and speed scaling, sets spawn offsets, and adds a boss enemy every fifth wave.

3. _pick_enemy_type(self, index=0) – Selects and creates an enemy type based on the current wave number, using predefined choices and probabilities to control enemy variety and difficulty.

4. _apply_scaling(self, enemy, hp_mult, spd_mult) – Increases an enemy's health and movement speed according to the scaling multipliers for the current wave.

5. spawn_next(self) – Removes and returns the next enemy from the queue, or returns None if the queue is empty.

6. update(self, dt) – Updates the spawn timer and returns the next enemy when the spawn interval has elapsed.

7. is_wave_complete(self) – Checks whether all enemies have been spawned by verifying that the enemy queue is empty.
"""