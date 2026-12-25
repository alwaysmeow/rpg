import tempfile
import unittest
from pathlib import Path

from dev import backlog


class TestBacklog(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        docs = self.root / "docs"
        self.tasks = docs / "backlog/tasks"
        for path in (self.tasks, docs / "backlog/iterations", docs / "bugs"):
            path.mkdir(parents=True)
        (docs / "vision.md").write_text("**BR-001**")
        (docs / "bugs/README.md").write_text("[BUG-06](effects.md)")
        self.cli = backlog.parser()

    def call(self, *args):
        return backlog.run(self.cli.parse_args(args), self.root)

    def create(self, *args):
        return self.call("create", "--title", 'Check "effects"', "--type", "bug", "--bugs", "BUG-06",
                         "--description", "Verify expiration.", "--estimate", "S", "--check", "No damage",
                         "--requirements", "BR-001", *args)

    def edit(self, key, old, new):
        path = self.tasks / f"{key}.md"
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))

    def approve(self, *keys):
        plan = self.call("iteration", "create", "--title", "Test", "--goal", "Effects", "--tasks", *keys)
        self.call("iteration", "approve", plan, "--owner", "Confirmed both scope and criteria")
        for key in keys:
            self.call("prepare", key)
        self.assertEqual(self.call("ready"), [])
        self.call("iteration", "start", plan)
        return plan

    def test_lifecycle_and_dependencies(self):
        first = self.create()
        second = self.create("--depends-on", first, "--priority", "1")
        with self.assertRaises(ValueError):
            self.call("prepare", first)
        plan = self.approve(first, second)
        self.assertEqual([x["id"] for x in self.call("ready")], [first])
        with self.assertRaises(ValueError):
            self.call("start", second)
        self.call("start", first)
        with self.assertRaises(ValueError):
            self.call("complete", first)
        self.edit(first, "## Verification", "## Verification\n\nRegression passed.")
        self.call("review", first)
        self.call("request-changes", first)
        with self.assertRaises(ValueError):
            self.call("review", first)
        self.edit(first, "## Verification", "## Verification\n\nRegression passed again.")
        self.call("review", first)
        with self.assertRaises(ValueError):
            self.call("complete", first)
        self.edit(first, "- [ ]", "- [x]")
        self.edit(first, "## Review", "## Review\n\nPassed: reviewed current diff.")
        self.call("complete", first)
        self.assertEqual(self.call("next")[0]["id"], second)
        with self.assertRaises(ValueError):
            self.call("iteration", "complete", plan)

    def test_questions_and_handoff_across_sessions(self):
        key = self.create()
        self.approve(key)
        self.call("start", key)
        self.call("comment", key, "--author", "developer", "--kind", "question", "--text", "Last tick?")
        with self.assertRaises(ValueError):
            self.call("block", key, "--reason", "C-001")
        self.edit(key, "## Handoff", "## Handoff\n\nCheck the last tick.")
        self.call("block", key, "--reason", "C-001")
        self.assertIn(key + "#C-001", self.call("questions"))
        self.call("comment", key, "--author", "developer", "--kind", "proposal",
                  "--reply", "C-001", "--text", "Skip it.")
        with self.assertRaises(ValueError):
            self.call("resolve", key, "C-001", "--decision", "C-002")
        with self.assertRaises(ValueError):
            self.call("resume", key)
        self.edit(key, "Skip it.", "Skip it.\n\n### C-003 | owner | decision | 2026-12-27T09:00:00Z"
                  "\n\nReply-To: C-001\n\nSkip it.")
        self.call("resolve", key, "C-001", "--decision", "C-003")
        self.assertFalse(self.call("questions"))
        self.call("resume", key)
        self.assertEqual(self.call("summary")["running"], [key])
        self.call("comment", key, "--author", "owner", "--kind", "reopen",
                  "--reply", "C-001", "--text", "Reconsider.")
        self.assertTrue(self.call("questions"))
        with self.assertRaisesRegex(ValueError, "new decision"):
            self.call("resolve", key, "C-001", "--decision", "C-003")

    def test_pause_priority_and_cancellation(self):
        first = self.create()
        second = self.create("--priority", "1")
        plan = self.approve(first, second)
        self.assertEqual(self.call("next")[0]["id"], second)
        self.call("iteration", "pause", plan)
        self.assertFalse(self.call("next"))
        self.call("iteration", "start", plan)
        self.call("cancel", second, "--owner", "Defer")
        self.call("start", first)
        self.assertFalse(self.call("next"))
        self.call("reopen", second, "--owner", "Reconsider")
        self.assertEqual(self.call("show", second)["metadata"]["status"], "draft")

    def test_invalid_references_and_cycles(self):
        for flag, ref in [("--requirements", "BR-002"), ("--depends-on", "RPG-009"), ("--bugs", "BUG-07")]:
            with self.assertRaises(ValueError):
                self.create(flag, ref)
        self.assertEqual(self.call("list"), [])
        first = self.create()
        second = self.create("--depends-on", first)
        self.edit(first, "depends_on = []", f'depends_on = ["{second}"]')
        with self.assertRaisesRegex(ValueError, "cycle"):
            self.call("validate")

    def test_review_limit_and_priority(self):
        first, second = self.create(), self.create()
        self.approve(first, second)
        self.call("priority", second, "1")
        self.assertEqual(self.call("next")[0]["id"], second)
        self.call("start", second)
        for attempt in range(3):
            self.edit(second, "## Verification", f"## Verification\n\nChecked {attempt}")
            self.call("review", second)
            if attempt < 2:
                self.call("request-changes", second)
        with self.assertRaisesRegex(ValueError, "limit"):
            self.call("request-changes", second)

    def test_intervening_edit_is_preserved(self):
        key = self.create()
        board = backlog.Board(self.root)
        self.edit(key, "## Technical notes", "## Technical notes\n\nOwner edit.")
        with self.assertRaisesRegex(ValueError, "changed"):
            board.save(key)
        self.assertIn("Owner edit.", self.call("show", key)["body"])
