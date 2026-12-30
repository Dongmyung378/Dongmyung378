"""Parse official public solved.ac profile statistics without network access."""

from __future__ import annotations

import json
import re

_TIER_GROUPS = ("Bronze", "Silver", "Gold", "Platinum", "Diamond", "Ruby")
_ROMAN = ("V", "IV", "III", "II", "I")
_KEY_RE = re.compile(r"[A-Za-z_$][A-Za-z0-9_$]*")
_REF_RE = re.compile(r"\$R\[\d+\]=")
_NUM_RE = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
_SCRIPT_RE = re.compile(
    r'<script[^>]+id="\$tsr-stream-barrier"[^>]*>(.*?)</script>', re.DOTALL
)
_DESC_RE = re.compile(
    r'<meta[^>]+name="description"[^>]+content="([^"]+)"', re.IGNORECASE
)


def tier_name(tier: int) -> str:
    """Map solved.ac integer tier (0..31) to its official tier label."""
    if isinstance(tier, bool) or not isinstance(tier, int) or not 0 <= tier <= 31:
        raise ValueError("solved.ac tier must be an integer from 0 to 31")
    if tier == 0:
        return "Unrated"
    if tier == 31:
        return "Master"
    group = _TIER_GROUPS[(tier - 1) // 5]
    level = _ROMAN[(tier - 1) % 5]
    return f"{group} {level}"


class _SerovalReader:
    """Minimal recursive-descent parser for a Seroval-serialized JS object."""

    def __init__(self, text: str, pos: int) -> None:
        self.text = text
        self.pos = pos
        self.length = len(text)

    def _skip_ws(self) -> None:
        while self.pos < self.length and self.text[self.pos] in " \t\r\n":
            self.pos += 1

    def _skip_ref_assign(self) -> None:
        self._skip_ws()
        match = _REF_RE.match(self.text, self.pos)
        if match:
            self.pos = match.end()
            self._skip_ws()

    def _read_string(self) -> str:
        start = self.pos
        self.pos += 1
        while self.pos < self.length:
            ch = self.text[self.pos]
            if ch == "\\":
                self.pos += 2
                continue
            if ch == '"':
                self.pos += 1
                return json.loads(self.text[start : self.pos])
            self.pos += 1
        raise ValueError("Unterminated string in solved.ac SSR payload")

    def read_value(self):
        self._skip_ref_assign()
        if self.pos >= self.length:
            raise ValueError("Unexpected end of solved.ac SSR payload")
        ch = self.text[self.pos]
        if ch == "{":
            return self.read_object()
        if ch == "[":
            return self.read_array()
        if ch == '"':
            return self._read_string()
        if self.text.startswith("!0", self.pos):
            self.pos += 2
            return True
        if self.text.startswith("!1", self.pos):
            self.pos += 2
            return False
        if self.text.startswith("true", self.pos):
            self.pos += 4
            return True
        if self.text.startswith("false", self.pos):
            self.pos += 5
            return False
        if self.text.startswith("null", self.pos):
            self.pos += 4
            return None
        if self.text.startswith("void 0", self.pos):
            self.pos += 6
            return None
        if self.text.startswith("undefined", self.pos):
            self.pos += 9
            return None
        if self.text.startswith("$R[", self.pos):
            end = self.text.find("]", self.pos)
            if end == -1:
                raise ValueError("Malformed $R reference in solved.ac SSR payload")
            ref = self.text[self.pos : end + 1]
            self.pos = end + 1
            return ref
        num = _NUM_RE.match(self.text, self.pos)
        if num:
            token = num.group(0)
            self.pos = num.end()
            return float(token) if any(c in token for c in ".eE") else int(token)
        raise ValueError(f"Unsupported token in solved.ac SSR payload at {self.pos}")

    def read_array(self) -> list:
        self.pos += 1  # '['
        items = []
        self._skip_ws()
        if self.pos < self.length and self.text[self.pos] == "]":
            self.pos += 1
            return items
        while True:
            items.append(self.read_value())
            self._skip_ws()
            if self.pos < self.length and self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.pos < self.length and self.text[self.pos] == "]":
                self.pos += 1
                return items
            raise ValueError("Malformed array in solved.ac SSR payload")

    def read_object(self) -> dict:
        self.pos += 1  # '{'
        obj = {}
        self._skip_ws()
        if self.pos < self.length and self.text[self.pos] == "}":
            self.pos += 1
            return obj
        while True:
            self._skip_ws()
            if self.pos < self.length and self.text[self.pos] == '"':
                key = self._read_string()
            else:
                match = _KEY_RE.match(self.text, self.pos)
                if not match:
                    raise ValueError(f"Expected object key in solved.ac SSR payload at {self.pos}")
                key = match.group(0)
                self.pos = match.end()
            self._skip_ws()
            if self.pos >= self.length or self.text[self.pos] != ":":
                raise ValueError(f"Expected ':' after key {key!r} in solved.ac SSR payload")
            self.pos += 1
            obj[key] = self.read_value()
            self._skip_ws()
            if self.pos < self.length and self.text[self.pos] == ",":
                self.pos += 1
                continue
            if self.pos < self.length and self.text[self.pos] == "}":
                self.pos += 1
                return obj
            raise ValueError("Malformed object in solved.ac SSR payload")


def _extract_profile_object(script_text: str, handle: str) -> dict:
    needle = f'handle:{json.dumps(handle)}'
    candidates = []
    search_from = 0
    while True:
        idx = script_text.find(needle, search_from)
        if idx == -1:
            break
        search_from = idx + len(needle)
        # Walk backwards to the opening '{' of the enclosing object.
        depth = 0
        start = -1
        for pos in range(idx - 1, -1, -1):
            ch = script_text[pos]
            if ch == "}":
                depth += 1
            elif ch == "{":
                if depth == 0:
                    start = pos
                    break
                depth -= 1
        if start == -1:
            continue
        try:
            obj = _SerovalReader(script_text, start).read_object()
        except ValueError:
            continue
        if (
            isinstance(obj, dict)
            and obj.get("handle") == handle
            and "rating" in obj
            and "solvedCount" in obj
            and "tier" in obj
        ):
            candidates.append(obj)
    if len(candidates) != 1:
        raise ValueError(
            f"Expected exactly one solved.ac profile object for {handle!r}, found {len(candidates)}"
        )
    return candidates[0]


def _integer(value: object, field: str, minimum: int = 0, maximum: int | None = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"solved.ac {field} must be an integer >= {minimum}")
    if maximum is not None and value > maximum:
        raise ValueError(f"solved.ac {field} must be <= {maximum}")
    return value


def _boolean(value: object, field: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"solved.ac {field} must be a boolean")
    return value


def _check_meta_description(profile_html: str, handle: str, tier_label: str, rating: int, solved: int) -> None:
    match = _DESC_RE.search(profile_html)
    if not match:
        return
    description = match.group(1)
    if handle not in description:
        raise ValueError("solved.ac meta description handle does not match")
    if tier_label not in description:
        raise ValueError("solved.ac meta description tier does not match SSR state")
    numbers = [int(n.replace(",", "")) for n in re.findall(r"[0-9][0-9,]*", description.replace(handle, ""))]
    if rating not in numbers or solved not in numbers:
        raise ValueError("solved.ac meta description numbers do not match SSR state")


def parse_solvedac_user(user: dict, handle: str) -> dict:
    """Validate a solved.ac user profile object from API v4 JSON or public SSR HTML."""
    if not isinstance(handle, str) or not handle or handle != handle.strip():
        raise ValueError("handle must be a nonempty account name without surrounding whitespace")
    if not isinstance(user, dict):
        raise ValueError("solved.ac user payload must be a JSON object")
    if user.get("handle") != handle:
        raise ValueError("solved.ac returned a different account")

    raw_tier = user.get("tier")
    tier = 0 if raw_tier is None else _integer(raw_tier, "tier", 0, 31)
    tier_label = tier_name(tier)
    rating = _integer(user.get("rating"), "rating", 0)
    solved = _integer(user.get("solvedCount"), "solvedCount", 0)
    user_class = _integer(user.get("class"), "class", 0, 10)
    class_plus = _boolean(user.get("classPlus", False), "classPlus")
    class_stars = _boolean(user.get("classStars", user.get("classStar", False)), "classStars")
    if user_class == 0 and (class_plus or class_stars):
        raise ValueError("solved.ac class 0 cannot have class decorations")
    class_decoration = "++" if class_stars else ("+" if class_plus else "")

    current_streak = _integer(user.get("currentStreak"), "currentStreak", 0)
    max_streak = _integer(user.get("maxStreak"), "maxStreak", 0)
    if max_streak < current_streak:
        raise ValueError("solved.ac maxStreak cannot be less than currentStreak")

    histogram = user.get("ratingProblemsHistogram")
    if not isinstance(histogram, list) or len(histogram) != 31:
        raise ValueError("solved.ac ratingProblemsHistogram must contain 31 tier counts")
    counts = [_integer(v, f"ratingProblemsHistogram[{i}]", 0) for i, v in enumerate(histogram)]
    histogram_total = sum(counts)
    if histogram_total > solved:
        raise ValueError("solved.ac ratingProblemsHistogram sum exceeds solvedCount")

    tier_counts = {
        "Bronze": sum(counts[1:6]),
        "Silver": sum(counts[6:11]),
        "Gold": sum(counts[11:16]),
        "Platinum": sum(counts[16:21]),
        "Diamond": sum(counts[21:26]),
        "Ruby": sum(counts[26:31]),
    }

    return {
        "tier": tier,
        "tier_name": tier_label,
        "rating": rating,
        "solved": solved,
        "class": user_class,
        "class_decoration": class_decoration,
        "current_streak": current_streak,
        "max_streak": max_streak,
        "top_rated_count": histogram_total,
        "tier_counts": tier_counts,
    }


def parse_solvedac_api_v4(payload: dict, handle: str) -> dict:
    """Return a validated solved.ac profile snapshot from GET /api/v4/users/{handle} JSON."""
    return parse_solvedac_user(payload, handle)


def parse_solvedac(profile_html: str, handle: str) -> dict:
    """Return a validated solved.ac profile snapshot from official public profile HTML."""
    if not isinstance(handle, str) or not handle or handle != handle.strip():
        raise ValueError("handle must be a nonempty account name without surrounding whitespace")
    if not isinstance(profile_html, str) or not profile_html.strip():
        raise ValueError("solved.ac profile HTML is empty")

    script_match = _SCRIPT_RE.search(profile_html)
    if not script_match:
        raise ValueError("solved.ac SSR data barrier script not found")

    user = _extract_profile_object(script_match.group(1), handle)
    parsed = parse_solvedac_user(user, handle)
    _check_meta_description(
        profile_html, handle, parsed["tier_name"], parsed["rating"], parsed["solved"]
    )
    return parsed
