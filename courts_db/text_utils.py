import re
from abc import ABC, abstractmethod
from functools import cache
from string import punctuation

from typing_extensions import override

reg_punc = re.compile(f"[{re.escape(punctuation)}]")
combined_whitespace = re.compile(r"\s{2,}")


def strip_punc(court_str: str) -> str:
    """Remove whitespace from court_str.
    :param: court_str: The court string
    :return: The court string without extra whitespace
    """
    return combined_whitespace.sub(" ", court_str).strip()


ordinals = (
    "first",
    "second",
    "third",
    "fourth",
    "fifth",
    "sixth",
    "seventh",
    "eighth",
    "nineth",
    "tenth",
    "eleventh",
    "twelveth",
    "thirteenth",
    "fourteenth",
    "fifteenth",
    "sixteenth",
    "seventeenth",
    "eighteenth",
    "nineteenth",
    "twentieth",
    "twenty(-| )first",
    "twenty(-| )secondth",
    "twenty(-| )third",
    "twenty(-| )fourth",
    "twenty(-| )fifth",
    "twenty(-| )sixth",
    "twenty(-| )seventh",
    "twenty(-| )eighth",
    "twenty(-| )nineth",
    "thirtieth",
    "thirty(-| )first",
    "thirty(-| )secondth",
    "thirty(-| )third",
    "thirty(-| )fourth",
    "thirty(-| )fifth",
    "thirty(-| )sixth",
    "thirty(-| )seventh",
    "thirty(-| )eighth",
    "thirty(-| )nineth",
    "fortieth",
    "fourty(-| )first",
    "fourty(-| )secondth",
    "fourty(-| )third",
    "fourty(-| )fourth",
    "fourty(-| )fifth",
    "fourty(-| )sixth",
    "fourty(-| )seventh",
    "fourty(-| )eighth",
    "fourty(-| )nineth",
    "fiftieth",
    "fifty(-| )first",
    "fifty(-| )secondth",
    "fifty(-| )third",
    "fifty(-| )fourth",
    "fifty(-| )fifth",
    "fifty(-| )sixth",
    "fifty(-| )seventh",
    "fifty(-| )eighth",
    "fifty(-| )nineth",
    "sixtieth",
    "sixty(-| )first",
    "sixty(-| )secondth",
    "sixty(-| )third",
    "sixty(-| )fourth",
    "sixty(-| )fifth",
    "sixty(-| )sixth",
    "sixty(-| )seventh",
    "sixty(-| )eighth",
    "sixty(-| )nineth",
    "seventieth",
    "seventy(-| )first",
    "seventy(-| )secondth",
    "seventy(-| )third",
    "seventy(-| )fourth",
    "seventy(-| )fifth",
    "seventy(-| )sixth",
    "seventy(-| )seventh",
    "seventy(-| )eighth",
    "seventy(-| )nineth",
    "eightieth",
    "eighty(-| )first",
    "eighty(-| )secondth",
    "eighty(-| )third",
    "eighty(-| )fourth",
    "eighty(-| )fifth",
    "eighty(-| )sixth",
    "eighty(-| )seventh",
    "eighty(-| )eighth",
    "eighty(-| )nineth",
    "ninetieth",
    "ninety(-| )first",
    "ninety(-| )secondth",
    "ninety(-| )third",
    "ninety(-| )fourth",
    "ninety(-| )fifth",
    "ninety(-| )sixth",
    "ninety(-| )seventh",
    "ninety(-| )eighth",
    "ninety(-| )nineth",
    "one[- ]hundredth",
)


@cache
def ordinal(start: int, end: int) -> str:
    return f"(({')|('.join(ordinals[start - 1 : end])}))"


class Pattern(ABC):
    @abstractmethod
    def fullmatch(self, s: str) -> str | None: ...

    @abstractmethod
    def partialmatch(self, s: str) -> str | None: ...


class Regex(Pattern, str):
    __slots__ = ("pattern",)

    @override
    def fullmatch(self, s: str) -> str | None:
        if not hasattr(self, "pattern"):
            self.pattern = re.compile(self, (re.I | re.U))
        return s if self.pattern.fullmatch(s) else None

    @override
    def partialmatch(self, s: str) -> str | None:
        if not hasattr(self, "pattern"):
            self.pattern = re.compile(self, (re.I | re.U))
        return m.group() if (m := self.pattern.search(s)) else None


class Exact(str, Pattern):
    __slots__ = ()

    def __new__(cls, content: str):
        return super().__new__(cls, content.lower())

    @override
    def fullmatch(self, s: str) -> str | None:
        return s if s.lower() == self else None

    @override
    def partialmatch(self, s: str) -> str | None:
        try:
            i = s.lower().index(self)
        except Exception:
            return None
        else:
            return s[i : i + len(self)]
