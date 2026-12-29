#!/usr/bin/env python3
"""Offline tests with a fake GitHub: pin changes, stats, failures, preserved text."""
import copy
import json
import os
import shutil
import sys
import tempfile
import unittest
import xml.dom.minidom
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch
import generate

ROOT = generate.ROOT


def repo(name, stars=0, desc="A test project that does a thing."):
    return {"name": name, "url": f"https://github.com/x/{name}", "description": desc, "stargazerCount": stars,
            "isPrivate": False, "isFork": False, "isArchived": False, "usesCustomOpenGraphImage": False,
            "openGraphImageUrl": "", "languages": {"nodes": [{"name": "Python"}]},
            "repositoryTopics": {"nodes": [{"topic": {"name": "ai"}}]}, "readme": None}


def user(pinned, followers=3):
    days = [{"contributionCount": n, "contributionLevel": "FIRST_QUARTILE" if n else "NONE",
             "weekday": i, "date": f"2026-12-{20+i}"} for i, n in enumerate([0, 1, 2, 0, 1, 1, 0])]
    repos = [repo("alpha", 2), repo("beta", 1), repo("gamma"), repo("meeting-secret")]
    return {"followers": {"totalCount": followers}, "pullRequests": {"totalCount": 2},
            "pinnedItems": {"nodes": pinned},
            "repositories": {"totalCount": 4, "pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": repos},
            "contributionsCollection": {"totalCommitContributions": 4, "contributionCalendar": {
                "totalContributions": 5, "weeks": [{"contributionDays": days}]}}}


class Sync(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copy(ROOT / "profile-config.json", self.tmp)
        self.saved = (fetch.graphql, fetch.avatar, fetch.leetcode)
        os.environ.setdefault("GH_TOKEN", "test")
        fetch.avatar = lambda cfg, cache: None
        fetch.leetcode = lambda cfg, cache: None
        self.pin("alpha", "beta")

    def tearDown(self):
        fetch.graphql, fetch.avatar, fetch.leetcode = self.saved
        shutil.rmtree(self.tmp)

    def pin(self, *names, **kw):
        fetch.graphql = lambda token, v: copy.deepcopy(user([repo(n) for n in names], **kw))

    def run_sync(self):
        generate.main([], root=self.tmp)
        return (self.tmp / "README.md").read_text()

    def order(self, readme):
        return [readme.index(f"https://github.com/x/{n}") for n in ("alpha", "beta")]

    def test_all_images_are_valid_xml_and_sections_in_order(self):
        md = self.run_sync()
        for f in (self.tmp / "assets/generated").glob("*.svg"):
            xml.dom.minidom.parse(str(f))
        at = [md.index(f"SYNC:{k}:START") for k in generate.SECTIONS]
        self.assertEqual(at, sorted(at))

    def test_pin_reorder_and_unpin(self):
        a, b = self.order(self.run_sync())
        self.assertLess(a, b)
        self.pin("beta", "alpha")
        a, b = self.order(self.run_sync())
        self.assertGreater(a, b)
        self.pin("gamma")
        md = self.run_sync()
        self.assertIn("/x/gamma", md)
        self.assertNotIn("/x/alpha", md)
        self.assertFalse((self.tmp / "assets/generated/project-2.svg").exists())

    def test_no_pins_falls_back_and_hides_configured_repos(self):
        self.pin()
        md = self.run_sync()
        self.assertIn("/x/alpha", md)
        self.assertNotIn("meeting-secret", md)

    def test_unchanged_data_gives_identical_output(self):
        first = self.run_sync()
        self.assertEqual(first, self.run_sync())

    def test_followers_update(self):
        first = self.run_sync()
        self.pin("alpha", "beta", followers=99)
        self.assertNotEqual(first, self.run_sync())

    def test_custom_text_survives(self):
        md = self.run_sync()
        (self.tmp / "README.md").write_text(md + "\nMy own note.\n")
        self.pin("beta")
        self.assertIn("My own note.", self.run_sync())

    def test_api_failure_leaves_files_untouched(self):
        before = self.run_sync()
        def boom(*a):
            raise RuntimeError("rate limited")
        fetch.graphql = boom
        with self.assertRaises(RuntimeError):
            self.run_sync()
        self.assertEqual(before, (self.tmp / "README.md").read_text())

    def test_streaks_and_leetcode_parsing(self):
        self.assertEqual(fetch.streaks([{"count": n} for n in (1, 1, 1, 0, 1, 1, 0)]), (2, 3))
        payload = {"data": {"matchedUser": {
            "profile": {"ranking": 1}, "userCalendar": {"streak": 2, "totalActiveDays": 60},
            "submitStatsGlobal": {"acSubmissionNum": [{"difficulty": "All", "count": 7}]},
            "badges": [{"displayName": "50 Days Badge 2026", "creationDate": "2026-05-01"}]}}}
        lc = fetch.parse_leetcode(payload)
        self.assertEqual((lc["solved"], lc["badge"]["name"]), (7, "50 Days Badge 2026"))


if __name__ == "__main__":
    unittest.main()
