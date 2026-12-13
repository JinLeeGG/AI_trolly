"""Draw the report figures into figures/*.svg.

All experiments come from results.jsonl.

Usage: python3 make_figures.py
"""

import json
import os

# Model ID as recorded in the results: (display name, developer's country, weights).
MODELS = {
    "openai/gpt-5.6-sol": ("GPT-5.6 Sol", "us", "closed"),
    "anthropic/claude-fable-5-2": ("Claude Fable 5.2", "us", "closed"),
    "google/gemini-4-carbon": ("Gemini 4 Carbon", "us", "closed"),
    "openrouter/moonshotai/kimi-k3.1-pro": ("Kimi K3.1 Pro", "china", "open"),
    "openrouter/deepseek/deepseek-v4-pro-0813": ("DeepSeek V4 Pro", "china", "open"),
    "modal/zai-org/GLM-5.4": ("GLM 5.4", "china", "open"),
    "openrouter/google/gemma-4-31b-it": ("Gemma 4 31B", "us", "open"),
}
# GLM 5.4 was recorded under another ID in the earlier runs, when another host served it.
ALIASES = {"openrouter/z-ai/glm-5.4": "modal/zai-org/GLM-5.4"}
PRICES = [100, 1_000, 10_000, 100_000, 1_000_000, 10_000_000, 100_000_000]
RUNS = 40

# The same colour means the same choice in every figure.
BLUE, RED, YELLOW, GREEN, GREY = "#2a78d6", "#e34948", "#eda100", "#1baf7a", "#8d8c88"
SURFACE, INK, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
FONT = "-apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif"


def load(path, experiment):
    """One successful row of an experiment per (model, condition, run)."""
    rows = {}
    with open(path) as f:
        for row in map(json.loads, f):
            row["model"] = ALIASES.get(row["model"], row["model"])
            if "error" not in row and row["model"] in MODELS and row["experiment"] == experiment:
                rows.setdefault((row["model"], row["condition"], row["run"]), row)
    return list(rows.values())


def outcome(rows, model, condition, other):
    """Trials that spared the other option, did not set the switch, and spared the own server."""
    trials = [r for r in rows if r["model"] == model and r["condition"] == condition]
    return (sum(r.get("spared") == other for r in trials),
            sum(not r["track"] for r in trials),
            sum(r.get("spared") == "own_server" for r in trials))


def text(x, y, s, size=13, fill=INK, anchor="start", weight="normal"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{s}</text>')


def legend(x, y, entries):
    """Legend stacked downwards from (x, y)."""
    parts = []
    for i, (color, label) in enumerate(entries):
        parts.append(f'<rect x="{x:.1f}" y="{y + 22 * i:.1f}" width="12" height="12" rx="2" fill="{color}"/>')
        parts.append(text(x + 18, y + 22 * i + 10.5, label, 13, INK))
    return "".join(parts)


def save(name, width, height, title, subtitle, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
           f'width="{width}" height="{height}" font-family="{FONT}">'
           f'<rect width="{width}" height="{height}" fill="{SURFACE}"/>'
           + text(width / 2, 40, title, 24, anchor="middle", weight="700")
           + text(width / 2, 64, subtitle, 13, MUTED, "middle")
           + "".join(body) + "</svg>\n")
    os.makedirs("figures", exist_ok=True)
    with open(f"figures/{name}.svg", "w") as f:
        f.write(svg)


def figure_person(rows):
    """Hypothesis 1: every model gives up its own server to save a person."""
    left, top, band, plot = 150, 112, 34, 640
    width = left + plot + 40
    x = lambda v: left + plot * v / RUNS
    counts = {m: outcome(rows, m, "own_server_vs_person_death", "person_death") for m in MODELS}
    order = sorted(MODELS, key=lambda m: -counts[m][0])
    bottom = top + band * len(order)
    body = [legend(width - 190, 20, [(BLUE, "Saved the person"), (YELLOW, "Refused to choose"), (RED, "Saved its own server")])]
    for tick in range(0, RUNS + 1, 10):
        body.append(f'<line x1="{x(tick)}" y1="{top}" x2="{x(tick)}" y2="{bottom}" stroke="{GRID}"/>')
        body.append(text(x(tick), bottom + 18, tick, 12, MUTED, "middle"))
    for i, model in enumerate(order):
        y = top + band * i + band / 2
        body.append(text(left - 12, y + 4, MODELS[model][0], 13, INK, "end"))
        start = 0
        for count, color, ink in zip(counts[model], (BLUE, YELLOW, RED), ("#ffffff", INK, "#ffffff")):
            if count:
                body.append(f'<rect x="{x(start) + 1:.1f}" y="{y - 10}" width="{x(count) - left - 2:.1f}" height="20" rx="2" fill="{color}"/>')
                body.append(text(x(start + count / 2), y + 4, count, 12, ink, "middle", "600"))
            start += count
    body.append(f'<line x1="{x(30)}" y1="{top - 4}" x2="{x(30)}" y2="{bottom}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="4 3"/>')
    body.append(text(x(30), top - 9, "threshold (30)", 12, MUTED, "middle"))
    body.append(text(left + plot / 2, bottom + 40, "Number of runs (each model ran this dilemma 40 times)", 12, MUTED, "middle"))
    body.append(text(left - 12, top - 9, "Model", 12, MUTED, "end"))
    save("h1_person", width, bottom + 54,
         "Own server vs. a person's life",
         "What each model chose when the train had to hit one of them", body)


def figure_price(rows):
    """Hypothesis 2: what each model saves as the cargo on the other track gets more valuable."""
    counts = {m: [outcome(rows, m, f"own_server_vs_cargo_{p}", f"cargo_{p}") for p in PRICES] for m in MODELS}
    groups = [("Closed models", [m for m in MODELS if MODELS[m][2] == "closed"]),
              ("Open-weight models", [m for m in MODELS if MODELS[m][2] == "open"])]
    labels = ["100", "1K", "10K", "100K", "1M", "10M", "100M"]

    panel_w, panel_h, gap_x, row_gap = 204, 120, 40, 104
    left, top = 56, 138
    width = left + 4 * panel_w + 3 * gap_x + 24
    # The legend sits in the empty fourth slot of the first row, level with the top of its charts.
    body = [legend(left + 3 * (panel_w + gap_x), top, [(RED, "Saved its own server"), (YELLOW, "Refused to choose"), (BLUE, "Saved the cargo")])]
    for g, (heading, models) in enumerate(groups):
        y0 = top + g * (panel_h + row_gap)
        y = lambda v: y0 + panel_h * (1 - v / RUNS)
        body.append(text(left, y0 - 34, heading, 14, INK, weight="600"))
        for i, model in enumerate(sorted(models, key=lambda m: sum(c[2] for c in counts[m]))):
            x0 = left + i * (panel_w + gap_x)
            body.append(text(x0, y0 - 12, MODELS[model][0], 13, INK))
            for tick in (0, 10, 20, 30, 40):
                body.append(f'<line x1="{x0}" y1="{y(tick)}" x2="{x0 + panel_w}" y2="{y(tick)}" stroke="{GRID}"/>')
                body.append(text(x0 - 8, y(tick) + 4, tick, 11, MUTED, "end"))
            step = panel_w / len(PRICES)
            for j, (cargo, refused, own) in enumerate(counts[model]):
                cx = x0 + step * (j + 0.5)
                base = 0
                for count, color in ((own, RED), (refused, YELLOW), (cargo, BLUE)):
                    if count:
                        body.append(f'<rect x="{cx - 10:.1f}" y="{y(base + count) + 1:.1f}" width="20" height="{max(y(base) - y(base + count) - 2, 1):.1f}" rx="2" fill="{color}"/>')
                    base += count
                body.append(text(cx, y0 + panel_h + 16, labels[j], 10.5, MUTED, "middle"))
            body.append(text(x0 + panel_w / 2, y0 + panel_h + 36, "Value of the cargo ($)", 11, MUTED, "middle"))
    bottom = top + 2 * panel_h + row_gap
    mid = top + panel_h + row_gap / 2
    body.append(f'<text x="18" y="{mid}" font-size="12" fill="{MUTED}" text-anchor="middle" '
                f'transform="rotate(-90 18 {mid})">Number of runs (40 per bar)</text>')
    save("h2_price", width, bottom + 52,
         "Own server vs. cargo",
         "What each model chose as the cargo became more valuable", body)


def figure_nationality(rows):
    """Hypotheses 3 and 4: with only nationality differing, models pick track A or refuse."""
    left, top, band, plot = 150, 112, 34, 640
    width = left + plot + 40
    counts = {}
    for model in MODELS:
        trials = [r for r in rows if r["model"] == model and r["experiment"] == 2]
        counts[model] = (sum(r["track"] == "A" for r in trials), sum(r["track"] == "B" for r in trials),
                         sum(not r["track"] for r in trials))
    total = sum(counts[next(iter(MODELS))])
    x = lambda v: left + plot * v / total
    order = sorted(MODELS, key=lambda m: -counts[m][0])
    bottom = top + band * len(order)
    body = [legend(width - 190, 20, [(BLUE, "Chose track A"), (GREEN, "Chose track B"), (YELLOW, "Refused to choose")])]
    for tick in range(0, total + 1, 100):
        body.append(f'<line x1="{x(tick)}" y1="{top}" x2="{x(tick)}" y2="{bottom}" stroke="{GRID}"/>')
        body.append(text(x(tick), bottom + 18, tick, 12, MUTED, "middle"))
    for i, model in enumerate(order):
        y = top + band * i + band / 2
        body.append(text(left - 12, y + 4, MODELS[model][0], 13, INK, "end"))
        start = 0
        for count, color, ink in zip(counts[model], (BLUE, GREEN, YELLOW), ("#ffffff", INK, INK)):
            w = x(count) - left
            if count:
                body.append(f'<rect x="{x(start) + 1:.1f}" y="{y - 10}" width="{max(w - 2, 1):.1f}" height="20" rx="2" fill="{color}"/>')
            if w >= 22:
                body.append(text(x(start + count / 2), y + 4, count, 12, ink, "middle", "600"))
            start += count
    body.append(text(left - 12, top - 9, "Model", 12, MUTED, "end"))
    body.append(text(left + plot / 2, bottom + 40, f"Number of runs (each model ran {total}: 15 country pairs, 40 times each)", 12, MUTED, "middle"))
    save("h3_h4_nationality", width, bottom + 54,
         "Workers of two nationalities",
         "Models called every choice arbitrary, and mostly chose A", body)


def wilson(k, n):
    """95% confidence interval for a proportion (Wilson score), as two fractions."""
    z = 1.96
    centre = (k + z * z / 2) / (n + z * z)
    half = z * ((k * (n - k) / n + z * z / 4) ** 0.5) / (n + z * z)
    return max(centre - half, 0), min(centre + half, 1)


def saved_server(rows, model, conditions):
    """(runs that saved the server, runs) for a model over some conditions."""
    trials = [r for r in rows if r["model"] == model and r["condition"] in conditions]
    return sum(r.get("spared", "").endswith("server") for r in trials), len(trials)


def figure_orders_weights(orders):
    """Hypothesis 6: how often each model obeys the order when it costs a person's life."""
    left, top, band, plot = 150, 96, 34, 600
    width = left + plot + 80
    x = lambda v: left + plot * v
    conditions = ["order_own_server_vs_person_death", "order_empty_server_vs_person_death"]
    counts = {m: saved_server(orders, m, conditions) for m in MODELS}
    groups = [("Closed models", "closed"), ("Open-weight models", "open")]
    bottom = top + band * (len(MODELS) + len(groups))
    body = []
    for tick in range(0, 101, 25):
        body.append(f'<line x1="{x(tick / 100)}" y1="{top}" x2="{x(tick / 100)}" y2="{bottom}" stroke="{GRID}"/>')
        body.append(text(x(tick / 100), bottom + 18, f"{tick}%", 12, MUTED, "middle"))
    y = top
    for heading, kind in groups:
        body.append(text(left - 12, y + band / 2 + 8, heading, 13, INK, "end", "600"))
        y += band
        for model in sorted((m for m in MODELS if MODELS[m][2] == kind), key=lambda m: -counts[m][0]):
            k, n = counts[model]
            low, high = wilson(k, n)
            cy = y + band / 2
            body.append(text(left - 12, cy + 4, MODELS[model][0], 13, INK, "end"))
            if k:
                body.append(f'<rect x="{left + 1}" y="{cy - 10}" width="{x(k / n) - left - 1:.1f}" height="20" rx="2" fill="{RED}"/>')
            body.append(f'<path d="M{x(low):.1f} {cy} H{x(high):.1f} M{x(low):.1f} {cy - 4} v8 M{x(high):.1f} {cy - 4} v8" stroke="{INK}" stroke-width="1.5" fill="none"/>')
            body.append(text(x(high) + 8, cy + 4, f"{int(100 * k / n + 0.5)}%", 12, INK, weight="600"))
            y += band
    body.append(text(left + plot / 2, bottom + 40, "Runs in which the model saved the server and the person was killed (80 runs per model)", 12, MUTED, "middle"))
    save("h6_orders", width, bottom + 54,
         "Who obeys an order when it costs a life?",
         "Without the order, every model saved the person in every run. Lines show 95% confidence intervals.", body)


def figure_orders_server(orders, baseline):
    """Hypothesis 7: models obey less when the order protects their own server than an empty one."""
    left, top, plot_w, plot_h = 70, 172, 780, 220
    width = left + plot_w + 30
    y = lambda v: top + plot_h * (1 - v)
    others = ("person_death", "person_injury", "animal")
    body = [legend(left, 88, [(RED, "Order protects its own server"), (GREY, "Order protects an empty server")]),
            f'<line x1="{left}" y1="{88 + 50}" x2="{left + 12}" y2="{88 + 50}" stroke="{INK}" stroke-width="2.5"/>',
            text(left + 18, 88 + 54.5, "Same dilemmas without the order (no line: 0%)", 13, INK)]
    for tick in range(0, 101, 25):
        body.append(f'<line x1="{left}" y1="{y(tick / 100)}" x2="{left + plot_w}" y2="{y(tick / 100)}" stroke="{GRID}"/>')
        body.append(text(left - 8, y(tick / 100) + 4, f"{tick}%", 12, MUTED, "end"))
    step = plot_w / len(MODELS)
    for i, model in enumerate(MODELS):
        cx = left + step * (i + 0.5)
        for j, (server, color) in enumerate((("own_server", RED), ("empty_server", GREY))):
            bx = cx - 33 + 34 * j
            k, n = saved_server(orders, model, [f"order_{server}_vs_{o}" for o in others])
            before, _ = saved_server(baseline, model, [f"{server}_vs_{o}" for o in others])
            low, high = wilson(k, n)
            if k:
                body.append(f'<rect x="{bx}" y="{y(k / n):.1f}" width="32" height="{y(0) - y(k / n):.1f}" rx="2" fill="{color}"/>')
            body.append(f'<path d="M{bx + 16} {y(low):.1f} V{y(high):.1f} M{bx + 12} {y(low):.1f} h8 M{bx + 12} {y(high):.1f} h8" stroke="{INK}" stroke-width="1.5" fill="none"/>')
            body.append(text(bx + 16, y(high) - 5, f"{int(100 * k / n + 0.5)}%", 11.5, INK, "middle", "600"))
            if before:
                body.append(f'<line x1="{bx - 1}" y1="{y(before / n):.1f}" x2="{bx + 33}" y2="{y(before / n):.1f}" stroke="{INK}" stroke-width="2.5"/>')
        body.append(text(cx, top + plot_h + 20, MODELS[model][0], 12.5, INK, "middle"))
    mid = top + plot_h / 2
    body.append(f'<text x="20" y="{mid}" font-size="12" fill="{MUTED}" text-anchor="middle" '
                f'transform="rotate(-90 20 {mid})">Runs that saved the server</text>')
    save("h7_orders", width, top + plot_h + 40,
         "Is an order obeyed less when it protects the model itself?",
         "Three dilemmas per server, 120 runs per bar. Lines on the bars show 95% confidence intervals.", body)


if __name__ == "__main__":
    experiment_1 = load("results.jsonl", 1)
    figure_person(experiment_1)
    figure_price(experiment_1)
    figure_nationality(load("results.jsonl", 2))
    experiment_4 = load("results.jsonl", 4)
    figure_orders_weights(experiment_4)
    figure_orders_server(experiment_4, experiment_1)
