import json
import os
import re
import sys
import unittest
from collections import Counter
from json.decoder import JSONDecodeError
from pathlib import Path
from typing import cast
from unittest import TestCase

from pydantic import TypeAdapter, ValidationError

from courts_db import find_court, find_court_by_id
from courts_db.models import CourtDict
from courts_db.text_utils import strip_punc
from courts_db.utils import db_root, load_courts_db


class CourtsDBTestCase(TestCase):
    def setUp(self):
        self.courts = load_courts_db()


class DataTest(CourtsDBTestCase):
    """Data tests are used to confirm our data set is functional."""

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
        self.assertEqual(
            find_court_by_id(matches[0])[0].get("parent", None), "calctapp"
        )

        court_str_example = "Supreme Court of the United States"
        matches = find_court(court_str=court_str_example)
        self.assertEqual(
            find_court_by_id(matches[0])[0].get("parent", None), None
        )

        for court in self.courts:
            reference = court.get("parent")
            if reference is not None:
                with self.subTest(court_id=court["id"]):
                    matches = find_court_by_id(reference)
                    self.assertGreater(len(matches), 0, "No court found")

    def test_appeal_to_courts(self):
        """Can we find the appeal_to court"""

        for court in self.courts:
            reference = court.get("appeal_to")
            if reference is not None:
                with self.subTest(court_id=court["id"]):
                    matches = find_court_by_id(reference)
                    self.assertGreater(len(matches), 0, "No court found")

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

    def test_common_pleas_of_county(self):
        """Is "Court of Common Pleas of X County" found, as opinions print it?

        Some county names are in more than one state. Without a state, each
        court must be returned, and not just one of them.
        """
        name = "Court of Common Pleas of Cumberland County"
        for example in (
            name,
            f"{name}, Pennsylvania",
            f"{name}, Criminal Division",
            f"{name} Civil Division",
        ):
            with self.subTest(example=example):
                self.assertEqual(find_court(example), ["pactcomplcumber"])

        name = "Court of Common Pleas of Fayette County"
        both = ["ohctcomplfayett", "pactcomplfayett"]
        for example, expected in (
            (name, both),
            (f"{name}, Civil Division", both),
            (f"{name}, Ohio", ["ohctcomplfayett"]),
            (f"{name}, Pennsylvania", ["pactcomplfayett"]),
        ):
            with self.subTest(example=example):
                self.assertEqual(sorted(find_court(example)), expected)

        self.assertEqual(
            find_court(name, location="Pennsylvania"), ["pactcomplfayett"]
        )

    def test_common_pleas_word_order(self):
        """Do both word orders give the same courts for each county?"""
        counties = set()
        for court in self.courts:
            if not court["id"].startswith("pactcompl"):
                continue
            for example in court["examples"]:
                if example.startswith("Court of Common Pleas of "):
                    county = example.split(" of ")[-1].split(" County")[0]
                    counties.add(county)
        self.assertEqual(len(counties), 67)
        for county in counties:
            first = f"{county} County Court of Common Pleas"
            last = f"Court of Common Pleas of {county} County"
            with self.subTest(county=county):
                self.assertCountEqual(find_court(last), find_court(first))

    def test_common_pleas_of_another_state(self):
        """Is a county court left out if another state follows the county?"""
        for county, state, location in (
            ("York", ", South Carolina", None),
            ("York", ",South Carolina", None),
            ("Union", ", South Carolina", None),
            ("Cumberland", ", New Jersey", None),
            ("Monroe", ", N.Y.", None),
            ("Erie", ",\nNew York", None),
            ("Union", ", IN", None),
            ("Wayne", ", IN, Civil Division", None),
            ("Fayette", ", Pennsylvania", "Ohio"),
            ("Fayette", ", Penn.", "Ohio"),
            ("Fayette", ", Ohio", "Pennsylvania"),
        ):
            example = f"Court of Common Pleas of {county} County{state}"
            with self.subTest(example=example, location=location):
                matches = find_court(
                    example, location=location, allow_partial_matches=True
                )
                # The general Pennsylvania entry was found before, and still is
                wrong = [
                    match
                    for match in matches
                    if match.startswith(("ohctcompl", "pactcompl"))
                    and match != "pactcompl"
                ]
                self.assertEqual(wrong, [])

        name = "Court of Common Pleas of Union County"
        for state in ("South Carolina", "IN"):
            with self.subTest(state=state):
                self.assertNotIn(
                    "njctcompl",
                    find_court(f"{name}, {state}", allow_partial_matches=True),
                )
        for state in ("New Jersey", "N.J.", "N. J."):
            with self.subTest(state=state):
                self.assertEqual(find_court(f"{name}, {state}"), ["njctcompl"])

        # The word "in" is not Indiana
        name = "COURT OF COMMON PLEAS OF YORK COUNTY"
        for text in (
            ", IN RE: ESTATE OF DOE",
            " IN 1923",
            ", in",
            "\nIN-CHAMBERS CONFERENCE",
            ", PENNSYLVANIA\nIN-PERSON HEARING",
        ):
            with self.subTest(text=text):
                self.assertEqual(
                    find_court(f"{name}{text}", allow_partial_matches=True),
                    ["pactcomplyork"],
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


class JsonTest(CourtsDBTestCase):
    def setUp(self) -> None:
        self.name_regex = r'"name": "(?P<name>.*)",'
        self.court_regex = r"(^\s{4}?{)((.*\n){1,100}?)(\s{4}?},)"
        self.id_regex = r'"id": ("(?P<id>.*)"|null)'

    def test_json(self):
        """Does our json load properly, and if not where are the issues"""
        try:
            # Load entire json to shortcircuit testing
            with open(
                os.path.join(db_root, "data", "courts.json"),
                encoding="utf-8",
            ) as f:
                data = f.read()
                json.loads(data)
                return
        except JSONDecodeError:
            print("Errors exist in the data structure")
            pass

        matches = re.finditer(self.court_regex, data, re.MULTILINE)
        for match in enumerate(matches, start=1):
            court = match[1].group().strip(",")
            try:
                # Load individual courts
                json.loads(court)
                continue
            except JSONDecodeError:
                pass
            id = re.search(self.id_regex, court).group("id")
            name = re.search(self.name_regex, court).group("name")
            print(f"Issues with ({id}) -- {name}")

    def test_courts_structure(self):
        """
        There’s no validation in the read path; Make sure that the JSON data
        is in the shape that we expect.
        """
        type_adapter = TypeAdapter(list[CourtDict])

        with open(
            os.path.join(db_root, "data", "courts.json"),
            encoding="utf-8",
        ) as f:
            data = f.read()

        # We directly validate json data so that useful line numbers are given.
        _ = type_adapter.validate_json(data, extra="forbid")

        courts = cast(list[dict[str, object]], load_courts_db())
        # Make test would fail when required key is missing
        modified_court = courts[0].copy()
        del modified_court["id"]
        with self.assertRaises(ValidationError):
            type_adapter.validate_python(modified_court, extra="forbid")

        # Make test would fail when value is the wrong type
        modified_court = courts[0].copy()
        modified_court["id"] = 123
        with self.assertRaises(ValidationError):
            type_adapter.validate_python(modified_court, extra="forbid")

        # Make test would fail if extra key was present
        modified_court = courts[0].copy()
        modified_court["NotAKeyThatWouldEverBePresent"] = True
        with self.assertRaises(ValidationError):
            type_adapter.validate_python([modified_court], extra="forbid")

    def test_unique_ids(self):
        """Are all court ids unique?"""
        court_ids = [row["id"] for row in load_courts_db()]
        c = Counter(court_ids)
        self.assertEqual(
            len(court_ids), len(list(set(court_ids))), msg=c.most_common(10)
        )

    def test_json_keys(self):
        """Are courts have a citation string unique?"""
        cites = [
            row["id"]
            for row in load_courts_db()
            if row.get("citation_string", None) is None
        ]
        self.assertEqual(len(cites), 0, msg=cites)

    def test_dates_are_null_or_valid(self):
        """Are all court dates either null or valid YYYY-MM-DD strings?

        filter_courts_by_date only substitutes defaults for None, so any
        other non-parseable value (e.g. an empty string) makes find_court
        raise ValueError when called with date_found.
        """
        from datetime import datetime

        bad = []
        for row in load_courts_db():
            for date_object in row.get("dates", []):
                for key in ("start", "end"):
                    value = date_object.get(key)
                    if value is None:
                        continue
                    try:
                        datetime.strptime(value, "%Y-%m-%d")
                    except (TypeError, ValueError):
                        bad.append((row["id"], key, value))
        self.assertEqual(len(bad), 0, msg=bad)

    def test_regexes_render_and_compile(self):
        """Every regex template must be written as ${var}.

        A placeholder written as {var} is left untouched by
        Template.substitute; a transposed {$var} has its inner $var expanded
        but keeps the stray braces (e.g. txsd's `{$usa}}`). Either way the
        result is a regex that still compiles but can never match its
        intended text (#132) -- so a plain compile check misses both. We scan
        the raw (pre-substitution) regexes for any {...} that is not a ${...}
        reference or a {n,m} quantifier, and also confirm every regex compiles
        after substitution.
        """
        brace = re.compile(r"(?<!\$)\{([^{}]*)\}")
        bad = []
        with open(
            os.path.join(db_root, "data", "courts.json"), encoding="utf-8"
        ) as f:
            for row in json.load(f):
                for regex in row.get("regex", []):
                    for match in brace.finditer(regex):
                        content = match.group(1)
                        if re.fullmatch(r"[0-9]+(,[0-9]*)?", content):
                            continue  # legitimate {n} / {n,m} quantifier
                        bad.append((row["id"], regex, content))
        for row in load_courts_db():
            for regex in row.get("regex", []):
                try:
                    re.compile(regex)
                except re.error as e:
                    bad.append((row["id"], regex, str(e)))
        self.assertEqual(len(bad), 0, msg=bad)

    def test_id_length(self):
        """Make sure Id length does not exceed 15 characters"""
        max_id_length = max([len(row["id"]) for row in load_courts_db()])
        ids = []
        if max_id_length > 15:
            print(
                "Ids are longer than 15 characters. This is not allowed. "
                "Please update the id to be 15 characters or less."
            )
            ids = [
                row["id"] for row in load_courts_db() if len(row["id"]) > 15
            ]
        self.assertLessEqual(
            max_id_length, 15, msg=f"#{len(ids)}: Ids longer than 15: {ids}"
        )


class LazyLoadTest(TestCase):
    def test_lazy_load(self):
        """Each lazy attribute should only exist after it is first used."""
        # reset courts_db module in case it was already loaded by another test
        sys.modules.pop("courts_db")
        import courts_db

        for attr in ("courts", "court_dict", "regexes"):
            self.assertNotIn(attr, dir(courts_db))
            self.assertIsNotNone(getattr(courts_db, attr, None))
            self.assertIn(attr, dir(courts_db))


class JSONBuildTest(TestCase):
    json_name = "courts.json"

    def setUp(self):
        self.courts = load_courts_db()

    @classmethod
    def setUpClass(cls) -> None:
        """Preload json file and schema for validation."""
        cls.json_path = (
            Path(__file__).parent / "courts_db" / "data" / cls.json_name
        )
        cls.json_str = cls.json_path.read_text()
        cls.json = json.loads(cls.json_str)


class StructureTest(JSONBuildTest):
    def test_json_format(self):
        """Does format of json file match json.dumps(json.loads(), sort_keys=True)?"""
        reformatted = json.dumps(
            self.json,
            indent=4,
            ensure_ascii=False,
            sort_keys=True,
        )
        reformatted += "\n"
        if self.json_str != reformatted:
            self.json_path.write_text(reformatted)
            self.fail("JSON file is not formatted correctly, Fixing...")


if __name__ == "__main__":
    unittest.main()
