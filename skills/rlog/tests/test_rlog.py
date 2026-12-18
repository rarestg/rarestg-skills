import hashlib
import io
import os
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import rlog  # noqa: E402

TEAM = "00000000-0000-4000-8000-000000000001"
BODY = "+++ Evidence\n\n```diff\n- old\n+ café\n```\n\n+++\n"


def label(group, name):
    return {
        "id": name,
        "name": name,
        "isGroup": False,
        "parent": {"name": group, "groupType": "multiSelect"},
    }


class RlogTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.addCleanup(os.umask, os.umask(0o077))
        self.config = root / "config.json"
        self.active = root / TEAM / "active"
        stack.enter_context(redirect_stdout(io.StringIO()))
        stack.enter_context(redirect_stderr(io.StringIO()))
        stack.enter_context(patch.object(rlog, "CONFIG", self.config))
        stack.enter_context(patch.object(rlog.timer, "ROOT", root))
        stack.enter_context(
            patch.object(rlog, "linear", side_effect=AssertionError("unexpected Linear call"))
        )
        self.team = dict(
            id=TEAM,
            key="LOG",
            visibility="private",
            viewerMembership={"id": "m"},
            members={"nodes": [{"id": "me"}]},
            states={
                "nodes": [
                    dict(name="In progress", id="start", type="started", position=1),
                    dict(name="Delivered", id="end", type="completed", position=2),
                ]
            },
        )
        self.issue = dict(
            id="issue",
            identifier="LOG-1",
            team={"id": TEAM},
            description=BODY,
            state={"type": "started"},
            url="https://example.org/1",
        )
        self.labels = [
            label("Area", "Product"),
            label("Work", "Fix"),
            label("Result", "Shipped"),
            label("Site", "Place 142"),
            label("Site 2", "Office 42"),
        ]
        self.api = stack.enter_context(patch.object(rlog, "api", side_effect=self.read))
        rlog.main(["init", "--workspace", "example", "--team", "LOG"])
        self.active.parent.mkdir()
        self.active.write_text("LOG-1")
        self.api.reset_mock()

    def read(self, query, **variables):
        if query == rlog.LOOKUP:
            return {
                "viewer": {"id": "me"},
                "organization": {"urlKey": "example"},
                "teams": {"nodes": [self.team]},
            }
        if "issueLabels(" in query:
            self.assertEqual(variables["filter"]["team"]["id"]["eq"], self.team["id"])
            return {"issueLabels": {"nodes": self.labels, "pageInfo": {"hasNextPage": False}}}
        if "issue(id:" in query:
            return {"issue": self.issue}
        self.fail(f"Unexpected call: {query}")

    def test_help_and_bad_options_never_modify_current_issue(self):
        for cmd in ("note", "done", "park"):
            rlog.main([cmd, "--help"])
        self.api.assert_not_called()
        for args in (["done", "--typo"], ["park", "LOG-bad"], ["note", "--dry-ru"]):
            with self.assertRaises(SystemExit):
                rlog.main(args)

    def test_missing_config_refuses_before_lookup(self):
        self.config.unlink()
        with self.assertRaisesRegex(SystemExit, "rlog init"):
            rlog.main(["labels"])
        self.api.assert_not_called()

    def test_failed_seed_preserves_previous_team(self):
        before = self.config.read_bytes()
        self.team.update(key="SECOND", id="00000000-0000-4000-8000-000000000002")
        with self.assertRaisesRegex(SystemExit, "fresh team"):
            rlog.main(["init", "--workspace", "example", "--team", "SECOND", "--seed"])
        self.assertEqual(self.config.read_bytes(), before)

    def test_changed_visibility_and_team_id_are_refused(self):
        for change in ({"visibility": "public"}, {"id": "replacement"}):
            with patch.dict(self.team, change), self.assertRaisesRegex(SystemExit, "changed"):
                rlog.main(["done", "LOG-1", "Finished"])

    def test_issue_moved_to_different_team(self):
        self.issue["team"]["id"] = "different"
        with self.assertRaisesRegex(SystemExit, "outside"):
            rlog.main(["body", "LOG-1", "edit"])

    def test_create_with_numbered_group_and_custom_workflow(self):
        def create(query, **variables):
            if "issueCreate(" not in query:
                return self.read(query, **variables)
            item = variables["i"]
            self.assertEqual(item["stateId"], "end")
            self.assertEqual(item["teamId"], TEAM)
            self.assertEqual(item["labelIds"], ["Product", "Fix", "Shipped", "Office 42"])
            self.assertEqual(item["description"], BODY)
            return {
                "issueCreate": {
                    "success": True,
                    "issue": dict(self.issue, identifier="LOG-2", state={"id": "end"}),
                }
            }

        self.api.side_effect = create
        rlog.main(["Product", "Fix", "Correct routing", BODY, "site:42", "--done", "Shipped"])
        self.assertEqual(self.active.read_text(), "LOG-1")

    def test_ambiguous_and_unknown_suffixes_fail(self):
        self.labels.append(label("Site 3", "Annex 42"))
        for name in ["site:42", "site:999"]:
            with self.assertRaisesRegex(SystemExit, "Unknown or ambiguous"):
                rlog.main(["Product", "Fix", "Title", BODY, name, "--dry-run"])

    def test_markdown_stdin_dry_runs_preserve_bytes(self):
        digest = hashlib.sha256(BODY.encode()).hexdigest()
        for args in (
            ["note", "LOG-1", "-"],
            ["body", "LOG-1", "-", "--if-match", digest],
            ["Product", "Fix", "Title", "-"],
        ):
            stdin = io.TextIOWrapper(io.BytesIO(BODY.encode()))
            stdout = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
            with patch.object(sys, "stdin", stdin), redirect_stdout(stdout):
                rlog.main([*args, "--dry-run"])
                self.assertEqual(stdout.buffer.getvalue(), BODY.encode())

    def test_replacement_refuses_stale_hash(self):
        with self.assertRaisesRegex(SystemExit, "Description changed"):
            rlog.main(["body", "LOG-1", "edit", "--if-match", "old"])

    def test_mentions_and_embeds_fail(self):
        for body in ("@user", '<user id="abc">', "![file](https://example.org)"):
            with self.assertRaisesRegex(SystemExit, "mentions"):
                rlog.main(["note", "LOG-1", body])

    def test_windows_timer_status_does_not_signal_a_process(self):
        with patch.object(rlog.timer.os, "name", "nt"), patch.object(os, "kill") as kill:
            with patch.object(rlog.timer, "FLAG") as flag:
                flag.read_text.return_value = '{"until": 9999999999, "pid": 123}'
                self.assertIsNone(rlog.timer.current())
                kill.assert_not_called()

    def test_missed_reminders_do_not_accumulate(self):
        self.assertEqual(rlog.timer.tick(1100, 900, 2000), (False, 2000))
        self.assertEqual(rlog.timer.tick(2000, 2000, 2000), (False, None))
