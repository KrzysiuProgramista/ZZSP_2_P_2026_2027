# Test suite audit and design matrix

## Existing test audit

The original tests cover `StatsTracker` CSV recording and aggregation, plus game statistics aggregation helpers. They do not directly exercise tower targeting, attack cooldowns, upgrades, enemy movement or damage, wave construction and spawn timing, or tower placement and sales. The existing suite checks several empty and malformed statistics inputs, but it does not cover the gameplay boundaries listed in the lab. Most assertions inspect returned values and calculated summaries; the original suite does not verify game economy state changes. A statistics aggregation test could still pass if combat targeting were broken because it never calls tower combat code. The new tests use fake enemies and a `Game` instance without running its graphical constructor, so they do not depend on a display or asset loading. The statistics tests still use temporary CSV files and patch the data path.

## Test matrix

| Component | Happy path | Empty/missing | Boundary | Invalid/repeated | State check |
| --- | --- | --- | --- | --- | --- |
| Tower | Target priorities, attack, upgrade | Empty enemies/no target | Exact attack range, cooldown | Four-mode cycle, second upgrade | Damage and cooldown change; failed upgrade is unchanged |
| Enemy | Movement, spawn offset, damage | Final path state | Exact waypoint, lethal damage | Zero-length segment, nonpositive offset, overkill | Position/index and health/death state |
| Wave | Queue, scaling, first spawn | Empty queue | Waves 1, 5 and 10 | Spawn interval wait | Queue shrinks and completion follows emptiness |
| Game economy | Place and sell | Sell empty tile | Refund rates for 100/125/150 | Insufficient gold, repeated sale, blocked path | Gold, tower list and tile map stay consistent |

## Coverage and pair review

The new tests cover at least 30 meaningful cases, use reusable fixtures, and use parametrization in multiple files. The full coverage run passed all 144 tests and reported 21% overall coverage; the directly tested `Tower`, `Enemy`, `Wave`, and `Game` modules reported 77%, 73%, 76%, and 10% respectively. The low overall and `Game` figures reflect the game’s large graphical and UI surface, while economy placement and resale paths are exercised through a headless instance. Uncovered branches include click handling outside the dedicated sell action, rendering methods, invalid tower targeting-mode values, and some wave enemy-type selection branches. For manual pair review, the cases are named around the behaviour they check; a reviewer should pay particular attention to enemy path progression and screen-to-tile coordinates. No test starts the game display. A complete classroom pair review still requires another student to inspect this suite.
