"""Checks for maintainers. Run from the project folder: python3 -m unittest discover -s tests"""
import contextlib
import csv
import datetime as dt
import importlib.util
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
LANGS = ["en", "ar", "zh"]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "en" / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stats, post, run_job = load("stats"), load("post"), load("run_job")


def quiet(call, *args, **kw):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = call(*args, **kw)
    return code, out.getvalue() + err.getvalue()


class Temp(unittest.TestCase):
    def setUp(self):
        self.box = tempfile.TemporaryDirectory()
        self.addCleanup(self.box.cleanup)
        self.root = Path(self.box.name) / "en"
        shutil.copytree(ROOT / "en", self.root)


class Stats(unittest.TestCase):
    def test_practice_numbers(self):
        rows = stats.load(ROOT / "en/example/data/deliveries.csv", "date", ["orders", "on_time", "delivered", "cod_collected_sar"])
        text = stats.report(rows, dt.date(2026, 11, 28), 7, ["orders", "cod_collected_sar"], [("on_time", "delivered")], ["hub", "shift"])
        self.assertIn("| orders | 1,792 | 2,044 | +14.1% |", text)
        self.assertIn("| on_time / delivered | 93.3% | 89.5% | -3.8 points |", text)
        self.assertIn("Olaya / evening: on_time / delivered | 93.1% | 81.3%", text)
        self.assertIn("Missing: cod_collected_sar on 2026-11-26", text)

    def test_no_earlier_data_and_zero(self):
        rows = [{"_date": dt.date(2026, 1, 8), "_line": 2, "a": "0", "b": "0"}]
        text = stats.report(rows, dt.date(2026, 1, 8), 1, ["a"], [("a", "b")], [])
        self.assertIn("| a | - | 0 | - |", text)
        self.assertIn("has data for 0 of 1 days", text)

    def test_bad_column_and_date(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.csv"
            f.write_text("date,a\n12/01/2026,1\n")
            with self.assertRaisesRegex(ValueError, "column not found: z"):
                stats.load(f, "date", ["z"])
            with self.assertRaisesRegex(ValueError, "line 2"):
                stats.load(f, "date", ["a"])


class Post(Temp):
    limits = {"x": 280, "community": 10000}

    def write(self, status="approved", text="A useful tip: https://example.com/a"):
        f = self.root / "posts" / "p.md"
        f.write_text(f"---\nnetwork: x\nlanguages: en\nstatus: {status}\n---\n\n## en\n\n{text}\n", encoding="utf-8")
        return f, *post.read_post(f)

    def send(self, data, real=True, typed="send", url="https://example.com/hook", opener=None):
        opener = opener or mock.MagicMock()
        with mock.patch.dict("os.environ", {"POST_WEBHOOK_URL": url}):
            code, text = quiet(post.send, self.root, *data, real, ask=lambda _: typed, opener=opener)
        return code, text, opener

    def test_length(self):
        self.assertEqual(post.length("ab https://example.com/very/long", "x"), 26)
        self.assertEqual(post.length("中文", "x"), 4)
        self.assertEqual(post.length("مرحبا", "x"), 5)

    def test_check_finds_problems(self):
        _, settings, versions = self.write(text="[Write here] http://a.b " + "x" * 300)
        self.assertEqual(len(post.check(settings, versions, self.limits)), 3)
        _, settings, versions = self.write()
        self.assertEqual(post.check(settings, versions, self.limits), [])

    def test_template_is_not_ready_to_send(self):
        for lang in LANGS:
            settings, versions = post.read_post(ROOT / lang / "posts/TEMPLATE.md")
            self.assertTrue(post.check(settings, versions, self.limits), lang)

    def test_nothing_is_sent_without_every_step(self):
        for kw, status in [({"real": False}, "approved"), ({}, "draft"), ({"typed": "yes"}, "approved"), ({"url": "http://example.com"}, "approved")]:
            _, _, opener = self.send(self.write(status), **kw)
            opener.assert_not_called()

    def test_sends_once(self):
        data = self.write()
        code, _, opener = self.send(data)
        self.assertEqual((code, opener.call_count), (0, 1))
        self.assertEqual(json.loads(opener.call_args[0][0].data)["posts"][0]["language"], "en")
        code, _, opener = self.send(data)
        self.assertEqual((code, opener.call_count), (1, 0))

    def test_unclear_result_blocks_a_repeat_and_hides_the_address(self):
        data = self.write()
        bad = mock.Mock(side_effect=OSError("https://example.com/secret"))
        code, text, _ = self.send(data, opener=bad)
        self.assertEqual(code, 1)
        self.assertNotIn("secret", text)
        self.assertEqual(self.send(data)[2].call_count, 0)


class Jobs(Temp):
    def agent(self, code, with_file=False):
        command = [sys.executable, "-c", code] + (["{prompt_file}"] if with_file else [])
        (self.root / "tools/config.json").write_text(json.dumps({"agent": "t", "time_limit_minutes": 1, "agents": {"t": {"files": command, "web": command}}}))

    def run_it(self, job="daily-review", **kw):
        return quiet(run_job.run, self.root, job, today="2026-12-13", **kw)

    def result(self):
        return self.root / "notes/jobs/daily-review/2026-12-13.md"

    def test_saves_once_a_day(self):
        self.agent("import sys; print('Got:', sys.stdin.read()[:40])")
        self.assertEqual(self.run_it()[0], 0)
        self.assertIn("2026-12-13", self.result().read_text())
        self.assertIn("Already done", self.run_it()[1])

    def test_prompt_can_be_a_file(self):
        self.agent("import sys; print(open(sys.argv[1], encoding='utf-8').read()[:40])", True)
        self.assertEqual(self.run_it()[0], 0)
        self.assertIn("2026-12-13", self.result().read_text())

    def test_failures_are_recorded_and_not_saved(self):
        for code in ["raise SystemExit('broken')", "pass", "open('USER.md','a').write('x'); print('ok')"]:
            self.agent(code)
            self.assertEqual(self.run_it()[0], 1, code)
            self.assertFalse(self.result().exists())
        with (self.root / "notes/jobs/log.csv").open() as f:
            self.assertEqual([r["result"] for r in csv.DictReader(f)], ["failed"] * 3)
        code, text = quiet(run_job.status, self.root)
        self.assertEqual(code, 1)
        self.assertIn("daily-review: FAILED", text)

    def test_missing_setup_brackets_and_bad_names(self):
        self.assertIn("No AI tool is set", self.run_it()[1])
        self.assertIn("[brackets]", self.run_it("news-brief")[1])
        self.assertEqual(self.run_it("../AGENTS")[0], 2)
        self.assertEqual(self.run_it("nothing")[0], 2)

    def test_jobs_run_in_every_language(self):
        for lang in LANGS:
            for f in (ROOT / lang / "jobs").glob("*.md"):
                if f.name == "README.md":
                    continue
                settings, text = run_job.read_job(f)
                self.assertGreaterEqual(int(settings["every_days"]), 1)
                self.assertIn("{date}", text)
                shutil.copy(f, self.root / "jobs" / f.name)
                self.agent("print('ok')")
                waits = f.stem in ("news-brief", "newsletter-draft")
                self.assertEqual(self.run_it(f.stem, again=True)[0], 2 if waits else 0, f)


class Content(unittest.TestCase):
    def test_same_files_in_every_language(self):
        lists = [sorted(str(p.relative_to(ROOT / l)) for p in (ROOT / l).rglob("*") if p.is_file() and "__pycache__" not in p.parts) for l in LANGS]
        self.assertEqual(lists[0], lists[1])
        self.assertEqual(lists[0], lists[2])

    def test_tools_and_data_are_identical(self):
        for f in ["tools/stats.py", "tools/post.py", "tools/run_job.py", "tools/config.json", ".env.example", "example/data/deliveries.csv"]:
            self.assertEqual(len({(ROOT / l / f).read_bytes() for l in LANGS}), 1, f)

    def test_every_skill_is_listed(self):
        for lang in LANGS:
            folder = ROOT / lang / "skills"
            listed = re.findall(r"^\| `([\w-]+\.md)`", (folder / "INDEX.md").read_text(encoding="utf-8"), re.M)
            self.assertEqual(sorted(listed), sorted(p.name for p in folder.glob("*.md") if p.name != "INDEX.md"))

    def test_mentioned_files_exist(self):
        for f in list(ROOT.rglob("*.md")):
            for link in re.findall(r"\]\((?!https?:|#|mailto:)([^)]+)\)", f.read_text(encoding="utf-8")):
                self.assertTrue((f.parent / link).exists(), (f, link))
        for lang in LANGS:
            for name in re.findall(r"`([\w/.-]+\.(?:md|py|json))`", (ROOT / lang / "AGENTS.md").read_text(encoding="utf-8")):
                self.assertTrue((ROOT / lang / name).exists() or (ROOT / lang / "tools" / name).exists(), (lang, name))


if __name__ == "__main__":
    unittest.main()
