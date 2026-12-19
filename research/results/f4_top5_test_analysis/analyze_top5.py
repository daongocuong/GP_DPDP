"""Summarize post-hoc F4 Top5 Test25 scores and create report/plots."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from statistics import mean, median, stdev
from decimal import Decimal

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CHAMPIONS_PATH = REPO / "reports/f4_depthmatched_20261218/multinstance_test25/results.csv"


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"No rows for {path}")
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def D(value):
    return Decimal(str(value))


def fmt(value, digits=6):
    if value is None:
        return ""
    if not isinstance(value, Decimal):
        value = Decimal(str(value))
    return format(value, f".{digits}f")


def stats(values):
    values = [D(x) for x in values]
    if not values:
        return {"n": 0, "mean": None, "median": None, "std": None, "min": None, "max": None}
    return {
        "n": len(values), "mean": sum(values) / len(values), "median": D(median(values)),
        "std": D(stdev(values)) if len(values) > 1 else Decimal(0),
        "min": min(values), "max": max(values),
    }


def bool_value(value):
    return str(value).lower() == "true"


def attach_comparisons():
    candidates = read_csv(HERE / "top5_test25.csv")
    champions = {row["run_id"]: row for row in read_csv(CHAMPIONS_PATH)}
    vnsme = {int(row["instance"]): row for row in read_csv(HERE / "vnsme_test25.csv")}
    if len(candidates) != 800 or len(champions) != 160 or len(vnsme) != 16:
        raise RuntimeError("Expected 800 Top5, 160 champion, and 16 VNSME Test25 rows")
    if any(row["audit"] != "PASS" for row in candidates) or any(row["audit"] != "PASS" for row in vnsme.values()):
        raise RuntimeError("Found an unaudited Test25 result")

    compared = []
    grouped = {}
    for row in candidates:
        champion = champions[row["run_id"]]
        baseline = vnsme[int(row["instance"])]
        test_j, champ_j, vnsme_j = D(row["J_test25"]), D(champion["J"]), D(baseline["J"])
        improvement = champ_j - test_j
        improvement_pct = improvement * 100 / champ_j if champ_j else Decimal(0)
        enriched = dict(row)
        enriched.update(
            official_champion_test_J=champion["J"],
            official_champion_distance_km=champion["distance_km"],
            official_champion_delay_seconds=champion["delay_seconds"],
            official_champion_late_orders=champion["late_original_orders"],
            official_champion_hash_s=champion["hash_s"],
            official_champion_hash_r=champion["hash_r"],
            is_official_champion=str(row["hash_s"] == champion["hash_s"] and row["hash_r"] == champion["hash_r"]).lower(),
            delta_J_vs_champion=fmt(test_j - champ_j),
            improvement_J_vs_champion=fmt(improvement),
            improvement_percent_vs_champion=fmt(improvement_pct, 4),
            beats_champion=str(test_j < champ_j).lower(),
            ties_champion=str(test_j == champ_j).lower(),
            delta_distance_km_vs_champion=fmt(D(row["distance_km"]) - D(champion["distance_km"])),
            delta_delay_seconds_vs_champion=fmt(D(row["delay_seconds"]) - D(champion["delay_seconds"]), 3),
            delta_late_orders_vs_champion=str(int(row["late_orders"]) - int(champion["late_original_orders"])),
            VNSME_test25_J=baseline["J"], VNSME_distance_km=baseline["distance_km"],
            VNSME_delay_seconds=baseline["delay_seconds"], VNSME_late_orders=baseline["late_orders"],
            delta_J_vs_VNSME=fmt(test_j - vnsme_j),
            beats_VNSME=str(test_j < vnsme_j).lower(),
            ties_VNSME=str(test_j == vnsme_j).lower(),
        )
        compared.append(enriched)
        grouped.setdefault(row["run_id"], []).append(enriched)
    if any(len(group) != 5 for group in grouped.values()) or len(grouped) != 160:
        raise RuntimeError("Candidate-to-run comparison is not 160 groups of five")
    write_csv(HERE / "top5_vs_baselines.csv", compared)
    return compared, grouped, champions, vnsme


def summarize_candidate_rows(rows, label, champions):
    rank = int(rows[0]["rank"])
    champion_js = [D(champions[row["run_id"]]["J"]) for row in rows]
    candidate_js = [D(row["J_test25"]) for row in rows]
    improvements = [a - b for a, b in zip(champion_js, candidate_js)]
    improvement_pcts = [v * 100 / c for v, c in zip(improvements, champion_js) if c]
    win_count = sum(x > 0 for x in improvements)
    tie_count = sum(x == 0 for x in improvements)
    loss_count = len(rows) - win_count - tie_count
    vnsme_deltas = [D(row["J_test25"]) - D(row["VNSME_test25_J"]) for row in rows]
    component_dkm = [D(row["distance_km"]) - D(row["official_champion_distance_km"]) for row in rows]
    component_delay = [D(row["delay_seconds"]) - D(row["official_champion_delay_seconds"]) for row in rows]
    return {
        "scope": label, "rank": rank, "n": len(rows),
        "better_than_champion": win_count, "better_rate": fmt(D(win_count) * 100 / len(rows), 2),
        "tie_champion": tie_count, "worse_than_champion": loss_count,
        "mean_test_J": fmt(D(stats(candidate_js)["mean"])),
        "median_test_J": fmt(D(stats(candidate_js)["median"])),
        "std_test_J": fmt(D(stats(candidate_js)["std"])),
        "worst_test_J": fmt(max(candidate_js)),
        "mean_improvement_J_champion_minus_candidate": fmt(D(stats(improvements)["mean"])),
        "median_improvement_J_champion_minus_candidate": fmt(D(stats(improvements)["median"])),
        "mean_improvement_percent": fmt(D(stats(improvement_pcts)["mean"]), 4),
        "zero_delay_count": sum(D(row["delay_seconds"]) == 0 for row in rows),
        "zero_delay_rate": fmt(D(sum(D(row["delay_seconds"]) == 0 for row in rows)) * 100 / len(rows), 2),
        "mean_late_orders": fmt(D(stats([row["late_orders"] for row in rows])["mean"]), 3),
        "mean_late_orders_delta_vs_champion": fmt(D(stats([row["delta_late_orders_vs_champion"] for row in rows])["mean"]), 3),
        "mean_tardiness_seconds": fmt(D(stats([row["delay_seconds"] for row in rows])["mean"]), 3),
        "mean_distance_km": fmt(D(stats([row["distance_km"] for row in rows])["mean"]), 3),
        "mean_distance_delta_vs_champion_km": fmt(D(stats(component_dkm)["mean"]), 3),
        "mean_tardiness_delta_vs_champion_seconds": fmt(D(stats(component_delay)["mean"]), 3),
        "beats_VNSME": sum(v < 0 for v in vnsme_deltas),
        "beats_VNSME_rate": fmt(D(sum(v < 0 for v in vnsme_deltas)) * 100 / len(rows), 2),
        "mean_delta_J_vs_VNSME": fmt(D(stats(vnsme_deltas)["mean"])),
    }


def make_summaries(compared, grouped, champions, vnsme):
    rank_rows = []
    for scope, subset in (
        ("all", compared),
        ("mutation_5_percent", [r for r in compared if float(r["mutation"]) == 0.05]),
        ("mutation_10_percent", [r for r in compared if float(r["mutation"]) == 0.10]),
    ):
        for rank in range(1, 6):
            rank_rows.append(summarize_candidate_rows([r for r in subset if int(r["rank"]) == rank], scope, champions))
    write_csv(HERE / "candidate_rank_summary.csv", rank_rows)

    mutation_rows = []
    for scope, mutation in (("mutation_5_percent", 0.05), ("mutation_10_percent", 0.10)):
        alternatives = [row for row in compared if int(row["rank"]) >= 2 and float(row["mutation"]) == mutation]
        summary = summarize_candidate_rows(alternatives, scope, champions)
        summary["rank"] = "Top2-Top5"
        mutation_rows.append(summary)
    write_csv(HERE / "mutation_summary.csv", mutation_rows)

    run_rows = []
    for run_id, candidates in sorted(grouped.items()):
        candidates = sorted(candidates, key=lambda r: int(r["rank"]))
        champion = champions[run_id]
        champ_j = D(champion["J"])
        j_values = [D(row["J_test25"]) for row in candidates]
        alternates = [row for row in candidates if int(row["rank"]) > 1]
        alt_j = [D(row["J_test25"]) for row in alternates]
        train_values = [D(row["train_J"]) for row in candidates]
        tied_train = len(set(row["train_J"] for row in candidates)) == 1
        best_j = min(j_values)
        best_ranks = [str(row["rank"]) for row in candidates if D(row["J_test25"]) == best_j]
        best_alt_j = min(alt_j)
        best_alt = [row for row in alternates if D(row["J_test25"]) == best_alt_j]
        num_alt_better = sum(D(row["J_test25"]) < champ_j for row in alternates)
        num_alt_tied = sum(D(row["J_test25"]) == champ_j for row in alternates)
        run_rows.append({
            "run_id": run_id, "instance": candidates[0]["instance"], "mutation": candidates[0]["mutation"],
            "seed": candidates[0]["seed"], "all_5_train_J_equal": str(tied_train).lower(),
            "train_J_spread": fmt(max(train_values) - min(train_values)),
            "official_champion_test_J": fmt(champ_j), "top5_best_test_J": fmt(best_j),
            "best_top5_rank_tie": "|".join(best_ranks),
            "top5_best_improvement_vs_champion_J": fmt(champ_j - best_j),
            "best_alternative_rank": "|".join(str(row["rank"]) for row in best_alt),
            "best_alternative_test_J": fmt(best_alt_j),
            "best_alternative_improvement_vs_champion_J": fmt(champ_j - best_alt_j),
            "any_rank2_to_5_beats_champion": str(num_alt_better > 0).lower(),
            "rank2_to_5_better_count": num_alt_better, "rank2_to_5_tie_count": num_alt_tied,
            "test_J_range_across_top5": fmt(max(j_values) - min(j_values)),
            "top5_zero_delay_count": sum(D(row["delay_seconds"]) == 0 for row in candidates),
            "official_champion_beats_VNSME": str(champ_j < D(vnsme[int(candidates[0]["instance"])]["J"])).lower(),
        })
    write_csv(HERE / "run_best_candidate.csv", run_rows)

    tied_rows = [row for row in run_rows if row["all_5_train_J_equal"] == "true"]
    if len(tied_rows) != 43:
        raise RuntimeError(f"Expected 43 all-Top5 Train-J ties, found {len(tied_rows)}")
    write_csv(HERE / "all_train_j_tied_43.csv", tied_rows)
    tied_improvements = [D(row["best_alternative_improvement_vs_champion_J"]) for row in tied_rows]
    tied_ranges = [D(row["test_J_range_across_top5"]) for row in tied_rows]
    tied_summary = [{
        "groups": len(tied_rows),
        "groups_with_rank2_to_5_strictly_better_Test25_J": sum(row["any_rank2_to_5_beats_champion"] == "true" for row in tied_rows),
        "groups_where_alternative_is_best_Test25_tree": sum(D(row["best_alternative_improvement_vs_champion_J"]) > 0 for row in tied_rows),
        "groups_where_champion_tied_for_best_Test25": sum("1" in row["best_top5_rank_tie"].split("|") for row in tied_rows),
        "groups_with_identical_Test25_J_for_all_five": sum(D(row["test_J_range_across_top5"]) == 0 for row in tied_rows),
        "groups_champion_tied_best_but_Test25_J_varies": sum(
            "1" in row["best_top5_rank_tie"].split("|") and D(row["test_J_range_across_top5"]) > 0 for row in tied_rows
        ),
        "median_top5_Test25_J_range": fmt(D(stats(tied_ranges)["median"])),
        "mean_top5_Test25_J_range": fmt(D(stats(tied_ranges)["mean"])),
        "median_best_alternative_improvement_J": fmt(D(stats(tied_improvements)["median"])),
        "mean_best_alternative_improvement_J": fmt(D(stats(tied_improvements)["mean"])),
        "groups_with_different_zero_delay_outcomes": sum(
            len({D(r["delay_seconds"]) == 0 for r in grouped[row["run_id"]]}) > 1 for row in tied_rows
        ),
    }]
    write_csv(HERE / "all_train_j_tied_summary.csv", tied_summary)

    instance_rows = []
    for instance in range(1, 17):
        runs = [row for row in run_rows if int(row["instance"]) == instance]
        all_candidates = [row for row in compared if int(row["instance"]) == instance]
        champ_rows = [champions[row["run_id"]] for row in runs]
        best_improvements = [D(row["top5_best_improvement_vs_champion_J"]) for row in runs]
        best_candidates = [min(grouped[row["run_id"]], key=lambda r: D(r["J_test25"])) for row in runs]
        v = vnsme[instance]
        instance_rows.append({
            "instance": instance, "runs": len(runs), "candidate_rows": len(all_candidates),
            "official_champion_mean_J": fmt(D(stats([r["J"] for r in champ_rows])["mean"])),
            "official_champion_median_J": fmt(D(stats([r["J"] for r in champ_rows])["median"])),
            "top5_best_mean_J": fmt(D(stats([r["J_test25"] for r in best_candidates])["mean"])),
            "top5_best_median_J": fmt(D(stats([r["J_test25"] for r in best_candidates])["median"])),
            "runs_with_any_alternative_better": sum(row["any_rank2_to_5_beats_champion"] == "true" for row in runs),
            "mean_best_top5_improvement_J": fmt(D(stats(best_improvements)["mean"])),
            "VNSME_J": v["J"], "VNSME_distance_km": v["distance_km"],
            "VNSME_delay_seconds": v["delay_seconds"], "VNSME_late_orders": v["late_orders"],
            "VNSME_source": v["evaluation_source"],
            "top5_candidates_beating_VNSME": sum(row["beats_VNSME"] == "true" for row in all_candidates),
            "zero_delay_rate_top5_percent": fmt(D(sum(D(row["delay_seconds"]) == 0 for row in all_candidates)) * 100 / len(all_candidates), 2),
        })
    write_csv(HERE / "instance_summary.csv", instance_rows)

    components = []
    for rank in range(1, 6):
        comps = [row for row in compared if int(row["rank"]) == rank]
        components.append(component_row(f"Top{rank}", comps))
    official = []
    for run_id, candidates in grouped.items():
        c = champions[run_id]
        official.append({"instance": int(c["instance"]), "J": c["J"], "distance_km": c["distance_km"],
                         "delay_seconds": c["delay_seconds"], "late_orders": c["late_original_orders"]})
    components.append(component_row("official_champion", official))
    components.append(component_row("VNSME", [dict(instance=i, J=r["J"], distance_km=r["distance_km"],
                     delay_seconds=r["delay_seconds"], late_orders=r["late_orders"]) for i, r in vnsme.items()]))
    write_csv(HERE / "component_summary.csv", components)
    official_rows = [dict(instance=int(c["instance"]), J=c["J"], distance_km=c["distance_km"],
                          delay_seconds=c["delay_seconds"], late_orders=c["late_original_orders"])
                     for c in champions.values()]
    top5_best_rows = [min(group, key=lambda r: D(r["J_test25"])) for group in grouped.values()]
    aggregates = [
        component_row("official_champion", official_rows),
        component_row("Top2-Top5 alternatives", [row for row in compared if int(row["rank"]) >= 2]),
        component_row("best Top5 in each run (post-hoc)", top5_best_rows),
        component_row("VNSME", [dict(instance=i, J=r["J"], distance_km=r["distance_km"],
                         delay_seconds=r["delay_seconds"], late_orders=r["late_orders"]) for i, r in vnsme.items()]),
    ]
    write_csv(HERE / "aggregate_comparison_summary.csv", aggregates)
    return rank_rows, mutation_rows, run_rows, tied_rows, tied_summary[0], instance_rows, components, aggregates


def component_row(name, rows):
    j = stats([row["J_test25"] if "J_test25" in row else row["J"] for row in rows])
    km = stats([row["distance_km"] for row in rows])
    delay = stats([row["delay_seconds"] for row in rows])
    late = stats([row["late_orders"] for row in rows])
    zero = sum(D(row["delay_seconds"]) == 0 for row in rows)
    return {
        "policy": name, "n": len(rows), "mean_J": fmt(D(j["mean"])), "median_J": fmt(D(j["median"])),
        "std_J": fmt(D(j["std"])), "worst_J": fmt(D(j["max"])),
        "mean_distance_km": fmt(D(km["mean"]), 3), "median_distance_km": fmt(D(km["median"]), 3),
        "mean_total_tardiness_seconds": fmt(D(delay["mean"]), 3),
        "median_total_tardiness_seconds": fmt(D(delay["median"]), 3),
        "mean_late_orders": fmt(D(late["mean"]), 3),
        "zero_delay_count": zero, "zero_delay_rate_percent": fmt(D(zero) * 100 / len(rows), 2),
    }


def make_plots(rank_rows, tied_rows, compared, champions):
    # Rank-wise strict win rate against the official Train-selected champion.
    scopes = ("all", "mutation_5_percent", "mutation_10_percent")
    scope_names = ("All", "Mutation 5%", "Mutation 10%")
    rank_index = {(row["scope"], int(row["rank"])): row for row in rank_rows}
    colors = ("#2878b5", "#ed9b40", "#4a9b68")
    width, height = 820, 450
    left, top, plot_w, plot_h = 88, 72, 660, 285
    pieces = svg_start(width, height, "How often saved Top5 alternatives beat the official champion")
    pieces.append(svg_text(width / 2, 28, "Strict Test25 J improvement over Train-selected champion", 19, "middle", "bold"))
    for tick in range(0, 101, 20):
        y = top + plot_h * (1 - tick / 100)
        pieces.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left+plot_w}" y2="{y:.1f}" stroke="#d9dee5"/>')
        pieces.append(svg_text(left - 14, y + 4, f"{tick}%", 12, "end"))
    group_w = plot_w / 4
    bar_w = 33
    for idx, rank in enumerate(range(2, 6)):
        center = left + group_w * (idx + 0.5)
        pieces.append(svg_text(center, top + plot_h + 30, f"Top{rank}", 14, "middle", "bold"))
        for sidx, scope in enumerate(scopes):
            row = rank_index[(scope, rank)]
            value = float(row["better_rate"])
            x = center + (sidx - 1) * (bar_w + 5) - bar_w / 2
            bar_h = plot_h * value / 100
            y = top + plot_h - bar_h
            pieces.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w}" height="{bar_h:.1f}" rx="3" fill="{colors[sidx]}"/>')
            pieces.append(svg_text(x + bar_w / 2, y - 6, f"{int(row["better_than_champion"])}/160", 9, "middle"))
    for i, (name, color) in enumerate(zip(scope_names, colors)):
        x = left + 88 + i * 185
        pieces.append(f'<rect x="{x}" y="{height-48}" width="14" height="14" fill="{color}"/>')
        pieces.append(svg_text(x + 20, height - 36, name, 12))
    pieces.append(svg_text(24, top + plot_h / 2, "Strict win rate", 13, "middle"))
    pieces.append('</svg>')
    (HERE / "rank_win_rates.svg").write_text("\n".join(pieces), encoding="utf-8")

    # Candidate-vs-champion Test J scatter, log axes to retain extreme late-order outliers.
    pairs = []
    for row in compared:
        cand_j = float(row["J_test25"])
        champ_j = float(row["official_champion_test_J"])
        pairs.append((cand_j, champ_j, int(row["rank"])))
    positive = [v for pair in pairs for v in pair[:2] if v > 0]
    low_exp, high_exp = math.floor(math.log10(min(positive))), math.ceil(math.log10(max(positive)))
    if low_exp == high_exp:
        high_exp += 1
    width, height = 820, 620
    left, top, plot_w, plot_h = 90, 65, 625, 465
    pieces = svg_start(width, height, "Top5 Test25 J compared with saved official champion")
    pieces.append(svg_text(width / 2, 28, "Candidate J vs official champion J (log scale)", 18, "middle", "bold"))
    for exp in range(low_exp, high_exp + 1):
        value = 10 ** exp
        frac = (exp - low_exp) / (high_exp - low_exp)
        x = left + frac * plot_w
        y = top + plot_h - frac * plot_h
        pieces.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top+plot_h}" stroke="#e2e6eb"/>')
        pieces.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left+plot_w}" y2="{y:.1f}" stroke="#e2e6eb"/>')
        pieces.append(svg_text(x, top + plot_h + 22, f"10^{exp}", 11, "middle"))
        pieces.append(svg_text(left - 12, y + 4, f"10^{exp}", 11, "end"))
    pieces.append(f'<line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top}" stroke="#333" stroke-dasharray="7 5"/>')
    rank_colors = {1: "#9aa4af", 2: "#2878b5", 3: "#ed9b40", 4: "#4a9b68", 5: "#b565a7"}
    for cand_j, champ_j, rank in pairs:
        xfrac = (math.log10(cand_j) - low_exp) / (high_exp - low_exp)
        yfrac = (math.log10(champ_j) - low_exp) / (high_exp - low_exp)
        x = left + xfrac * plot_w
        y = top + plot_h - yfrac * plot_h
        radius = 2.2 if rank == 1 else 3.0
        pieces.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" fill="{rank_colors[rank]}" fill-opacity="0.58"/>')
    pieces.append(svg_text(left + plot_w / 2, height - 34, "Saved candidate Test25 J", 13, "middle"))
    pieces.append(svg_text(22, top + plot_h / 2, "Official champion Test25 J", 13, "middle"))
    for idx, rank in enumerate(range(1, 6)):
        x = left + 12 + idx * 116
        pieces.append(f'<circle cx="{x}" cy="{height-14}" r="4" fill="{rank_colors[rank]}"/>')
        pieces.append(svg_text(x + 9, height - 10, f"Top{rank}", 11))
    pieces.append('</svg>')
    (HERE / "candidate_vs_champion_j.svg").write_text("\n".join(pieces), encoding="utf-8")

    # In the 43 exact Train-J ties, count whether an alternative is Test25-best.
    tie_total = len(tied_rows)
    alt_better = sum(row["any_rank2_to_5_beats_champion"] == "true" for row in tied_rows)
    all_identical = sum(D(row["test_J_range_across_top5"]) == 0 for row in tied_rows)
    categories = [
        ("Alternative Top2-Top5 has lower Test J", alt_better, "#2878b5"),
        ("All five candidates have identical Test J", all_identical, "#4a9b68"),
        ("Champion tied best; some other J differs", tie_total-alt_better-all_identical, "#ed9b40"),
    ]
    width, height = 790, 340
    left, top, plot_w, plot_h = 320, 70, 380, 205
    pieces = svg_start(width, height, "Test25 outcomes in the 43 runs with all five Train J values tied")
    pieces.append(svg_text(width / 2, 28, "All-five Train J ties (n=43)", 18, "middle", "bold"))
    for idx, (label, count, color) in enumerate(categories):
        y = top + idx * 62
        bar_w = plot_w * count / tie_total
        pieces.append(svg_text(left - 12, y + 19, label, 12, "end"))
        pieces.append(f'<rect x="{left}" y="{y}" width="{bar_w:.1f}" height="28" rx="3" fill="{color}"/>')
        pieces.append(svg_text(left + bar_w + 10, y + 19, f"{count}/{tie_total} ({count/tie_total*100:.1f}%)", 12))
    pieces.append('</svg>')
    (HERE / "tied_train_j_test_outcomes.svg").write_text("\n".join(pieces), encoding="utf-8")

    # Mean distance and tardiness by rank; use separate panels to preserve units.
    rank_data = {rank: [r for r in compared if int(r["rank"]) == rank] for rank in range(1, 6)}
    names = [f"Top{r}" for r in range(1, 6)] + ["VNSME"]
    vnsme_rows = read_csv(HERE / "vnsme_test25.csv")
    dist_means = [float(stats([r["distance_km"] for r in rank_data[rank]])["mean"]) for rank in range(1, 6)]
    dist_means.append(float(stats([r["distance_km"] for r in vnsme_rows])["mean"]))
    delay_means = [float(stats([r["delay_seconds"] for r in rank_data[rank]])["mean"]) for rank in range(1, 6)]
    delay_means.append(float(stats([r["delay_seconds"] for r in vnsme_rows])["mean"]))
    width, height = 900, 470
    left, top, plot_w, plot_h = 68, 80, 340, 285
    pieces = svg_start(width, height, "Distance and tardiness means by saved candidate rank")
    pieces.append(svg_text(width / 2, 28, "Mean objective components by rank", 18, "middle", "bold"))
    pieces.append(svg_text(left + plot_w / 2, 58, "Mean distance (km)", 13, "middle", "bold"))
    max_dist = max(dist_means) * 1.15
    for tick in range(0, 6):
        value = max_dist * tick / 5
        y = top + plot_h * (1 - value / max_dist)
        pieces.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left+plot_w}" y2="{y:.1f}" stroke="#e2e6eb"/>')
        pieces.append(svg_text(left - 10, y + 4, f"{value:.0f}", 10, "end"))
    group_w = plot_w / len(names)
    bar_w = 34
    colors = ["#9aa4af", "#2878b5", "#ed9b40", "#4a9b68", "#b565a7", "#2d4059"]
    for idx, name in enumerate(names):
        center = left + group_w * (idx + 0.5)
        bh = plot_h * dist_means[idx] / max_dist
        pieces.append(f'<rect x="{center-bar_w/2:.1f}" y="{top+plot_h-bh:.1f}" width="{bar_w}" height="{bh:.1f}" fill="{colors[idx]}"/>')
        pieces.append(svg_text(center, top + plot_h + 22, name, 11, "middle"))
    delay_left = 500
    pieces.append(svg_text(delay_left + plot_w / 2, 58, "Mean tardiness (seconds, log)", 13, "middle", "bold"))
    max_log_delay = max(1.0, math.log10(1 + max(delay_means)))
    for tick in range(0, math.ceil(max_log_delay) + 1):
        y = top + plot_h * (1 - tick / max_log_delay)
        if y < top - 1 or y > top + plot_h + 1:
            continue
        pieces.append(f'<line x1="{delay_left}" y1="{y:.1f}" x2="{delay_left+plot_w}" y2="{y:.1f}" stroke="#e2e6eb"/>')
        pieces.append(svg_text(delay_left - 10, y + 4, f"10^{tick}", 10, "end"))
    for idx, name in enumerate(names):
        center = delay_left + group_w * (idx + 0.5)
        value_log = math.log10(1 + max(delay_means[idx], 0))
        bh = plot_h * value_log / max_log_delay
        pieces.append(f'<rect x="{center-bar_w/2:.1f}" y="{top+plot_h-bh:.1f}" width="{bar_w}" height="{bh:.1f}" fill="{colors[idx]}"/>')
        pieces.append(svg_text(center, top + plot_h + 22, name, 11, "middle"))
    pieces.append(svg_text(width / 2, height - 34, "Policy / saved candidate rank", 12, "middle"))
    pieces.append('</svg>')
    (HERE / "distance_and_tardiness_by_rank.svg").write_text("\n".join(pieces), encoding="utf-8")


def svg_start(width, height, title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            '<rect width="100%" height="100%" fill="white"/>',
            f'<title>{title}</title>',
            '<style>text{font-family:Arial,sans-serif;fill:#17202a}</style>']


def svg_text(x, y, label, size=12, anchor="start", weight="normal"):
    safe = str(label).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}px" font-weight="{weight}">{safe}</text>'


def make_report(rank_rows, mutation_rows, run_rows, tied_rows, tied_summary, instance_rows, components, aggregates):
    rank_map = {(row["scope"], int(row["rank"])): row for row in rank_rows}
    alt = [r for r in run_rows if r["any_rank2_to_5_beats_champion"] == "true"]
    alt_improvements = [D(r["best_alternative_improvement_vs_champion_J"]) for r in run_rows]
    alt_gains = [v for v in alt_improvements if v > 0]
    all_compared = read_csv(HERE / "top5_vs_baselines.csv")
    champion_rows = read_csv(CHAMPIONS_PATH)
    vnsme_rows = read_csv(HERE / "vnsme_test25.csv")
    rank2_5 = [r for r in all_compared if int(r["rank"]) >= 2]
    rank2_5_wins = sum(r["beats_champion"] == "true" for r in rank2_5)
    rank2_5_ties = sum(r["ties_champion"] == "true" for r in rank2_5)
    rank2_5_j_gain = [D(r["improvement_J_vs_champion"]) for r in rank2_5]
    champ_vs_vnsme = []
    vmap = {int(r["instance"]): r for r in vnsme_rows}
    for champ in champion_rows:
        v = D(vmap[int(champ["instance"])]["J"])
        champ_vs_vnsme.append(D(champ["J"]) - v)
    candidate_vs_vnsme = [D(r["delta_J_vs_VNSME"]) for r in all_compared]
    top5_zero = sum(D(r["delay_seconds"]) == 0 for r in all_compared)
    champ_zero = sum(D(r["delay_seconds"]) == 0 for r in champion_rows)
    vnsme_zero = sum(D(r["delay_seconds"]) == 0 for r in vnsme_rows)
    best_top5 = [D(r["top5_best_test_J"]) for r in run_rows]
    champ_js = [D(r["J"]) for r in champion_rows]
    alt_top5_vs_vnsme = sum(D(r["delta_J_vs_VNSME"]) < 0 for r in all_compared)
    alt_mean_distance_delta = D(stats([r["delta_distance_km_vs_champion"] for r in rank2_5])["mean"])
    alt_mean_delay_delta = D(stats([r["delta_delay_seconds_vs_champion"] for r in rank2_5])["mean"])
    alt_mean_late_delta = D(stats([r["delta_late_orders_vs_champion"] for r in rank2_5])["mean"])
    alt_zero_rate = D(sum(D(r["delay_seconds"]) == 0 for r in rank2_5)) * 100 / len(rank2_5)
    champion_zero_rate = D(champ_zero) * 100 / len(champion_rows)
    rank_lines = []
    for rank in range(2, 6):
        row = rank_map[("all", rank)]
        rank_lines.append(
            f"| Top{rank} | {row['better_than_champion']}/160 ({row['better_rate']}%) | "
            f"{row['mean_improvement_J_champion_minus_candidate']} | {row['median_improvement_J_champion_minus_candidate']} | "
            f"{row['zero_delay_count']}/160 ({row['zero_delay_rate']}%) | "
            f"{row['beats_VNSME']}/160 ({row['beats_VNSME_rate']}%) | "
            f"{row['mean_distance_km']} | {row['mean_tardiness_seconds']} |"
        )
    mutation_lines = []
    for row in mutation_rows:
        mutation_lines.append(
            f"| {row['scope'].replace('mutation_', '').replace('_percent', '%')} | {row['n']} | "
            f"{row['better_than_champion']}/{row['n']} ({row['better_rate']}%) | "
            f"{row['tie_champion']} | {row['mean_improvement_J_champion_minus_candidate']} | "
            f"{row['mean_distance_delta_vs_champion_km']} | {row['mean_tardiness_delta_vs_champion_seconds']} | "
            f"{row['zero_delay_rate']}% | {row['beats_VNSME']}/{row['n']} ({row['beats_VNSME_rate']}%) |"
        )
    tie_ids = ", ".join(f"I{int(r['instance']):02d}/M{int(float(r['mutation'])*100):02d}/S{r['seed']}" for r in tied_rows)
    inst_lines = []
    for row in instance_rows:
        inst_lines.append(
            f"| I{int(row['instance']):02d} | {row['official_champion_mean_J']} | {row['top5_best_mean_J']} | "
            f"{row['runs_with_any_alternative_better']}/10 | {row['VNSME_J']} | "
            f"{row['top5_candidates_beating_VNSME']}/50 |"
        )
    aggregate_lines = []
    for row in aggregates:
        aggregate_lines.append(
            f"| {row['policy']} | {row['n']} | {row['mean_J']} | {row['median_J']} | {row['worst_J']} | "
            f"{row['mean_distance_km']} | {row['mean_total_tardiness_seconds']} | {row['mean_late_orders']} | {row['zero_delay_count']}/{row['n']} ({row['zero_delay_rate_percent']}%) |"
        )
    report = f"""# F4 Depth-matched: hậu kiểm Top5 trên Test25

## Phạm vi và giao thức

Đánh giá đủ **800 cặp cây Top5**: 160 lượt huấn luyện trên I01–I16, mutation 5%/10%, GP seed 42–46. Top5 chỉ gồm các cặp AST hợp lệ từ G0–G9; cả 160 `top5_selection_lock.json` đều ghi `validation_used=false` và `test25_used=false`. Rank 1 trùng hash S/R với champion đã công bố ở cả 160 lượt.

Không train lại GP. Dùng đúng Test25 payload, simulator seed 0, evaluator F4 đã chốt, commitment v3 và cùng hash vị trí xuất phát. **162 dòng candidate** được đối chiếu trực tiếp với kết quả Test25 champion đã lưu (160 rank 1 và hai ứng viên khác trùng cặp cây champion của lượt cùng instance); chấm **638 rollout mới** cho các cặp cây còn lại. Tất cả 800 dòng PASS audit. VNSME được đối chiếu bằng 16 Test25 score cùng payload/vị trí xuất phát và ngân sách tìm kiếm **1 giây mỗi dispatch**: tái sử dụng 4 score đã lưu và chạy 12 mới, tất cả PASS.

Test25 chỉ được dùng cho phân tích hậu nghiệm theo yêu cầu. Không dùng kết quả này để đổi hay chọn lại champion chính thức. J thấp hơn là tốt hơn; `J = distance_km / 5 + total_tardiness_seconds × 10000 / 3600`. Các cột quãng đường và trễ vẫn được phân tích riêng để giải thích J.

## Kết quả Top2–Top5 so với champion

Mỗi rank có 160 so sánh ghép với champion cùng run. “Vượt champion” nghĩa là Test25 J thấp hơn nghiêm ngặt. Mức cải thiện J có dấu dương khi ứng viên tốt hơn.

| Rank | Vượt champion | Mean cải thiện J | Median cải thiện J | Zero-delay | Vượt VNSME | Mean quãng đường (km) | Mean tổng trễ (giây) |
|---|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(rank_lines)}

Gộp Top2–Top5, **{rank2_5_wins}/640 ({rank2_5_wins/640*100:.1f}%)** ứng viên có Test25 J thấp hơn champion; {rank2_5_ties}/640 hòa và phần còn lại kém hơn. Mean cải thiện J của nhóm này là **{fmt(D(stats(rank2_5_j_gain)['mean']))}**, median **{fmt(D(stats(rank2_5_j_gain)['median']))}**. Trong 160 run, ít nhất một cây Top2–Top5 tốt hơn champion ở **{len(alt)}/160 ({len(alt)/160*100:.1f}%)**. Khi lấy cây tốt nhất trong Top5 của từng run để mô tả hậu nghiệm, J tốt hơn champion trong **{sum(v>0 for v in [D(r['top5_best_improvement_vs_champion_J']) for r in run_rows])}/160** run; đây không phải lựa chọn champion mới.

| Mutation | n Top2–Top5 | Vượt champion | Hòa champion | Mean cải thiện J | Mean Δ km | Mean Δ trễ (giây) | Zero-delay | Vượt VNSME |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(mutation_lines)}

## 43 lượt có Train J bằng nhau ở cả Top5

Trong 43 nhóm này, Train J không phân biệt được năm ứng viên. Trên Test25, có **{tied_summary['groups_with_rank2_to_5_strictly_better_Test25_J']}/43** nhóm mà ít nhất một ứng viên Top2–Top5 thấp J hơn champion; champion vẫn đồng hạng tốt nhất với một cây khác ở **{tied_summary['groups_where_champion_tied_for_best_Test25']}/43** nhóm. Khoảng Test25 J lớn nhất trừ nhỏ nhất trong Top5 có median **{tied_summary['median_top5_Test25_J_range']}** và mean **{tied_summary['mean_top5_Test25_J_range']}**. Có {tied_summary['groups_with_different_zero_delay_outcomes']}/43 nhóm có khác biệt zero-delay giữa các cây.

Các trường hợp đồng Train J: {tie_ids}.

Đây là bằng chứng trực tiếp rằng khi fitness Train hòa, tie-break hiện tại đôi khi xếp một cây trước mà Test25 J của nó cao hơn cây khác trong Top5. Nó cho thấy **candidate pool đã chứa một cây tốt hơn theo hậu kiểm Test25 ở các nhóm trên**; nó không chứng minh cây đó sẽ tốt trên dữ liệu mới hơn Test25 và không được dùng để thay champion.

## Champion, Top5-best và VNSME theo instance

VNSME dùng cùng Test25, simulator seed 0 và ngân sách tìm kiếm 1 giây mỗi dispatch. Mỗi instance có 10 run GP (hai mutation × năm seed); tỷ lệ thắng theo ứng viên là mô tả trên các cặp run, còn VNSME có một score cho từng instance.

| Instance | Mean champion J (10 run) | Mean best-in-Top5 J (10 run) | Run có cây thay thế thắng champion | VNSME J | Ứng viên Top5 thắng VNSME |
|---|---:|---:|---:|---:|---:|
{chr(10).join(inst_lines)}

Trên 160 champion, J thấp hơn VNSME ở **{sum(v<0 for v in champ_vs_vnsme)}/160** cặp instance-run, bằng ở {sum(v==0 for v in champ_vs_vnsme)} và cao hơn ở {sum(v>0 for v in champ_vs_vnsme)}. Trong toàn bộ 800 candidate, {alt_top5_vs_vnsme}/800 có J thấp hơn VNSME cùng instance. So sánh này không cân bằng ngân sách tính toán: VNSME dùng 1 giây tìm kiếm mỗi dispatch, GP dùng cây đã tiến hóa và không được train lại ở bước hậu kiểm.

## Thành phần J và độ trễ

| Nhóm | n | Mean J | Median J | Worst J | Mean km | Mean trễ (giây) | Mean đơn trễ | Zero-delay |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(aggregate_lines)}

Các thống kê theo rank nằm trong [component_summary.csv](component_summary.csv). Bảng đầy đủ từng ứng viên có Test25 J, late orders, tổng thời gian trễ, quãng đường, chênh lệch so với champion và VNSME trong [top5_vs_baselines.csv](top5_vs_baselines.csv). Zero-delay nghĩa là tổng tardiness bằng 0 giây; nó khác với trường hợp J thấp hơn nhưng vẫn có trễ.

Vì J nhân trễ với hệ số lớn, vài lượt trễ cực đoan có thể chi phối mean và Std. Báo cáo vì vậy kèm median, worst J, số đơn trễ, tổng giây trễ và quãng đường. [instance_summary.csv](instance_summary.csv) và [run_best_candidate.csv](run_best_candidate.csv) cho phép xem trường hợp theo từng instance/run.

Gộp 640 ứng viên Top2–Top5, quãng đường trung bình tăng **{fmt(alt_mean_distance_delta, 3)} km**, nhưng tổng thời gian trễ giảm **{fmt(-alt_mean_delay_delta, 3)} giây** và số đơn trễ giảm **{fmt(-alt_mean_late_delta, 3)} đơn mỗi candidate** so với champion. Zero-delay là **{fmt(alt_zero_rate, 2)}%** so với **{fmt(champion_zero_rate, 2)}%** ở champion. Median cải thiện J bằng 0, nên mức tăng mean chủ yếu do một số lượt giảm các khoản trễ rất lớn; kết quả điển hình thường hòa điểm.

## Kết luận: GP chưa tìm hay chọn sai?

- Trong **{len(alt)}/160 run**, GP đã lưu trong Top2–Top5 ít nhất một cây có Test25 J thấp hơn champion rank 1. Các run còn lại không có ứng viên Top2–Top5 tốt hơn trên Test25; điều này chỉ giới hạn trong năm cây lưu từ G0–G9.
- Vì rank 1 trùng đúng champion và mọi candidate trong Top5 đã được lưu trước khi Test25 được chấm, các trường hợp thắng ở trên cho thấy **tìm kiếm đã tìm ra một ứng viên tốt hơn theo Test25 nhưng Train-based ranking không đặt nó ở đầu**. Ở những run không có alternative tốt hơn, kết quả không phân biệt được GP chưa tìm ra cây tốt hơn, hay cây tốt hơn đã bị loại khỏi Top5.
- Tại 43 nhóm Train J đồng hạng, Test25 vẫn tách được các cây: có {tied_summary['groups_with_rank2_to_5_strictly_better_Test25_J']}/43 nhóm mà cây không phải rank 1 cho J thấp hơn. Điều này củng cố hạn chế của Train J/tie-break, nhưng đây là phân tích hậu nghiệm.
- Không thay champion. Dùng Test25 để tái chọn trong cùng tập 800 cây sẽ gây leakage; một cách chọn mới cần validation theo thời gian độc lập ở lần nghiên cứu kế tiếp và chỉ mở test ngoài một lần.

## Biểu đồ

- [Tỷ lệ Top2–Top5 thắng champion theo mutation](rank_win_rates.svg)
- [Candidate Test J so với champion Test J, trục log](candidate_vs_champion_j.svg)
- [Kết quả của 43 nhóm đồng Train J](tied_train_j_test_outcomes.svg)
- [Quãng đường và độ trễ trung bình theo rank](distance_and_tardiness_by_rank.svg)

## Tệp dữ liệu và giới hạn

- [800 kết quả Test25](top5_test25.csv) · [So sánh với champion và VNSME](top5_vs_baselines.csv)
- [Tóm tắt theo rank/mutation](candidate_rank_summary.csv) · [Gộp Top2–Top5 theo mutation](mutation_summary.csv) · [Theo instance](instance_summary.csv)
- [Best cây mỗi run](run_best_candidate.csv) · [43 run đồng Train J](all_train_j_tied_43.csv) · [Thành phần objective](component_summary.csv)
- [800 AST Top5](top5_candidate_inventory.jsonl) · [Manifest đánh giá](evaluation_manifest.json)

Chỉ năm candidate được lưu cho từng run được đánh giá; không suy luận về cây GP chưa nằm trong Top5. Top5 được xếp theo Train J và tie-break của selection lock; Test25 không được dùng để sửa thứ hạng chính thức. VNSME có budget riêng 1 giây mỗi dispatch và không đại diện cho cùng ngân sách CPU với GP.
"""
    report = report.replace(
        "## Champion, Top5-best và VNSME theo instance",
        f"Trong 43 nhóm đồng Train J, cả năm ứng viên có Test25 J giống hệt nhau ở **{tied_summary['groups_with_identical_Test25_J_for_all_five']}/43** nhóm.\n\n## Champion, Top5-best và VNSME theo instance",
    )
    (HERE / "REPORT.md").write_text(report, encoding="utf-8")


def main():
    compared, grouped, champions, vnsme = attach_comparisons()
    rank_rows, mutation_rows, run_rows, tied_rows, tied_summary, instance_rows, components, aggregates = make_summaries(compared, grouped, champions, vnsme)
    make_plots(rank_rows, tied_rows, compared, champions)
    make_report(rank_rows, mutation_rows, run_rows, tied_rows, tied_summary, instance_rows, components, aggregates)
    print(json.dumps({
        "top5_candidates": len(compared),
        "rank2_to_5_strictly_beat_champion": sum(row["beats_champion"] == "true" for row in compared if int(row["rank"]) > 1),
        "runs_with_better_alternative": sum(row["any_rank2_to_5_beats_champion"] == "true" for row in run_rows),
        "all_train_j_tied_groups": len(tied_rows),
        "tied_groups_with_better_alternative": tied_summary["groups_with_rank2_to_5_strictly_better_Test25_J"],
        "vnsme_instances": len(vnsme),
    }, indent=2))


if __name__ == "__main__":
    main()
