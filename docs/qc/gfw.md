# Measurement reliability — Global Fishing Watch / AIS

> ## ⚠⚠ STALE 2026-08-09 — the sentence below about the token is no longer true
> **A token is now held and verified.** It authenticates: the same endpoint returns **HTTP 401
> without it and 422 with it**, and a live query returns **200**. The blocker this page describes
> is gone.
>
> **What replaced it is not better, it is different.** `sources/gfw.py` calls `head_ok()` **without**
> the token — so the HTTP 401 this page reports was never evidence about a token at all — and its
> authenticated branch is `[untested]` and unwritten. The probe now returns `ERROR`, not `BLOCKED`.
> **Coverage of the box is still UNKNOWN and must not be quoted.**
>
> ⚠ **This page was deliberately NOT regenerated, and this banner is deliberately hand-placed on a
> generated file.** Re-running the report today would replace `BLOCKED` with `ERROR` — and that is
> a *worse* thing to publish, because `BLOCKED` names a missing credential a reader can go and get,
> while `ERROR` names broken code and says nothing about why. **Write the 4wings report call first,
> then regenerate** — which erases this banner, and is how it is meant to end.
>
> A page that is wrong for a good reason has to say so. A stale page that announces its staleness is
> honest; one that does not is a silent failure of exactly the kind this whole report exists to catch.

> **Status:** GENERATED — do not hand-edit; fix the loader or the config and re-run  
> ⚠ **One exception is live on this file:** the STALE banner above is hand-placed and survives until
> the next legitimate regeneration removes it. Do not add a second one — fix the loader instead.  
> **Last verified:** 2026-08-09, by `python -m aqaba_chl.qc.report --write`  
> **Owns:** whether this stream's values can be trusted, and which tests were not run  
> **Does not own:** what the stream *is* ([../source-inventory.md](../source-inventory.md)) · what may be claimed from it ([../gate1-new-variables.md](../gate1-new-variables.md)) · our own results ([../../RESULTS.md](../../RESULTS.md))  
> **Read when:** before consuming this stream in any gate, and before quoting a number derived from it

## ⬛ NO SERIES — and that is the finding, not a gap in this report

> BLOCKED — no GFW API token is held. This is an owner action (register for a free token), not an engineering task, and until it lands there is no series to flag. Coverage is UNKNOWN, not zero.

| | |
| --- | --- |
| **Role** | `ingest+add` — ours to quality-control and fuse; the measurement is theirs |
| **What it is** | vessel activity — Variable K's only input |
| **Licence** | 🚫 VERIFIED_RESTRICTED — CC BY-NC 4.0 on most API products. Settle this BEFORE building on it, not after |
| **Provenance** | `python -m aqaba_chl.sources.gfw` |
| **Inventory row** | [`gfw`](../source-inventory.md) |

**Nothing below this line ran.** A flag table is not printed, because an empty flag
table and a clean flag table are indistinguishable at a glance and only one of them
is true here.

