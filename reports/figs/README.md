# `reports/figs/` — empty on purpose

A fresh clone has nothing in this folder but this file and a `.gitkeep`. That is by design:
`.gitignore:42` excludes `reports/figs/**`. The eight figures `f1`–`f8` are written here as both
`.png` and `.svg` — about 16 MB on disk, of which `f4_mask_resolution.svg` alone is 13.7 MB. They
are generated, not authored, and a generated 13.7 MB file does not belong in a git history.

Regenerate all of them with:

```bash
pip install -e ".[app]"          # matplotlib lives in the app extra, not the core install
python -m aqaba_chl.figures --all
```

`--list` prints each figure with the claim it makes; `--only <name>` renders one.
⚠ The figures read ingested artefacts under `data/`, which is also gitignored — on a machine that
has not run the ingests they are blocked until it does. The rebuild order and its honest cost are
tabulated in the figure spec.

The registry is self-discovering, so a new `fN_*.py` module is picked up without being registered
anywhere. Every figure stamps its own scope tag, caveat and generating command onto the image
through `aqaba_chl/figures/_style.py::finish()`, which **raises rather than draw a stampless
figure**, and which rejects any scope outside `{RESERVE, CORRIDOR, BOX, GULF}`. A figure is the
thing most likely to be screenshotted out of context; this is how it carries its own scope with it.

What each figure claims, what it takes as input, its scope and the caveat that must travel with it
are all in [`../../docs/method/figure-spec.md`](../../docs/method/figure-spec.md).
`python -m aqaba_chl.demo --write` embeds whatever is in this folder into
[`../../docs/mvp-demo.html`](../../docs/mvp-demo.html) as base64 data URLs, and writes labelled
placeholders instead when the folder is empty.
