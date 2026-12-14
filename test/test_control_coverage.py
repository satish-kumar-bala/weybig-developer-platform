"""Every control on screen must be reachable by CLI, API and MCP (AGENTS.md rule).

The control API taps widgets by key: choose <id> taps 'pick-<id>', open <lab>
taps 'open-<lab>', set <field> types into the field with that key, and run,
save and back tap those keys. So every tappable or editable widget needs a key
of one of those forms. This test reads lib/*.dart and fails when a new button,
tile or field has no reachable key.
"""
from pathlib import Path
import re
import unittest

LIB = Path(__file__).resolve().parent.parent / "lib"
HANDLER = re.compile(r"\b(onPressed|onTap|onChanged|onDestinationSelected)\s*:")
FIELDS = {"hypothesis", "input", "findings", "evidence", "email", "code", "agent-code",
          "submission", "link", "ai-use", "appeal"}  # `set` choices (and answer-<question id>)
DIRECT = {"run", "save", "back"}
# Display-only keys: read in state, never tapped.
DISPLAY = {"output", "verdict", "lab-howto", "labs-explainer", "account-message", "timer", "stage", "certificate"}
# Tapped by its visible text in tool/control.dart (`retry`).
BY_TEXT = {"Retry opening notebook"}


def reachable(key):
    # answer-<question id>: a timed round's typed answer, typed with `set answer-<question id>`.
    return (key.startswith(("pick-", "open-", "answer-")) or key in FIELDS or key in DIRECT
            or key in DISPLAY or key.startswith("help-"))


class ControlCoverage(unittest.TestCase):
    @staticmethod
    def enclosing_widget(lines, n):
        """The arguments of the widget call that owns the handler on line n:
        the lines at the handler's indentation, back to the call's opening line."""
        line = lines[n]
        indent = len(line) - len(line.lstrip())
        # A one-line widget such as TextButton(onPressed: ..., child: ...).
        start = line.rfind("(", 0, HANDLER.search(line).start())
        if start != -1 and line[:start].strip():
            return line
        before, after = [], []
        opening = ""
        for prev in reversed(lines[:n]):
            if not prev.strip():
                continue
            depth = len(prev) - len(prev.lstrip())
            if depth < indent:
                opening = prev
                break
            if depth == indent:
                before.insert(0, prev)
        # Arguments after the handler, such as NavigationBar destinations.
        for nxt in lines[n + 1:]:
            if not nxt.strip():
                continue
            if len(nxt) - len(nxt.lstrip()) < indent:
                break
            after.append(nxt)
        return "\n".join([opening] + before + after)

    def test_every_key_is_reachable(self):
        for file in LIB.glob("*.dart"):
            for key in re.findall(r"ValueKey\(\s*['\"]([^'\"$]+)", file.read_text(encoding="utf-8")):
                self.assertTrue(reachable(key), f"{file.name}: key {key!r} has no CLI/API/MCP command")

    def test_every_handler_has_a_reachable_control(self):
        for file in LIB.glob("*.dart"):
            lines = file.read_text(encoding="utf-8").splitlines()
            for n, line in enumerate(lines):
                if not HANDLER.search(line):
                    continue
                widget = self.enclosing_widget(lines, n)
                keyed = "key:" in widget or "ValueKey(" in widget
                by_text = any(t in "\n".join(lines[n: n + 4]) for t in BY_TEXT)
                self.assertTrue(keyed or by_text,
                                f"{file.name}:{n + 1}: control without a key, so CLI/API/MCP cannot reach it")

    def test_every_text_field_can_be_typed_into(self):
        """Every TextField key in the app must be a `set` choice in the CLI, MCP and control API."""
        found = set()
        for file in LIB.glob("*.dart"):
            source = file.read_text(encoding="utf-8")
            found |= set(re.findall(r"TextField\(\s*key:\s*const ValueKey\('([^']+)'\)", source))
        self.assertTrue({"input", "email", "agent-code"} <= found, found)
        cli = (LIB.parent / "tool" / "weybig.py").read_text(encoding="utf-8")
        mcp = (LIB.parent / "tool" / "weybig_mcp.py").read_text(encoding="utf-8")
        control = (LIB.parent / "tool" / "control.dart").read_text(encoding="utf-8")
        for field in found:
            self.assertIn(f'"{field}"', cli, f"CLI `set` cannot type into {field}")
            self.assertIn(f'"{field}"', mcp, f"MCP cannot type into {field}")
            self.assertIn(f"'{field}'", control, f"control API cannot type into {field}")


if __name__ == "__main__":
    unittest.main()
