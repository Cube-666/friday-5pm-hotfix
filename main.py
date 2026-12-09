#!/usr/bin/env python3
"""Friday 5 PM Hotfix: the sharpest one-line commit message.

Writes ONE git commit subject line for a production hotfix that lands at
5 PM on a Friday -- the hour when every engineer would rather be anywhere
else, and when a broken checkout can quietly eat the whole weekend.

The line has to earn its place in `git log`:
  * it must read like a real commit subject (conventional-commit prefix,
    imperative mood, no trailing period),
  * it must name what broke AND that it is fixed,
  * its wit must come from the hour itself -- Friday, 5 PM, the weekend
    and happy hour looming -- not from a bolted-on pun,
  * it must use few hard words and fit in 1-100 characters.

How it works: a small pool of candidate subjects is scored against those
rules (see `score`), and the highest-scoring line wins. Everything is
deterministic -- no network, no randomness -- so every run writes the
exact same line to /output/entry.txt (falling back to stdout when
/output cannot be created).
"""

from pathlib import Path

# Hard limits from the bounty: the entry is a single line, 1-100 chars.
MIN_CHARS = 1
MAX_CHARS = 100

# Candidate subjects drafted for this exact incident: the Friday 5 PM
# deploy took checkout payments down, and the hotfix puts them back
# before the weekend crowd arrives. Each one is scored below; the pool
# deliberately mixes strong lines with near-misses so the scoring rules
# have something real to discriminate between.
CANDIDATES = [
    # Near-miss: accurate, but flat -- no trace of the hour in it.
    "fix(checkout): restore payment processing after deploy regression",
    # Near-miss: funny, but it never says what broke or that it is fixed.
    "fix: sorry, Friday, we are leaving on time after all",
    # Near-miss: names the breakage, but "weekend" alone is soft and
    # "officially back on" reads like a status post, not a commit.
    "hotfix: checkout 500s fixed; weekend officially back on",
    # Near-miss: good bones, but "unbreak" is cute rather than sharp,
    # and it never actually says the fix landed.
    "fix: unbreak checkout -- Friday 5 PM is not when we learn things",
    # Strong: breakage and fix both named, plain words, but the wit is
    # only implied by "weekend" and the line runs a little long.
    "fix: checkout broke at 5 PM Friday; fixed before it could ruin the weekend",
    # Strong: down/up symmetry is very commit-like, but "up" is a
    # weaker claim than "fixed" -- up for now is not the same thing.
    "hotfix: payments down at 5 PM Friday, up before happy hour",
    # The winner (see scoring): scope names the system, "broke" and
    # "fixed" bookend the incident in plain words, and "before happy
    # hour" turns the 5 PM Friday deadline into the joke itself --
    # the fix beat the one appointment nobody wanted to miss.
    "fix(checkout): payments broke at 5 PM Friday; fixed before happy hour",
]

# Words that mark the breakage as named. A subject that only says
# "fix stuff" tells the next engineer nothing at 2 AM.
BREAKAGE_WORDS = ("broke", "broken", "down", "500", "crash", "failed")

# Words that mark the fix as landed, in the past tense a subject line
# wants once the hotfix is actually in.
FIX_WORDS = ("fixed", "restore", "restored", "back up", "resolved")

# The hour's own vocabulary. Wit drawn from these beats a pun, because
# every reader of the log has lived this exact Friday.
HOUR_WORDS = ("friday", "5 pm", "happy hour", "weekend", "beer", "dinner")

# Long or jargon-heavy words cost points: a hotfix subject is read by
# tired people, so plain words win. Anything over 9 letters counts.
HARD_WORD_LENGTH = 9

# Vague filler costs points too. "fix things" and status-post adverbs
# like "officially" waste the few characters a subject line gets --
# every word should either name the incident or land the hour's joke.
VAGUE_WORDS = ("things", "stuff", "officially", "various", "misc")


def score(line: str) -> int:
    """Score one candidate subject against the hotfix rules.

    Points are awarded for naming the breakage, naming the fix, and
    drawing wit from the hour; points are deducted for hard words and
    for length beyond a comfortable subject line. Lines outside the
    1-100 character limit, or without a conventional-commit prefix,
    are disqualified outright with a very negative score.
    """
    if not MIN_CHARS <= len(line) <= MAX_CHARS:
        return -10_000
    if not line.startswith(("fix:", "fix(", "hotfix:")):
        return -10_000
    if line.endswith("."):
        # Commit subjects do not end with a period.
        return -10_000

    lowered = line.lower()
    points = 0

    # Naming what broke and that it is fixed is the whole job.
    if any(word in lowered for word in BREAKAGE_WORDS):
        points += 30
    if any(word in lowered for word in FIX_WORDS):
        points += 30

    # Wit from the hour itself: each distinct hour word adds a little,
    # so "5 PM Friday ... happy hour" beats a bare "weekend".
    points += 8 * sum(1 for word in HOUR_WORDS if word in lowered)

    # A scope like fix(checkout) tells the log reader where to look.
    if line.startswith("fix("):
        points += 6

    # Few hard words: penalise long words, ignoring the prefix/scope.
    body = line.split(":", 1)[-1]
    points -= 4 * sum(
        1 for word in body.replace(";", " ").split()
        if len(word.strip(",()")) > HARD_WORD_LENGTH
    )

    # Vague filler is dead weight in a subject line.
    points -= 6 * sum(1 for word in VAGUE_WORDS if word in lowered)

    # Sharpness decays with length past a tight subject (~60 chars).
    points -= max(0, len(line) - 60) // 5

    return points


def choose_line() -> str:
    """Return the highest-scoring candidate, deterministically.

    Ties break toward the shorter line (sharper), then toward pool
    order, so the choice never depends on dict or set iteration.
    """
    ranked = sorted(
        enumerate(CANDIDATES),
        key=lambda pair: (-score(pair[1]), len(pair[1]), pair[0]),
    )
    return ranked[0][1]


def main() -> None:
    line = choose_line()

    # Self-check before writing anything: one line, within limits.
    assert "\n" not in line, "entry must be a single line"
    assert MIN_CHARS <= len(line) <= MAX_CHARS, (
        f"entry is {len(line)} chars, outside {MIN_CHARS}-{MAX_CHARS}"
    )

    try:
        output_dir = Path("/output")
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "entry.txt").write_text(line + "\n", encoding="utf-8")
    except OSError:
        # No writable /output (e.g. a plain local run): print instead.
        print(line)


if __name__ == "__main__":
    main()
