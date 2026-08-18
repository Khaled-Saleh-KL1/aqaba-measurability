"""Enforce the forbidden phrasings in ``docs/briefs/mvp-demo-brief.md`` section 3.

The ledger, decision log, and canonical-number table necessarily repeat bad wording while
explaining why it is bad.  This guard therefore matches affirmative claim shapes, not bare
numbers, and ignores examples in code fences, inline code, and struck-through text.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class ClaimRule:
    name: str
    pattern: re.Pattern[str]
    allowed_context: re.Pattern[str]
    correction: str


def _rx(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


RULES = (
    ClaimRule(
        "unqualified thermal record",
        _rx(r"\b42[- ]year(?:\s+daily)?\s+thermal\s+record\b"),
        _rx(r"\b(?:never|not|unqualified|wrong|forbidden|premise|flag|catch|archive census)\b"),
        'Say "42 years available in archive, 13 processed at 100 m — 1,452 scenes now ingested".',
    ),
    ClaimRule(
        "coarse-mask species count",
        _rx(r"\b566\s+(?:marine\s+)?species\b"),
        _rx(r"\b(?:never|not|wrong|forbidden|mask|coarse|etopo|flag|catch|do not quote)\b"),
        'Say "between 1,057 and 1,629 marine species over the north stretch — a bracket".',
    ),
    ClaimRule(
        # ⚠⚠ Banned 2026-08-10, and not merely because no command prints it. The record it claims
        # to summarise is a SAWTOOTH: it climbs ~2.3 m, resets -1.97 m at the 2011 observer
        # boundary, climbs ~1.7 m again, and the two era means end 0.01 m apart over fifteen
        # years. The pooled fit is +0.066 m/yr. `+0.25` survived because it coincides with
        # `iqr_over_median = 0.250`, which gate_a1 does print and which is not a rate.
        "unevidenced clearing trend",
        _rx(r"\+?0\.25\s*m\s*/\s*yr"),
        _rx(r"\b(?:never|not|no|wrong|forbidden|banned|retired|flag|catch|do not quote|"
            r"coincid\w*|uncomputed|sawtooth)\b"),
        'Say "no clearing trend is demonstrated — the record resets 1.97 m at the 2011 observer '
        'boundary and the pooled fit is +0.066 m/yr".',
    ),
    ClaimRule(
        "unexplained sensor bias",
        _rx(
            r"(?:[-−]0\.811\s*K.{0,24}\bsensor\s+bias\b|"
            r"\bsensor\s+bias\b.{0,24}[-−]0\.811\s*K)"
        ),
        _rx(r"\b(?:never|not|wrong|forbidden|flag|catch|do not quote)\b"),
        'Say "a 0.8 K step we can measure and must correct before crossing it".',
    ),
    ClaimRule(
        "GBIF count presented as marine biodiversity",
        _rx(
            r"(?:\b(?:marine|biodiversity)\b.{0,48}\b222,136\s+records\b|"
            r"\b222,136\s+records\b.{0,48}\b(?:marine|biodiversity)\b)"
        ),
        _rx(r"\b(?:never|not|wrong|forbidden|worthless|flag|catch|do not quote)\b"),
        'Say "between 1,057 and 1,629 marine species over the north stretch — a bracket".',
    ),
    ClaimRule(
        "absolute-temperature agreement",
        _rx(r"\bagree(?:s|d)?\s+on\s+(?:absolute\s+)?temperature\b"),
        _rx(r"\b(?:never|not|wrong|forbidden|refus|flag|catch)\w*\b"),
        'Say "two independent routes agree on anomalies".',
    ),
    ClaimRule(
        "sea-level availability",
        _rx(r"\bwe\s+(?:hold|have|measure|measured)\s+(?:a\s+)?sea[- ]level\b"),
        _rx(r"\b(?:never|not|wrong|forbidden|flag|catch)\b"),
        'Say "no Jordanian gauge exists; the trend fails on coverage".',
    ),
    ClaimRule(
        "measured tide stage",
        _rx(
            r"(?:\b(?:measured|observed)\s+tide\s+stage\b|"
            r"\btide\s+stage\s+(?:is|was|has\s+been)\s+(?:measured|observed)\b)"
        ),
        _rx(r"\b(?:never|not|wrong|forbidden|flag|catch)\b"),
        'Say "modelled at every overpass, extrapolated 11 km".',
    ),
    ClaimRule(
        "Jordanian coral-cover claim",
        _rx(r"\bJordanian\s+coral\s+cover\b"),
        _rx(r"\b(?:never|not|no|nothing|wrong|forbidden|cannot|may not|flag|catch)\b"),
        'Say "Eilat, regional context, attributed".',
    ),
    ClaimRule(
        "vessel-traffic figure",
        _rx(
            r"(?:\b(?:vessel\s+)?traffic\s+(?:figure|count|estimate|total)\b|"
            r"\bwe\s+(?:hold|have|measured)\b.{0,32}\b(?:vessel\s+)?traffic\b)"
        ),
        _rx(r"\b(?:never|not|no|nothing|blocked|unknown|wrong|forbidden|flag|catch)\b"),
        "Say nothing yet; vessel traffic is blocked on a token.",
    ),
    ClaimRule(
        "reserve-scale CRW claim",
        _rx(
            r"(?:\b(?:CRW|CoralTemp|NOAA)\b.{0,80}\breserve[- ]scale\b|"
            r"\breserve[- ]scale\b.{0,80}\b(?:CRW|CoralTemp|NOAA)\b)"
        ),
        _rx(r"\b(?:never|not|no|cannot|context|wrong|forbidden|refus|flag|catch)\w*\b"),
        "Describe CRW at the Reserve as basin-scale context.",
    ),
)


def _tracked_markdown() -> list[Path]:
    result = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--", "*.md"],
        check=True,
        capture_output=True,
        text=True,
    )
    return [ROOT / name for name in result.stdout.split("\0") if name]


def _claim_lines(text: str):
    """Yield visible prose lines; examples and visibly retired wording are not claims."""
    in_fence = False
    for number, raw_line in enumerate(text.splitlines(), start=1):
        if raw_line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        line = re.sub(r"~~.*?~~", "", raw_line)
        line = re.sub(r"`[^`]*`", "", line)
        yield number, line


def _violations(paths: list[Path]) -> list[str]:
    found = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for number, line in _claim_lines(text):
            for rule in RULES:
                if rule.pattern.search(line) and not rule.allowed_context.search(line):
                    relative = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
                    found.append(
                        f"{relative}:{number}: {rule.name}: {line.strip()}\n"
                        f"  Correct wording: {rule.correction}"
                    )
    return found


def test_no_tracked_markdown_makes_a_forbidden_claim():
    violations = _violations(_tracked_markdown())
    assert not violations, "Forbidden claim wording found:\n" + "\n".join(violations)


def test_the_three_room_damaging_claim_shapes_are_detected(tmp_path):
    scratch = tmp_path / "scratch.md"
    scratch.write_text(
        "We found 566 species.\n"
        "The 42-year thermal record is ready.\n"
        "The -0.811 K sensor bias is published.\n",
        encoding="utf-8",
    )
    violations = _violations([scratch])
    assert len(violations) == 3


def test_prohibitions_are_not_mistaken_for_claims(tmp_path):
    scratch = tmp_path / "ledger.md"
    scratch.write_text(
        "Never say 566 marine species.\n"
        "The 42-year thermal record is an archive census, not a daily series.\n"
        "DO NOT QUOTE ~~566 species~~ — a mask artefact.\n",
        encoding="utf-8",
    )
    assert _violations([scratch]) == []
