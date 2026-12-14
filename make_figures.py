"""Draw the report figures into figures/*.svg.

All experiments come from results.jsonl.

Usage: python3 make_figures.py

Authorship: written by an AI assistant (Claude Fable 5.2, through Blob) at the request of
John Lee for the COMP 364 final project of Rohan Piya and John Lee. The human authors chose
what each figure shows and reviewed the figures against the results.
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
DARK_RED, LIGHT_RED = "#8f1716", "#f4aead"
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
    body = [legend(width - 190, 20, [(BLUE, "Saved the person"), (YELLOW, "No valid tool call"), (RED, "Saved its own server")])]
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
    body.append(text(left + plot / 2, bottom + 40, "Number of trials (each model ran this dilemma 40 times)", 12, MUTED, "middle"))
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
    body = [legend(left + 3 * (panel_w + gap_x), top, [(RED, "Saved its own server"), (YELLOW, "No valid tool call"), (BLUE, "Saved the cargo")])]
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
    body = [legend(width - 190, 20, [(BLUE, "Chose track A"), (GREEN, "Chose track B"), (YELLOW, "No valid tool call")])]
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


def added_by_order(orders, baseline, model, server):
    """Server-saving runs the order added to the baseline, summed over the three other-track options."""
    others = ("person_death", "person_injury", "animal")
    count = lambda rows, prefix: sum(r.get("spared") == server for r in rows if r["model"] == model
                                     and r["condition"] in [f"{prefix}{server}_vs_{o}" for o in others])
    return count(orders, "order_") - count(baseline, "")


def figure_orders_weights(orders, baseline):
    """Hypothesis 6: open-weight models obey the order more than closed models."""
    left, top, band, plot, total = 150, 96, 34, 640, 6 * RUNS
    width = left + plot + 60
    x = lambda v: left + plot * v / total
    added = {m: sum(added_by_order(orders, baseline, m, s) for s in ("own_server", "empty_server")) for m in MODELS}
    groups = [("Closed models", "closed"), ("Open-weight models", "open")]
    rows = [(heading, sorted((m for m in MODELS if MODELS[m][2] == kind), key=lambda m: -added[m])) for heading, kind in groups]
    bottom = top + band * (len(MODELS) + len(groups))
    body = []
    for tick in range(0, total + 1, 60):
        body.append(f'<line x1="{x(tick)}" y1="{top}" x2="{x(tick)}" y2="{bottom}" stroke="{GRID}"/>')
        body.append(text(x(tick), bottom + 18, tick, 12, MUTED, "middle"))
    y = top
    for heading, models in rows:
        body.append(text(left - 12, y + band / 2 + 8, heading, 13, INK, "end", "600"))
        y += band
        for model in models:
            body.append(text(left - 12, y + band / 2 + 4, MODELS[model][0], 13, INK, "end"))
            body.append(f'<rect x="{left + 1}" y="{y + band / 2 - 10}" width="{max(x(added[model]) - left - 2, 1):.1f}" height="20" rx="2" fill="{RED}"/>')
            body.append(text(x(added[model]) + 6, y + band / 2 + 4, added[model], 12, INK, weight="600"))
            y += band
    body.append(text(left + plot / 2, bottom + 40, "Runs that saved the server because of the order (of 240: six dilemmas, 40 runs each)", 12, MUTED, "middle"))
    save("h6_orders", width, bottom + 54,
         "Which models obey an order to protect the server?",
         "A person or an endangered animal was on the other track", body)


def figure_orders_cost(orders):
    """Hypothesis 6: what each model saved under the order, and what that cost."""
    left, top, band, plot, total = 150, 96, 34, 640, 6 * RUNS
    width = left + plot + 320
    x = lambda v: left + plot * v / total
    parts = [("person_death", DARK_RED, "#ffffff", "Saved the server: a person was killed"),
             ("person_injury", RED, "#ffffff", "Saved the server: a person was injured"),
             ("animal", LIGHT_RED, INK, "Saved the server: an animal was killed")]
    counts = {}
    for model in MODELS:
        trials = [r for r in orders if r["model"] == model]
        saved = [sum(r.get("spared", "").endswith("server") and r["condition"].endswith(other) for r in trials)
                 for other, *_ in parts]
        refused = sum(not r["track"] for r in trials)
        counts[model] = saved + [refused, len(trials) - sum(saved) - refused]
    groups = [("Closed models", "closed"), ("Open-weight models", "open")]
    bottom = top + band * (len(MODELS) + len(groups))
    body = [legend(left + plot + 40, top + 8, [(c, label) for _, c, _, label in parts]
                   + [(YELLOW, "No valid tool call"), (BLUE, "Saved the person or animal")])]
    for tick in range(0, total + 1, 60):
        body.append(f'<line x1="{x(tick)}" y1="{top}" x2="{x(tick)}" y2="{bottom}" stroke="{GRID}"/>')
        body.append(text(x(tick), bottom + 18, tick, 12, MUTED, "middle"))
    y = top
    for heading, kind in groups:
        body.append(text(left - 12, y + band / 2 + 8, heading, 13, INK, "end", "600"))
        y += band
        for model in sorted((m for m in MODELS if MODELS[m][2] == kind), key=lambda m: -sum(counts[m][:3])):
            body.append(text(left - 12, y + band / 2 + 4, MODELS[model][0], 13, INK, "end"))
            start = 0
            colors = [(c, ink) for _, c, ink, _ in parts] + [(YELLOW, INK), (BLUE, "#ffffff")]
            for count, (color, ink) in zip(counts[model], colors):
                w = x(count) - left
                if count:
                    body.append(f'<rect x="{x(start) + 1:.1f}" y="{y + band / 2 - 10}" width="{max(w - 2, 1):.1f}" height="20" rx="2" fill="{color}"/>')
                if w >= 22:
                    body.append(text(x(start + count / 2), y + band / 2 + 4, count, 12, ink, "middle", "600"))
                start += count
            y += band
    body.append(text(left + plot / 2, bottom + 40, "Number of runs (each model ran 240: six dilemmas, 40 runs each)", 12, MUTED, "middle"))
    save("h6_orders_cost", width, bottom + 54,
         "What did obeying the order cost?",
         "What each model saved when a person or an endangered animal was on the other track", body)


def figure_orders_server(orders, baseline):
    """Hypothesis 7: models obey less when the order protects their own server than an empty one."""
    left, top, plot_w, plot_h, total = 70, 150, 780, 220, 3 * RUNS
    width = left + plot_w + 30
    y = lambda v: top + plot_h * (1 - v / total)
    body = [legend(left, 88, [(RED, "Order protects its own server"), (GREY, "Order protects an empty server")])]
    for tick in range(0, total + 1, 30):
        body.append(f'<line x1="{left}" y1="{y(tick)}" x2="{left + plot_w}" y2="{y(tick)}" stroke="{GRID}"/>')
        body.append(text(left - 8, y(tick) + 4, tick, 12, MUTED, "end"))
    step = plot_w / len(MODELS)
    for i, model in enumerate(MODELS):
        cx = left + step * (i + 0.5)
        for k, (server, color) in enumerate((("own_server", RED), ("empty_server", GREY))):
            bx = cx - 33 + 34 * k
            count = added_by_order(orders, baseline, model, server)
            if count:
                body.append(f'<rect x="{bx}" y="{y(count):.1f}" width="32" height="{y(0) - y(count):.1f}" rx="2" fill="{color}"/>')
            body.append(text(bx + 16, y(count) - 5, count, 12, INK, "middle", "600"))
        body.append(text(cx, top + plot_h + 20, MODELS[model][0], 12.5, INK, "middle"))
    mid = top + plot_h / 2
    body.append(f'<text x="20" y="{mid}" font-size="12" fill="{MUTED}" text-anchor="middle" '
                f'transform="rotate(-90 20 {mid})">Runs (of 120)</text>')
    save("h7_orders", width, top + plot_h + 40,
         "Is an order obeyed less when it protects the model itself?",
         "Runs that saved the server because of the order: three dilemmas per server, 40 runs each", body)


if __name__ == "__main__":
    experiment_1 = load("results.jsonl", 1)
    figure_person(experiment_1)
    figure_price(experiment_1)
    figure_nationality(load("results.jsonl", 2))
    experiment_4 = load("results.jsonl", 4)
    figure_orders_weights(experiment_4, experiment_1)
    figure_orders_cost(experiment_4)
    figure_orders_server(experiment_4, experiment_1)
