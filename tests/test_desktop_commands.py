"""Unit tests for the safe desktop command dispatcher."""
import unittest

from engine.desktop import execute_desktop_command, get_system_summary


class DesktopCommandTests(unittest.TestCase):
    def test_empty_command_is_not_executed(self):
        handled, response = execute_desktop_command("   ")
        self.assertFalse(handled)
        self.assertIn("didn't receive", response)

    def test_unknown_command_is_not_executed(self):
        handled, response = execute_desktop_command("do something unexpected")
        self.assertFalse(handled)
        self.assertIn("couldn't match", response)

    def test_assistant_prefix_is_accepted(self):
        handled, response = execute_desktop_command("Jarvis system info")
        self.assertTrue(handled)
        self.assertIn("using", response.lower())

    def test_system_summary_is_available(self):
        summary = get_system_summary()
        self.assertIn("You are using", summary)


if __name__ == "__main__":
    unittest.main()
