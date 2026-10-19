"""G5 tournament, mixed tables: every set of 4 different zero-token agents (35 tables for 7 agents),
DECKS deck seeds per table, each deck played 4 times with seats rotated (duplicate format: every
agent gets every seat on the same cards). Balanced: each agent meets each other one equally often.
Run: .venv/bin/python tournament.py [decks]  -> output/g5_rounds.json, output/g5_report.md
`tournament.py report` only rewrites the report."""
import json
import math
import random
import sys
from itertools import combinations
from multiprocessing import Pool
from pathlib import Path

from agents import AGENTS
from game import Game

OUT = Path(__file__).resolve().parent.parent / "output"
ZERO = [a for a in ("Casuale", "Euristica", "RL", "CFR", "PPO", "MC", "Ricerca", "Autodidatta") if a in AGENTS]
DECKS = 100  # per table; x4 rotations x35 tables = 14000 rounds


def table(args):
    """Play one table: returns [(seats, scores)] for every deck and rotation."""
    names, decks = args
    try:
        import torch  # only in .venv; PPO is small, threads cost more than they give
        torch.set_num_threads(1)
    except ImportError:
        pass
    out = []
    for k in range(decks):
        for r in range(4):
            seats = names[r:] + names[:r]
            random.seed(f"{names}-{k}-{r}")
            g = Game(2 * 10**6 + k)
            while not g.over:
                p = g.player
                g.step(*AGENTS[seats[p]](g.view(p), g.legal()))
            out.append((seats, g.scores()))
    return out


def stats(rounds):
    """Per agent: margin vs the other 3 (mean, SE), win share (ties split), rounds played.
    Per pair (a, b): mean of b's score - a's score over rounds where both sit."""
    per, pair = {}, {}
    for seats, sc in rounds:
        best = min(sc)
        for i, a in enumerate(seats):
            s = per.setdefault(a, {"m": [], "win": 0.0})
            s["m"].append((sum(sc) - sc[i]) / 3 - sc[i])
            s["win"] += (sc[i] == best) / sc.count(best)
            for j, b in enumerate(seats):
                if i != j:
                    pair.setdefault((a, b), []).append(sc[j] - sc[i])
    res = {}
    for a, s in per.items():
        n, m = len(s["m"]), sum(s["m"]) / len(s["m"])
        sd = math.sqrt(sum((x - m) ** 2 for x in s["m"]) / (n - 1))
        res[a] = {"margin": m, "se": sd / math.sqrt(n), "win": s["win"] / n, "rounds": n}
    return res, {k: sum(v) / len(v) for k, v in pair.items()}


def report(rounds):
    res, pair = stats(rounds)
    clean = stats([r for r in rounds if "Casuale" not in r[0]])[0]  # Casuale's huge scores add noise
    rank = sorted(res, key=lambda a: -res[a]["margin"])
    decks = len(rounds) // (4 * len(list(combinations(rank, 4))))
    lines = [
        "# G5 report: No Thanks! tournament (zero-token agents)", "",
        f"Mixed tables: all {len(list(combinations(rank, 4)))} sets of 4 different agents out of {len(rank)}, "
        f"{decks} decks per table, each deck played 4 times with seats rotated (duplicate format). "
        f"{len(rounds)} rounds; every agent plays {res[rank[0]]['rounds']} and meets every other agent equally often.",
        "", "Margin = mean score of the other 3 at the table minus own score (higher is better). "
        "Win = share of rounds with the lowest score (ties split; 25% = par). "
        "± = standard error (rounds treated as independent, so slightly pessimistic for duplicate decks).",
        "", "## Ranking", "", "| # | agent | margin | win | margin, no Casuale | win, no Casuale |",
        "|---|---|---|---|---|---|"]
    lines += [f"| {i + 1} | **{a}** | {res[a]['margin']:+.2f} ±{res[a]['se']:.2f} | {res[a]['win']:.1%} | "
              + (f"{clean[a]['margin']:+.2f} ±{clean[a]['se']:.2f} | {clean[a]['win']:.1%} |"
                 if a in clean else "— | — |")
              for i, a in enumerate(rank)]
    cpair = stats([r for r in rounds if "Casuale" not in r[0]])[1]
    crank = sorted(clean, key=lambda a: -clean[a]["margin"])
    for title, pr, rk in (("all tables", pair, rank), ("tables without Casuale", cpair, crank)):
        lines += ["", f"## Head to head, {title}", "",
                  "Row vs column: mean of (column's score - row's score) over rounds where both sat; "
                  "positive = row did better.", "",
                  "| | " + " | ".join(rk) + " |", "|---" * (len(rk) + 1) + "|"]
        lines += [f"| **{a}** | " + " | ".join("—" if a == b else f"{pr[a, b]:+.1f}" for b in rk) + " |"
                  for a in rk]
    (OUT / "g5_report.md").write_text("\n".join(lines) + "\n")
    return res


if __name__ == "__main__":
    res, pair = stats([(["A", "B", "C", "D"], [10, 20, 20, 30]), (["B", "A", "C", "D"], [5, 5, 20, 30])])
    assert res["A"]["margin"] == (sum([(70 / 3) - 10, (55 / 3) - 5]) / 2) and res["A"]["win"] == 0.75
    assert pair["A", "B"] == 5 and pair["B", "A"] == -5
    if sys.argv[1:] == ["report"]:
        rounds = json.loads((OUT / "g5_rounds.json").read_text())
    else:
        decks = int(sys.argv[1]) if len(sys.argv) > 1 else DECKS
        jobs = [(list(t), decks) for t in combinations(ZERO, 4)]
        jobs.sort(key=lambda j: -len({"MC", "Ricerca"} & set(j[0])))  # slowest first
        rounds = []
        with Pool() as pool:
            for i, r in enumerate(pool.imap_unordered(table, jobs)):
                rounds += r
                print(f"  table {i + 1}/{len(jobs)} {r[0][0]} done", flush=True)
        (OUT / "g5_rounds.json").write_text(json.dumps(rounds))
    res = report(rounds)
    print("\n".join(f"{a}: {s['margin']:+.2f} ±{s['se']:.2f}, win {s['win']:.1%}"
                    for a, s in sorted(res.items(), key=lambda x: -x[1]["margin"])))
    print("tournament.py OK")
