#!/usr/bin/env python3
"""Markdown tables from bench.py results.

usage: make_report.py results/cold.json results/cold-ts.json results/warm.json > tables.md
"""
import json, statistics as st, sys

SCENARIOS = {
    "cold": "Cold build: no `.cache`, no `public`, no Twoslash cache (as on CI)",
    "cold-ts": "Cold build with the Twoslash cache kept (code samples already compiled)",
    "warm": "Rebuild with nothing changed (`.cache` and `public` kept)",
}
TOOLS = ("gatsby", "goatly")


def s(x):
    return f"{x:.1f} s"


def mb(x):
    return f"{x:,.0f} MB"


def load(path):
    data = json.load(open(path))
    by = {t: [r for r in data["results"] if r["tool"] == t] for t in TOOLS}
    assert all(r["exit"] == 0 for rs in by.values() for r in rs), f"failed run in {path}"
    assert len(by["gatsby"]) == len(by["goatly"]), path
    return data, by


def med(rs, key):
    return st.median(r[key] for r in rs)


names = None
summary = []
details = []
for path in sys.argv[1:]:
    data, by = load(path)
    env = data.get("env", {})
    names = names or {t: env.get(t, t).replace("gatsby@", "Gatsby ").replace("goatly@", "goatly ") for t in TOOLS}
    sc = data["scenario"]
    wall = {t: med(rs, "wall_s") for t, rs in by.items()}
    rss = {t: med(rs, "peak_rss_mb") for t, rs in by.items()}
    summary.append(f"| {SCENARIOS[sc]} | {s(wall['gatsby'])} | **{s(wall['goatly'])}** | **{wall['gatsby'] / wall['goatly']:.2f}×** "
                   f"| {mb(rss['gatsby'])} | **{mb(rss['goatly'])}** |")

    details.append(f"\n### {SCENARIOS[sc]}\n")
    details.append(f"| {len(by['gatsby'])} runs each | {names['gatsby']} | {names['goatly']} | goatly vs Gatsby |")
    details.append("| --- | ---: | ---: | ---: |")

    def row(label, key, fmt, ratio=True):
        vals = {t: [r[key] for r in rs] for t, rs in by.items()}
        m = {t: st.median(v) for t, v in vals.items()}
        rel = f"{m['goatly'] / m['gatsby'] * 100:.0f}%" if ratio else ""
        details.append(f"| {label} | {fmt(vals['gatsby'])} | {fmt(vals['goatly'])} | {rel} |")

    row("Wall time, median", "wall_s", lambda v: s(st.median(v)))
    row("Wall time, mean ± standard deviation", "wall_s", lambda v: f"{st.mean(v):.1f} ± {st.stdev(v):.1f} s", False)
    row("Wall time, fastest – slowest", "wall_s", lambda v: f"{min(v):.1f} – {max(v):.1f} s", False)
    row("CPU time (user + system), median", "cpu_s", lambda v: s(st.median(v)))
    row("Peak memory, RSS of all processes, median", "peak_rss_mb", lambda v: mb(st.median(v)))
    # PSS is sampled every 2 s (every 0.25 s in the first series, which has no "env"): too seldom for a
    # build of a few seconds
    if sc != "warm" or "env" not in data:
        row("Peak memory, PSS of all processes, median", "peak_pss_mb", lambda v: mb(st.median(v)))
    pages_key = "pages" if "pages" in by["gatsby"][0] else "html_files"
    row("HTML pages written", pages_key, lambda v: f"{v[0]:,}" if len(set(v)) == 1 else str(v), False)
    details.append("\nEach run, in the order they ran (the tool that goes first alternates):\n")
    details.append("| Run | Gatsby wall | Gatsby CPU | Gatsby RSS | goatly wall | goatly CPU | goatly RSS |")
    details.append("| ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for i in sorted({r["run"] for r in data["results"]}):
        g = next(r for r in by["gatsby"] if r["run"] == i)
        y = next(r for r in by["goatly"] if r["run"] == i)
        details.append(f"| {i} | {s(g['wall_s'])} | {s(g['cpu_s'])} | {mb(g['peak_rss_mb'])} "
                       f"| {s(y['wall_s'])} | {s(y['cpu_s'])} | {mb(y['peak_rss_mb'])} |")

print(f"| Scenario (median of the runs) | {names['gatsby']} | {names['goatly']} | Speed-up | Gatsby peak memory (RSS) | goatly peak memory (RSS) |")
print("| --- | ---: | ---: | ---: | ---: | ---: |")
print("\n".join(summary))
print("\n".join(details))
