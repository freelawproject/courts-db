import operator
from collections.abc import Iterable
from datetime import datetime

from courts_db.models import CourtDict
from courts_db.text_utils import strip_punc

from .utils import make_court_dictionary

__all__ = [
    # lazy-loaded data structures:
    "court_dict",
    # helper functions:
    "find_court_ids_by_name",
    "filter_courts_by_date",
    "filter_courts_by_bankruptcy",
    "find_court_by_id",
    "find_court",
]


def __getattr__(name):
    """Lazy load data structures from loaders module."""
    if name == "court_dict":
        from .courts import courts

        value = make_court_dictionary(courts)
    else:
        raise AttributeError(f"module {__name__} has no attribute {name}")
    globals()[name] = value
    return value


def _filter_courts_by_location(
    courts: Iterable[CourtDict], location: str | None
) -> Iterable[CourtDict]:
    if location is None:
        return courts
    return (court for court in courts if court.get("location") == location)


def _filter_courts_by_name(
    courts: Iterable[CourtDict],
    court_str: str,
    allow_partial_matches: bool,
) -> Iterable[CourtDict]:
    """Find court IDs with our courts-db regex list

    :param court_str: test string
    :param bankruptcy: Are we searhing for a bankruptcy court
    :return: List of Court IDs matched
    """
    assert isinstance(court_str, str), (
        f"court_str is not a text type, it's of type {type(court_str)}"
    )

    if allow_partial_matches:
        matcher = operator.attrgetter("partialmatch")
    else:
        matcher = operator.attrgetter("fullmatch")

    matches = {
        (match, court["id"]): court
        for court in courts
        for regex in court["regex"]
        if (match := matcher(regex)(court_str))
    }

    return [
        court
        for (text, _), court in matches.items()
        if all(
            text not in other_text or text == other_text
            for other_text, _ in matches
        )
    ]


def find_court_ids_by_name(
    court_str: str,
    bankruptcy: bool | None,
    location: str | None,
    allow_partial_matches: bool,
) -> list[str]:
    """Find court IDs with our courts-db regex list

    :param court_str: test string
    :param bankruptcy: Are we searhing for a bankruptcy court
    :return: List of Court IDs matched
    """
    from .courts import courts

    assert isinstance(court_str, str), (
        f"court_str is not a text type, it's of type {type(court_str)}"
    )

    court_str = strip_punc(court_str)

    return [
        court["id"]
        for court in _filter_out_parents(
            _filter_courts_by_name(
                _filter_courts_by_bankruptcy(
                    _filter_courts_by_location(courts, location), bankruptcy
                ),
                court_str,
                allow_partial_matches,
            )
        )
    ]


_CourtMatch = tuple[str, str, str | None]


def filter_courts_by_date(
    matches: list[str],
    date_found: datetime,
    strict_dates: bool | None = False,
) -> list[str]:
    """Filter IDs by date found.

    Strict dates should be more useful as dates are filled in.
    :param matches:
    :param date_found: datetime object
    :param strict_dates: Boolean that helps tell the sytsem how to handle
    null dates in courts-db
    :return: List of court IDs matched
    """
    from .courts import courts

    assert type(date_found) is datetime, (
        f"date_found is not a date object, it's of type {type(date_found)}"
    )

    return [
        court["id"]
        for court in _filter_courts_by_date(
            (court for court in courts if court["id"] in matches),
            date_found,
            strict_dates,
        )
    ]


def filter_courts_by_bankruptcy(
    matches: list[str], bankruptcy: bool | None
) -> list[str]:
    from .courts import courts

    return [
        court["id"]
        for court in _filter_courts_by_bankruptcy(
            (court for court in courts if court["id"] in matches),
            bankruptcy,
        )
    ]


def find_court_by_id(court_id: str) -> list[dict]:
    """Find court dictionary using court id code.

    :param court_id: Court code used by Courtlistener.com
    :return: Return dictionary court object from db
    """
    from .courts import courts

    return [court for court in courts if court["id"] == court_id]


def _filter_courts_by_bankruptcy(
    courts: Iterable[CourtDict], bankruptcy: bool | None
) -> Iterable[CourtDict]:
    if bankruptcy is None:
        return courts
    return (
        court
        for court in courts
        if (court["type"] == "bankruptcy") == bankruptcy
    )


def _filter_out_parents(
    courts: Iterable[CourtDict],
) -> Iterable[CourtDict]:
    """Remove parents from the list of matches.

    Check if a match has a parent in the list.  If so remove it.

    :param matches: List of court ids
    :return: List of court ids without parents
    """
    parent_ids = {court.get("parent") for court in courts}

    return (court for court in courts if court["id"] not in parent_ids)


def _filter_courts_by_date(
    courts: Iterable[CourtDict],
    date_found: datetime,
    strict_dates: bool | None = False,
) -> Iterable[CourtDict]:
    """Filter IDs by date found.

    Strict dates should be more useful as dates are filled in.
    :param matches:
    :param date_found: datetime object
    :param strict_dates: Boolean that helps tell the sytsem how to handle
    null dates in courts-db
    :return: List of court IDs matched
    """
    assert type(date_found) is datetime, (
        f"date_found is not a date object, it's of type {type(date_found)}"
    )

    for result in courts:
        for date_object in result["dates"]:
            date_start = date_object["start"]
            date_end = date_object["end"]
            if not strict_dates:
                if date_start is None:
                    date_start = "1600-01-01"
                if date_end is None:
                    date_end = "2100-01-01"
            if strict_dates:
                if date_start is None:
                    continue
                if date_end is None:
                    date_end = "2100-01-01"

            date_start = datetime.strptime(date_start, "%Y-%m-%d")
            date_end = datetime.strptime(date_end, "%Y-%m-%d")

            if date_start <= date_found <= date_end:
                yield result


def find_court(
    court_str: str,
    bankruptcy: bool | None = None,
    date_found: datetime | None = None,
    strict_dates: bool | None = False,
    location: str | None = None,
    allow_partial_matches: bool | None = False,
) -> list[str]:
    """Finds a list of court ID for a given string and parameters

    :param court_str: The unicode string we are testing
    :param bankruptcy: Tells function to exclude or include bankruptcy cases
    :param date_found: Date object
    :param strict_dates: Boolean that helps tell the system how to handle
    :param location: Where the court is located.
    :allow_partial_matches: Allow partial string matches useful if given a sent.
    :return: List of court IDs if any
    """
    from .courts import courts

    court_str = strip_punc(court_str)
    matches = _filter_out_parents(
        _filter_courts_by_name(
            _filter_courts_by_location(
                _filter_courts_by_bankruptcy(courts, bankruptcy), location
            ),
            court_str,
            allow_partial_matches,
        )
    )

    # Match against dates
    if date_found:
        matches = _filter_courts_by_date(matches, date_found, strict_dates)

    # Check if the matches are parent/children of each other
    # for example California Court of Appeal, First Appellate District
    # is a child of California Court of Appeals
    # Reduce that list to just child element.

    return [match["id"] for match in matches]
