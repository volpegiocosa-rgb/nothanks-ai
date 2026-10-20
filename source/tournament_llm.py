"""G5.1: LLM agents (they cost tokens) at mixed tables, ROUNDS rounds each.
Round k: the LLM agent sits at seat k%4 with 3 zero-token opponents out of 6 (no Casuale), cycling
through the 20 triples; deck seed depends on k only, so all LLM agents and the Euristica baseline
play the same 30 setups (paired). Results are cached per job in output/g51_rounds.json, so a stop
or crash resumes without re-spending tokens.
More rounds reuse the cached ones (k < 30 are identical setups): `tournament_llm.py 100 Regolamento,Esperto`
writes g6_report.md. G5.3 (Haiku advised by A10, 300 rounds) found no gain over A10 alone and A11 was dropped;
its cached rounds stay in the cache.
Run: .venv/bin/python tournament_llm.py [rounds] [agents, each optionally name:rounds] [report name]   (needs `claude -p`; Rinforzo runs alone: it edits its lessons file)"""
import json
import math
import random
import sys
from itertools import combinations
from multiprocessing import Pool
from pathlib import Path

from agents import AGENTS, finish
from game import Game

OUT = Path(__file__).resolve().parent.parent / "output"
CACHE = OUT / "g51_rounds.json"
LLM = ("Regolamento", "Esperto", "Rinforzo")  # default set; argv can override
BASE = "Euristica"  # zero-token reference played on the same setups
REF = "Autodidatta"  # second reference, zero tokens (only played when listed in argv)
OPP = ("Euristica", "RL", "CFR", "PPO", "MC", "Ricerca")
ROUNDS = 30
TRIPLES = list(combinations(OPP, 3))


def setup(k):
    seat, opp = k % 4, list(TRIPLES[k % len(TRIPLES)])
    return seat, opp


def job(args):
    name, k = args
    try:
        import torch
        torch.set_num_threads(1)
    except ImportError:
        pass
    import llm
    llm.STRICT = True
    seat, opp = setup(k)
    seats = opp[:seat] + [name] + opp[seat:]
    random.seed(f"g51-{name}-{k}")
    g = Game(3 * 10**6 + k)
    try:
        while not g.over:
            p = g.player
            g.step(*AGENTS[seats[p]](g.view(p), g.legal()))
    except RuntimeError:  # LLM call failed twice: drop the round, a rerun resumes from the cache
        return name, k, seats, None, None
    finish(g, seats)
    sc = g.scores()
    return name, k, seats, sc, (sum(sc) - sc[seat]) / 3 - sc[seat]


def report(rows, out="g51"):
    """rows: [name, k, seats, scores, margin]."""
    by = {}
    for name, k, seats, sc, m in rows:
        by.setdefault(name, {})[k] = (m, sc[k % 4] == min(sc))
    lines = [f"# {out.upper()} report: LLM agents at mixed tables", "",
             f"Each agent plays the same {max(len(d) for d in by.values())} setups (seat k%4, opponents cycle through the 20 triples of "
             f"{', '.join(OPP)}); {BASE} plays them too as a paired baseline. Margin = mean score of the other 3 "
             "minus own (higher is better). ± = standard error; diff = paired mean margin difference vs "
             f"{BASE}, ± its standard error.", "",
             f"| agent | rounds | margin | win | diff vs {BASE} | diff vs {REF} |", "|---|---|---|---|---|---|"]
    base, ref = by.get(BASE, {}), by.get(REF, {})
    for name in sorted(by, key=lambda a: -sum(m for m, _ in by[a].values()) / len(by[a])):
        d = by[name]
        ms = [m for m, _ in d.values()]
        n, mean = len(ms), sum(ms) / len(ms)
        se = math.sqrt(sum((x - mean) ** 2 for x in ms) / (n - 1) / n) if n > 1 else float("nan")
        def paired(b, skip):
            diffs = [d[k][0] - b[k][0] for k in d if k in b]
            if name == skip or len(diffs) < 2:
                return "—"
            dm = sum(diffs) / len(diffs)
            dse = math.sqrt(sum((x - dm) ** 2 for x in diffs) / (len(diffs) - 1) / len(diffs))
            return f"{dm:+.2f} ±{dse:.2f}"
        lines.append(f"| **{name}** | {n} | {mean:+.2f} ±{se:.2f} | {sum(w for _, w in d.values()) / n:.0%} | "
                     f"{paired(base, BASE)} | {paired(ref, REF)} |")
    (OUT / f"{out}_report.md").write_text("\n".join(lines) + "\n")
    return "\n".join(lines)


if __name__ == "__main__":
    rows = [[0, 0, ["A", "B", "C", "D"], [10, 20, 20, 30], 0]]
    assert setup(0) == (0, list(TRIPLES[0])) and setup(21)[0] == 1 and len(TRIPLES) == 20
    done = json.loads(CACHE.read_text()) if CACHE.exists() else []
    have = {(r[0], r[1]) for r in done}
    rounds = int(sys.argv[1]) if sys.argv[1:] and sys.argv[1].isdigit() else ROUNDS
    agents = sys.argv[2].split(",") if len(sys.argv) > 2 else LLM
    want = {a.partition(":")[0]: int(a.partition(":")[2] or rounds) for a in agents}  # "Rinforzo:100" = own round count
    want[BASE] = max([rounds, *want.values()])
    todo = [(n, k) for n, r in want.items() for k in range(r) if (n, k) not in have]
    if sys.argv[1:] == ["report"]:
        todo = []
    solo = [j for j in todo if j[0] == "Rinforzo"]
    par = [j for j in todo if j[0] != "Rinforzo"]
    with Pool(6) as pa, Pool(1) as ps:
        pending = [pa.imap_unordered(job, par), ps.imap_unordered(job, solo)]
        import threading
        lock = threading.Lock()

        def drain(it):
            for r in it:
                if r[3] is None:
                    print(f"  {r[0]} k={r[1]} FAILED, not cached", flush=True)
                    continue
                with lock:
                    done.append(list(r))
                    CACHE.with_suffix(".tmp").write_text(json.dumps(done))
                    CACHE.with_suffix(".tmp").replace(CACHE)  # atomic: a kill mid-write cannot corrupt the cache
                    print(f"  {r[0]} k={r[1]} margin {r[4]:+.1f} ({len(done)})", flush=True)
        ts = [threading.Thread(target=drain, args=(it,)) for it in pending]
        [t.start() for t in ts]
        [t.join() for t in ts]
    print(report(done, sys.argv[3] if len(sys.argv) > 3 else "g51" if rounds == ROUNDS else "g6"))
    print("tournament_llm.py OK")
