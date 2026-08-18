"""Fetch-once-and-keep-the-bytes, shared by every probe.

Two rules this module exists to enforce, both learned elsewhere in this project:

1. **The raw response is kept on disk, unparsed.** Every count in ``docs/method/source-inventory.md``
   has to be re-derivable from a file rather than from a remembered API call. When a provider
   silently changes a field, the cached bytes are what makes that diagnosable instead of
   mysterious.
2. **A probe never reports a number it did not fetch.** :func:`get_json` and :func:`download`
   raise; they do not return a default. A probe catches the exception and reports
   :attr:`~aqaba_chl.sources.record.Status.ERROR`, which is a visibly different row from a real
   zero. Silent zeros are how the Kd matchup count came to be reported as 54 when it was 12.

⚠ **The cache never expires on its own.** These are archival sources — one is a 1985-present
daily record and one stopped in 1990 — so a stale hit is nearly always the right answer and a
re-download is nearly always waste. Pass ``refresh=True`` (``--refresh`` on every probe CLI) when
you actually want the wire again.
"""

from __future__ import annotations

import logging
from pathlib import Path

from .. import config

log = logging.getLogger(__name__)

#: Where cached responses land. Under ``data/raw/`` so ``.gitignore`` already covers them —
#: several of these are tens of megabytes and none of them is ours to redistribute.
CACHE_ROOT = config.RAW / "sources"

#: Generous, because CDS and NCEI both serve slowly under load, and a probe that times out
#: reports ERROR — which looks like a coverage question and is not one.
DEFAULT_TIMEOUT_S = 120

#: Sent on every request. Several of these hosts throttle or block unidentified clients, and an
#: anonymous default user-agent is a good way to have a probe fail for a reason nobody guesses.
USER_AGENT = (
    "aqaba-chl/0.1 (Gulf of Aqaba ocean-observation research; "
    "https://github.com/Khaled-Saleh-KL1/aqaba-measurability)"
)


def cache_dir(source: str) -> Path:
    """``data/raw/sources/<source>/``, created on demand."""
    d = CACHE_ROOT / source
    d.mkdir(parents=True, exist_ok=True)
    return d


def download(url: str, dest: Path, *, params: dict | None = None, refresh: bool = False,
             timeout: int = DEFAULT_TIMEOUT_S) -> Path:
    """GET ``url`` to ``dest``, reusing the file if it is already there.

    Raises on any non-200 or transport failure — see the module docstring on why this does not
    fall back to a default.
    """
    import requests

    if dest.exists() and dest.stat().st_size > 0 and not refresh:
        log.debug("cache hit %s", dest)
        return dest

    dest.parent.mkdir(parents=True, exist_ok=True)
    log.info("GET %s", url)
    r = requests.get(url, params=params, timeout=timeout,
                     headers={"User-Agent": USER_AGENT}, stream=True)
    r.raise_for_status()

    # Write through a temporary name: a probe interrupted mid-download otherwise leaves a
    # truncated file that the next run treats as a cache hit and parses as though it were whole.
    tmp = dest.with_suffix(dest.suffix + ".part")
    with tmp.open("wb") as fh:
        for chunk in r.iter_content(chunk_size=1 << 16):
            fh.write(chunk)
    tmp.replace(dest)
    return dest


def get_json(url: str, dest: Path, *, params: dict | None = None, refresh: bool = False,
             timeout: int = DEFAULT_TIMEOUT_S) -> dict:
    """:func:`download` plus a JSON parse, so the bytes behind a count stay on disk."""
    import json

    path = download(url, dest, params=params, refresh=refresh, timeout=timeout)
    with path.open() as fh:
        return json.load(fh)


def head_ok(url: str, *, timeout: int = 30) -> tuple[bool, int]:
    """``(reachable, status_code)`` without pulling a body — used by the credential-gated probes.

    A 401 here is a **finding**, not an error: it is the evidence that a source needs a
    registration we do not hold, which is what its inventory row has to say.
    """
    import requests

    try:
        r = requests.head(url, timeout=timeout, headers={"User-Agent": USER_AGENT},
                          allow_redirects=True)
        return r.status_code < 400, r.status_code
    except Exception as exc:  # noqa: BLE001 — a transport failure is a reportable outcome here
        log.warning("HEAD %s failed: %s", url, exc)
        return False, 0
