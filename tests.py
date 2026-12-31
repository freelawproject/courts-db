import ast
import re
import unittest
from collections import Counter
from datetime import datetime
from importlib import import_module
from inspect import getsource
from unittest import TestCase

from typing_extensions import override

from courts_db import find_court, find_court_by_id
from courts_db.text_utils import Regex, strip_punc


class CourtsDBTestCase(TestCase):
    @override
    def setUp(self):
        from courts_db.courts import courts

        self.courts = courts.values()


class DataTest(CourtsDBTestCase):
    """Data tests are used to confirm our data set is functional."""

    def test_courts_keyed_by_id(self):
        """Is every court stored under its own ID?"""
        from courts_db.courts import courts

        for key, court in courts.items():
            with self.subTest(key=key):
                self.assertEqual(key, court["id"])

    def test_unicode_handling(self):
        """Do we handle regex matching with accents or other non-ascii?"""
        sample_text = "Tribunal Dé Apelaciones De Puerto Rico"
        matches = find_court(court_str=sample_text)
        expected_matches = ["prapp"]
        self.assertEqual(matches, expected_matches)

    def test_parent_courts(self):
        """Can we find the parent court"""

        court_str_example = (
            "California Court of Appeal, First Appellate District"
        )
        matches = find_court(court_str=court_str_example)
        court = find_court_by_id(matches[0])
        self.assertIsNotNone(court)
        self.assertEqual(court.parent, "calctapp")

        court_str_example = "Supreme Court of the United States"
        matches = find_court(court_str=court_str_example)
        court = find_court_by_id(matches[0])
        self.assertIsNotNone(court)
        self.assertIsNone(court.parent)

        for court in self.courts:
            reference = court.get("parent")
            if reference is not None:
                with self.subTest(court_id=court["id"]):
                    matches = find_court_by_id(reference)
                    self.assertIsNotNone(matches, "No court found")

    def test_appeal_to_courts(self):
        """Can we find the appeal_to court"""

        for court in self.courts:
            reference = court.get("appeal_to")
            if reference is not None:
                with self.subTest(court_id=court["id"]):
                    matches = find_court_by_id(reference)
                    self.assertIsNotNone(matches, "No court found")

    def test_all_example(self):
        """Can we extract the correct court id from string and date?"""

        for court in self.courts:
            with self.subTest(court_id=court["id"]):
                for court_str_example in court["examples"]:
                    print(f"Testing {court_str_example}", end=" ... ")
                    matches = find_court(court_str=court_str_example)
                    self.assertIn(
                        court["id"],
                        matches,
                        f"Failure to find {court['id']} in {court_str_example}",
                    )
                    print("√")

    def test_reporter_style_district_courts(self):
        """Is a federal district court found as reporters print it?

        e.g. "United States District Court, N.D. California". With partial
        matches and without bankruptcy courts, which is how importers call
        it, the district court must be the only match: not the generic
        `usdistct`, alone or with it.
        """
        prefix = "United States District Court, "
        examples = [
            (court["id"], example)
            for court in self.courts
            for example in court["examples"]
            if example.startswith(prefix)
            and court["type"] != "bankruptcy"
            and court["id"] != "usdistct"
        ]
        # Every current district court has one
        self.assertGreater(len(examples), 90)
        for court_id, example in examples:
            with self.subTest(court_id=court_id, example=example):
                matches = find_court(
                    court_str=example,
                    bankruptcy=False,
                    allow_partial_matches=True,
                )
                self.assertEqual(matches, [court_id])

    def test_lower_district_court_in_caption(self):
        """Is a caption that names a lower district court left to its court?

        Reporters print the court appealed from after the court's name. The
        words "District Court" in it must not add the generic `usdistct`.
        """
        examples = [
            (
                "texapp",
                "Court of Appeals of Texas, San Antonio. District Court, Bexar",
            ),
            (
                "lactapp",
                "Court of Appeal of Louisiana, First Circuit. "
                "16th Judicial District Court",
            ),
            (
                "ohctapp10frankl",
                "Court of Appeals of Ohio, Tenth District, Franklin County. "
                "IN THE COURT OF APPEALS OF OHIO APPELLATE DISTRICT "
                "Court of Appeals of Ohio, Tenth District, Franklin County",
            ),
        ]
        for court_id, example in examples:
            with self.subTest(court_id=court_id, example=example):
                matches = find_court(
                    court_str=example,
                    bankruptcy=False,
                    allow_partial_matches=True,
                )
                self.assertEqual(matches, [court_id])

    def test_location_filter(self):
        """Can we use location to filter properly"""

        court_ids = find_court("Calhoun County Circuit Court")
        self.assertEqual(
            sorted(court_ids),
            ["flacirct14cal", "micirct37cal"],
            msg="Court filtering failed",
        )

        florida_court_ids = find_court(
            "Calhoun County Circuit Court", location="Florida"
        )
        self.assertEqual(
            ["flacirct14cal"],
            florida_court_ids,
            msg="Florida county court not found",
        )

        michigan_court_ids = find_court(
            "Calhoun County Circuit Court", location="Michigan"
        )
        self.assertEqual(
            ["micirct37cal"],
            michigan_court_ids,
            msg="Michican county court not found",
        )

        fayette_county = find_court("Fayette County Court of Common Pleas")
        self.assertEqual(
            sorted(["pactcomplfayett", "ohctcomplfayett"]),
            sorted(fayette_county),
            msg="Courts not found",
        )

        fayette_county = find_court(
            "Fayette County Court of Common Pleas", location="jibberish"
        )
        self.assertEqual(
            [],
            fayette_county,
            msg="Courts not found",
        )

        fayette_county = find_court(
            "Fayette County Court of Common Pleas", location="Ohio"
        )
        self.assertEqual(
            ["ohctcomplfayett"],
            fayette_county,
            msg="Courts not found",
        )

        fayette_county = find_court(
            "Fayette County Court of Common Pleas", location="Pennsylvania"
        )
        self.assertEqual(
            ["pactcomplfayett"],
            fayette_county,
            msg="Courts not found",
        )


class ExamplesTest(CourtsDBTestCase):
    def test_all_non_bankruptcy_examples(self):
        for court in self.courts:
            if court["type"] == "bankruptcy":
                continue
            for example in court["examples"]:
                example = strip_punc(example)
                matches = find_court(court_str=example, bankruptcy=False)
                results = list(set(matches))
                self.assertIn(court["id"], results, msg=f"Failed {example}")

    def test_bankruptcy_examples(self):
        for court in self.courts:
            if court["type"] != "bankruptcy":
                continue
            for example in court["examples"]:
                example = strip_punc(example)
                matches = find_court(court_str=example, bankruptcy=True)
                results = list(set(matches))
                self.assertIn(court["id"], results, msg=f"Failed {example}")


class CourtsStructureTest(CourtsDBTestCase):
    """Is every court in the shape that the read path expects?"""

    def test_citation_strings(self):
        """Does every court have a citation string?"""
        missing = [
            court.id for court in self.courts if court.citation_string is None
        ]
        self.assertEqual(missing, [])

    def test_dates_are_null_or_valid(self):
        """Are all court dates either null or valid YYYY-MM-DD strings?

        filter_courts_by_date only substitutes defaults for None, so any
        other non-parseable value (e.g. an empty string) makes find_court
        raise ValueError when called with date_found.
        """
        bad = []
        for court in self.courts:
            for date_range in court.dates:
                for key in ("start", "end"):
                    value = getattr(date_range, key)
                    if value is None:
                        continue
                    try:
                        datetime.strptime(value, "%Y-%m-%d")
                    except (TypeError, ValueError):
                        bad.append((court.id, key, value))
        self.assertEqual(bad, [])

    def test_regexes_render_and_compile(self):
        """Is every variable in a pattern interpolated, and does it compile?

        A `{var}` is left as is when the string is missing its `f` prefix or
        the braces are doubled, and `${var}` in an f-string leaves a stray `$`
        in front of the value. All of these still compile but can never match
        their intended text (#132), so a plain compile check misses them.
        """
        # Any {...} other than a {n} / {n,m} quantifier
        placeholder = re.compile(r"\{(?![0-9]+(,[0-9]*)?\})[^{}]*\}")
        # Any unescaped $ that isn't at the end of the pattern or of a group
        stray_dollar = re.compile(r"(?<!\\)\$(?![|)]|$)")

        bad = []
        for court in self.courts:
            for pattern in court.regex:
                for check in (placeholder, stray_dollar):
                    if check.search(str(pattern)):
                        bad.append((court.id, pattern, check.pattern))
                if isinstance(pattern, Regex):
                    try:
                        re.compile(pattern)
                    except re.error as e:
                        bad.append((court.id, pattern, str(e)))
        self.assertEqual(bad, [])

    def test_id_length(self):
        """Make sure Id length does not exceed 15 characters"""
        too_long = [court.id for court in self.courts if len(court.id) > 15]
        self.assertEqual(too_long, [])


class CourtsSourceTest(TestCase):
    """Check properties of courts.py that are lost once it is imported."""

    @classmethod
    @override
    def setUpClass(cls) -> None:
        cls.tree = ast.parse(getsource(import_module("courts_db.courts")))

    def test_unique_ids(self):
        """Are all court ids unique?

        A repeated key in a dict literal silently replaces the earlier court.
        """
        [courts] = (
            node.value
            for node in self.tree.body
            if isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "courts"
            and isinstance(node.value, ast.Dict)
        )
        counts = Counter(
            ast.literal_eval(key) for key in courts.keys if key is not None
        )
        duplicates = [key for key, count in counts.items() if count > 1]
        self.assertEqual(duplicates, [])


if __name__ == "__main__":
    unittest.main()
