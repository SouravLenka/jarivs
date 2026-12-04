"""Tests for the local Ollama agent and allow-listed desktop tools."""
import unittest
from unittest.mock import patch

from engine.ai.agent import _execute_tool, run_local_agent
from engine.tools.desktop_tools import search_files


class FakeOllama:
    def __init__(self, responses):
        self.responses = list(responses)
        self.messages = []

    def chat(self, messages, tools):
        self.messages.append((messages, tools))
        return self.responses.pop(0)


class LocalAgentTests(unittest.TestCase):
    def test_agent_executes_only_registered_tool_then_returns_final_answer(self):
        fake = FakeOllama([
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [{
                    "function": {
                        "name": "open_application",
                        "arguments": {"name": "notepad"},
                    }
                }],
            },
            {"role": "assistant", "content": "Notepad is open."},
        ])
        with patch.dict("engine.ai.agent.TOOL_HANDLERS", {
            "open_application": lambda args: f"Opened {args['name']}"
        }):
            result = run_local_agent("Open Notepad", client=fake)

        self.assertEqual(result, "Notepad is open.")
        self.assertEqual(len(fake.messages), 2)
        tool_results = [item["content"] for item in fake.messages[1][0] if item.get("role") == "tool"]
        self.assertIn("Opened notepad", tool_results)

    def test_unknown_tool_is_blocked(self):
        self.assertIn("Blocked unknown tool", _execute_tool("run_shell", {}))

    def test_empty_agent_request_is_rejected(self):
        self.assertIn("tell me", run_local_agent(" ", client=FakeOllama([])))


class FileSearchTests(unittest.TestCase):
    def test_search_files_finds_matching_file_in_allowed_folder(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "project-photo.png").write_bytes(b"image")
            with patch("engine.tools.desktop_tools._user_folder", return_value=root):
                result = search_files("photo", "pictures", "png")
        self.assertIn("project-photo.png", result)

    def test_search_files_requires_a_meaningful_query(self):
        with self.assertRaises(ValueError):
            search_files("x")


if __name__ == "__main__":
    unittest.main()
