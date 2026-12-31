from dataclasses import dataclass
from typing import Any, NotRequired

from typing_extensions import TypedDict

from courts_db.text_utils import Pattern


@dataclass(kw_only=True, slots=True)
class DateRange:
    start: str | None
    end: str | None
    reorganization: list[str] | None = None
    notes: str | None = None
    name: str | None = None
    reason: str | None = None


class CourtDict(TypedDict):
    active: NotRequired[bool]
    case_types: NotRequired[list[str]]
    citation_string: str
    court_url: NotRequired[str]
    dates: list[DateRange]
    examples: list[str]
    id: str
    level: NotRequired[str | None]
    location: str
    name: str
    regex: list[Pattern]
    system: str
    type: str | None
    notes: NotRequired[str | None]
    name_abbreviation: NotRequired[str | None]
    jurisdiction: NotRequired[str | None]
    parent: NotRequired[str | None]
    locations: NotRequired[int]
    cites: NotRequired[list[str]]
    sub_names: NotRequired[list[str]]
    divisions: NotRequired[list[str]]
    division_type: NotRequired[str]
    federal_circuit: NotRequired[int]
    lower_courts: NotRequired[list[str]]
    appeal_to: NotRequired[str | None]


@dataclass(kw_only=True, slots=True)
class Court:
    active: bool | None = None
    case_types: list[str] | None = None
    citation_string: str
    court_url: str | None = None
    dates: list[DateRange]
    examples: list[str]
    id: str
    level: str | None = None
    location: str
    name: str
    regex: list[Pattern]
    system: str
    type: str | None
    notes: str | None = None
    name_abbreviation: str | None = None
    jurisdiction: str | None = None
    parent: str | None = None
    locations: int | None = None
    cites: list[str] | None = None
    sub_names: list[str] | None = None
    divisions: list[str] | None = None
    division_type: str | None = None
    federal_circuit: int | None = None
    lower_courts: list[str] | None = None
    appeal_to: str | None = None

    def __getitem__(self, k: object) -> Any:
        return getattr(self, k)

    def get(self, k: object, default: Any = None) -> Any:
        return getattr(self, k, default)
