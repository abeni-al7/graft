"""Ordering for npm version strings (semver 2.0 precedence)."""

import re
from functools import total_ordering

_SEMVER = re.compile(
    r"^v?(?P<major>\d+)\.(?P<minor>\d+)\.(?P<patch>\d+)"
    r"(?:-(?P<pre>[0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$"
)


@total_ordering
class Version:
    """A parsed version. Strings that aren't semver sort after every valid version."""

    __slots__ = ("pre", "release", "text", "valid")

    def __init__(self, text: str) -> None:
        self.text = text
        match = _SEMVER.match(text.strip())
        self.valid = match is not None
        if match:
            self.release = (int(match["major"]), int(match["minor"]), int(match["patch"]))
            self.pre = tuple(
                int(part) if part.isdigit() else part
                for part in (match["pre"].split(".") if match["pre"] else ())
            )
        else:
            self.release = (0, 0, 0)
            self.pre = ()

    @property
    def major(self) -> int:
        return self.release[0]

    def _key(self) -> tuple:
        if not self.valid:
            return (1, (), 0, (), self.text)
        # A release sorts after its prereleases; numeric identifiers sort before alphanumeric ones.
        pre = tuple((0, p, "") if isinstance(p, int) else (1, 0, p) for p in self.pre)
        return (0, self.release, 0 if self.pre else 1, pre, "")

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Version) and self._key() == other._key()

    def __lt__(self, other: "Version") -> bool:
        return self._key() < other._key()

    def __hash__(self) -> int:
        return hash(self._key())

    def __repr__(self) -> str:
        return f"Version({self.text!r})"


def newer(a: str, b: str) -> bool:
    """True when version a has higher precedence than version b."""
    return Version(a) > Version(b)
