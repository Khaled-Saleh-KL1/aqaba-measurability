"""Presentation only — colours, type, layout. ⚠ NO DATA REACHES THIS MODULE.

⚠ **This file is exempt from the no-literals guard, and the exemption is the reason it exists.**
CSS is unavoidably numeric — padding, weights, breakpoints — so the geometry is quarantined here
where a reviewer can see that none of it is a measurement. Every figure the site displays is
assembled in ``templates.py``, which the guard checks and which contains no numbers at all.

Legibility targets, from the brief: readable on a projector at the back of a room — large type,
high contrast, no thin greys. Colour never carries meaning alone; the basis strip and the
scorecard both pair colour with a label or a pattern.
"""

CSS = """
:root{--ink:#12171c;--dim:#4a5560;--line:#d7dde3;--bg:#fff;--panel:#f6f8fa;
--green:#0b6b3a;--red:#a1231b;--blue:#0b4f8a;--amberless:#5a4b00;
--obs:#0b4f8a;--per:#7a8a99;--clim:#a1231b}
*{box-sizing:border-box}
body{margin:0;font:17px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
color:var(--ink);background:var(--bg)}
.wrap{max-width:1040px;margin:0 auto;padding:0 24px 96px}
header.top{border-bottom:3px solid var(--ink);margin-bottom:32px}
header.top .wrap{padding-top:28px;padding-bottom:18px}
header.top h1{font-size:30px;margin:0 0 6px}
header.top p{margin:0;color:var(--dim);font-size:16px}
nav.main{display:flex;flex-wrap:wrap;gap:18px;margin-top:16px;font-size:16px}
nav.main a{color:var(--blue);text-decoration:none;font-weight:600}
nav.main a:hover{text-decoration:underline}
h1,h2,h3,h4{line-height:1.25}
h2{font-size:25px;margin:40px 0 14px;padding-bottom:7px;border-bottom:2px solid var(--line)}
h3{font-size:20px;margin:28px 0 10px}
a{color:var(--blue)}
table{border-collapse:collapse;width:100%;margin:18px 0;font-size:16px}
th,td{border:1px solid var(--line);padding:9px 11px;text-align:left;vertical-align:top}
th{background:var(--panel);font-weight:700}
code{background:var(--panel);padding:1px 5px;border-radius:3px;font-size:0.92em}
pre{background:var(--panel);padding:14px;overflow-x:auto;border-left:4px solid var(--line)}
pre code{background:none;padding:0}
blockquote{margin:16px 0;padding:10px 16px;background:var(--panel);border-left:4px solid var(--dim)}
blockquote p{margin:6px 0}
del{color:var(--dim)}
hr{border:0;border-top:1px solid var(--line);margin:32px 0}
ul{padding-left:22px}
.box{display:inline-block;width:1.2em;font-weight:700}
.box.done{color:var(--green)}
.lede{font-size:19px;color:var(--dim);margin:0 0 24px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.card{border:1px solid var(--line);border-radius:6px;padding:14px 16px;background:var(--bg)}
.card h3{margin:0 0 6px;font-size:17px}
.card p{margin:0;color:var(--dim);font-size:15px}
.verdict{font-weight:800;letter-spacing:.02em}
.v-del{color:var(--green)}
.v-closed{color:var(--red)}
.v-chron{color:var(--blue)}
.scorecard td:first-child{font-weight:650;width:24%}
.scorecard .num{font-variant-numeric:tabular-nums}
.panel{border:2px solid var(--ink);border-radius:8px;padding:20px 22px;margin:26px 0;
background:var(--panel)}
.panel h2{margin-top:0;border:0;padding:0}
.headline{font-size:44px;font-weight:800;line-height:1.05;margin:6px 0 2px;
font-variant-numeric:tabular-nums}
.headline .unit{font-size:20px;font-weight:600;color:var(--dim)}
.sub{font-size:17px;color:var(--dim);margin:0 0 14px}
.strip{display:flex;gap:5px;margin:12px 0 6px}
.strip .day{flex:1;text-align:center;border-radius:4px;padding:7px 2px;font-size:13px;
font-weight:700;color:#fff}
.strip .obs{background:var(--obs)}
.strip .per{background:var(--per);background-image:repeating-linear-gradient(45deg,
rgba(255,255,255,.35) 0 5px,transparent 5px 10px)}
.strip .clim{background:var(--clim);background-image:repeating-linear-gradient(-45deg,
rgba(255,255,255,.45) 0 3px,transparent 3px 7px)}
.legend{display:flex;flex-wrap:wrap;gap:16px;font-size:14px;color:var(--dim);margin-top:6px}
.legend b{color:var(--ink)}
.note{font-size:14px;color:var(--dim);margin-top:10px}
.warn{border-left:4px solid var(--red);background:#fdf5f4;padding:10px 14px;margin:14px 0;
font-size:15px}
.absent{color:var(--dim);font-style:italic}
.hero{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1fr);gap:26px;
align-items:start;margin-bottom:8px}
.hero-side .panel{margin:0}
.hero .scorecard{font-size:15px}
.hero .scorecard th,.hero .scorecard td{padding:7px 9px}
.hero .headline{font-size:38px}
@media(max-width:980px){.hero{grid-template-columns:1fr}}
.absent-panel{border-color:var(--red)}
.absent-kind{font-weight:800;color:var(--red);margin:0 0 6px;letter-spacing:.02em}

/* ---- production data views: tiles, tables, chips, inline bars ---- */
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:18px 0 26px}
.tile{border:1px solid var(--line);border-radius:8px;padding:12px 14px;background:var(--bg)}
.tile .k{font-size:11px;letter-spacing:.09em;text-transform:uppercase;color:var(--dim);
font-weight:700;margin:0 0 4px}
.tile .v{font-size:23px;font-weight:750;line-height:1.15;font-variant-numeric:tabular-nums;margin:0}
.tile .v small{font-size:13px;font-weight:600;color:var(--dim)}
.tile.flag{border-color:var(--red);background:#fdf5f4}
.tile.flag .v{color:var(--red)}

table.data{border-collapse:separate;border-spacing:0;width:100%;margin:14px 0 6px;font-size:15px;
border:1px solid var(--line);border-radius:8px;overflow:hidden}
table.data th{background:var(--panel);font-size:11px;letter-spacing:.07em;text-transform:uppercase;
color:var(--dim);font-weight:800;padding:10px 12px;border:0;border-bottom:2px solid var(--line);
text-align:left;white-space:nowrap}
table.data td{padding:10px 12px;border:0;border-bottom:1px solid var(--line);vertical-align:middle}
table.data tbody tr:last-child td{border-bottom:0}
table.data tbody tr:nth-child(even){background:#fafbfc}
table.data .n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
table.data .lead{font-weight:750;white-space:nowrap}
table.data .muted{color:var(--dim)}
table.data tr.dim td{color:var(--dim)}

.chip{display:inline-block;font-size:11px;font-weight:800;letter-spacing:.05em;padding:3px 9px;
border-radius:999px;text-transform:uppercase}
.chip.solid{background:#e3eefa;color:var(--blue)}
.chip.faded{background:#eef1f4;color:var(--dim)}
.chip.na{background:#f4eaea;color:var(--red)}

.bar{display:flex;align-items:center;gap:8px;min-width:132px}
.bar .track{flex:1;height:7px;background:#e9edf1;border-radius:4px;overflow:hidden}
.bar .fill{display:block;height:100%;background:var(--blue);border-radius:4px}
.bar .fill.neg{background:var(--red)}
.bar .val{font-variant-numeric:tabular-nums;font-size:13px;min-width:52px;text-align:right}
.dv{display:flex;align-items:center;gap:8px;min-width:150px}
.dv .axis{position:relative;flex:1;height:16px;background:#f2f4f6;border-radius:3px}
.dv .axis:before{content:"";position:absolute;left:50%;top:0;bottom:0;width:1px;background:#c8cfd6}
.dv .seg{position:absolute;top:3px;height:10px;border-radius:2px}
.dv .seg.pos{background:var(--blue);left:50%}
.dv .seg.neg{background:var(--red)}

.tblnote{font-size:13px;color:var(--dim);margin:4px 0 26px}
.tblnote strong{color:var(--ink)}
footer{border-top:1px solid var(--line);margin-top:56px;padding-top:18px;font-size:14px;
color:var(--dim)}
@media print{nav.main{display:none}}
"""
