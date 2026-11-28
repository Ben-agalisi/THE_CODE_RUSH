"""Unit tests for pure game logic (Part A compatibility), telemetry, and score storage."""

import tempfile
import unittest
from pathlib import Path

from logic import (
    cars_per_spawn,
    clamp_lane,
    compute_speed_kmh,
    level_for,
    move_down,
    on_road,
    pick_free_lane,
    pick_trotro_pair,
    spawn_cars,
    speed_for,
    tick_interval_seconds,
    zone_for_level,
)
from storage import (
    load_high_score,
    load_leaderboard,
    qualifies_for_leaderboard,
    record_score,
    save_high_score,
)


class TestPartALogic(unittest.TestCase):
    def test_move_down(self):
        self.assertEqual(move_down([(0, 0), (3, 5)]), [(0, 1), (3, 6)])
        self.assertEqual(move_down([]), [])

    def test_on_road(self):
        self.assertEqual(on_road([(0, 14), (1, 15)]), [(0, 14)])
        self.assertEqual(on_road([(2, -1), (2, 0), (2, 14)]), [(2, 0), (2, 14)])

    def test_clamp_lane(self):
        self.assertEqual(clamp_lane(-1), 0)
        self.assertEqual(clamp_lane(9), 8)
        self.assertEqual(clamp_lane(3), 3)

    def test_level_for(self):
        self.assertEqual(level_for(0), 1)
        self.assertEqual(level_for(9), 1)
        self.assertEqual(level_for(10), 2)
        self.assertEqual(level_for(35), 4)

    def test_speed_for(self):
        self.assertEqual(speed_for(1), 220)
        self.assertEqual(speed_for(3), 180)
        self.assertEqual(speed_for(20), 70)

    def test_cars_per_spawn(self):
        self.assertEqual([cars_per_spawn(n) for n in (1, 2, 3, 5, 6, 9)], [1, 1, 2, 2, 3, 3])

    def test_spawn_cars_unique_lanes(self):
        spawned = spawn_cars(3)
        self.assertEqual(len(spawned), 3)
        self.assertEqual(len({lane for lane, _ in spawned}), 3)
        self.assertTrue(all(row == 0 for _, row in spawned))


class TestExtendedLogicAndStorage(unittest.TestCase):
    def test_nitro_and_throttle_tick_intervals(self):
        normal = tick_interval_seconds(1, 1.0, nitro_active=False, throttle_mode=0)
        nitro = tick_interval_seconds(1, 1.0, nitro_active=True, throttle_mode=0)
        boost = tick_interval_seconds(1, 1.0, nitro_active=False, throttle_mode=1)
        brake = tick_interval_seconds(1, 1.0, nitro_active=False, throttle_mode=-1)
        self.assertAlmostEqual(nitro, normal * 0.5)
        self.assertLess(boost, normal)
        self.assertGreater(brake, normal)

    def test_speed_kmh_and_accra_zones(self):
        cruise = compute_speed_kmh(1, False, 0)
        throttle = compute_speed_kmh(1, False, 1)
        brake = compute_speed_kmh(1, False, -1)
        nitro = compute_speed_kmh(1, True, 0)
        self.assertGreater(throttle, cruise)
        self.assertLess(brake, cruise)
        self.assertGreater(nitro, throttle)
        self.assertIn("CIRCLE", zone_for_level(1))
        self.assertIn("NIGHT", zone_for_level(4))

    def test_trotro_and_free_lane_avoid_occupied(self):
        occupied = [0, 1, 4, 5, 8]
        pair = pick_trotro_pair(occupied)
        self.assertIsNotNone(pair)
        assert pair is not None
        self.assertEqual(pair[1], pair[0] + 1)
        self.assertNotIn(pair[0], occupied)
        self.assertNotIn(pair[1], occupied)

        free = pick_free_lane(occupied)
        self.assertIsNotNone(free)
        self.assertNotIn(free, occupied)

    def test_leaderboard_top5_sorting_and_high_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            lb_path = Path(tmp) / "lb.json"
            hs_path = Path(tmp) / "hs.txt"
            self.assertEqual(load_high_score(hs_path), 0)
            save_high_score(12, hs_path)
            self.assertEqual(load_high_score(hs_path), 12)

            for i, sc in enumerate([10, 45, 25, 80, 15, 60]):
                record_score(f"Rider{i}", sc, 1 + sc // 10, "normal", lb_path, hs_path)

            board = load_leaderboard(lb_path)
            self.assertEqual(len(board), 5)
            self.assertEqual([e["score"] for e in board], [80, 60, 45, 25, 15])
            self.assertEqual(load_high_score(hs_path), 80)
            self.assertTrue(qualifies_for_leaderboard(20, lb_path))
            self.assertFalse(qualifies_for_leaderboard(10, lb_path))


if __name__ == "__main__":
    unittest.main()
