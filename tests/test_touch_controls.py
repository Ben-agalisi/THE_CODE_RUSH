import unittest
from types import SimpleNamespace
from unittest import mock

from ui.screens import ScreenUI


class TestTouchActionButtons(unittest.TestCase):
    def setUp(self) -> None:
        self.ui = object.__new__(ScreenUI)
        self.ui._action_buttons_shown_for_run = False
        self.ui._action_buttons_hide_at = 0
        self.game = SimpleNamespace(state="playing")

    def test_action_buttons_disappear_after_three_seconds(self) -> None:
        with mock.patch("ui.screens.pygame.time.get_ticks", return_value=1000):
            self.assertTrue(self.ui._touch_action_buttons_visible(self.game))

        with mock.patch("ui.screens.pygame.time.get_ticks", return_value=3999):
            self.assertTrue(self.ui._touch_action_buttons_visible(self.game))

        with mock.patch("ui.screens.pygame.time.get_ticks", return_value=4000):
            self.assertFalse(self.ui._touch_action_buttons_visible(self.game))

    def test_pause_resume_does_not_show_action_buttons_again(self) -> None:
        with mock.patch("ui.screens.pygame.time.get_ticks", return_value=1000):
            self.assertTrue(self.ui._touch_action_buttons_visible(self.game))

        self.game.state = "paused"
        with mock.patch("ui.screens.pygame.time.get_ticks", return_value=4000):
            self.assertFalse(self.ui._touch_action_buttons_visible(self.game))

        self.game.state = "playing"
        with mock.patch("ui.screens.pygame.time.get_ticks", return_value=5000):
            self.assertFalse(self.ui._touch_action_buttons_visible(self.game))


if __name__ == "__main__":
    unittest.main()
