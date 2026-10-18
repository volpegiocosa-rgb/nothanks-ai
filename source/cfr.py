"""A6: Monte Carlo CFR (CFR+ regret matching) by self-play, zero tokens.
Info set = rl.features(view). At each decision the action not taken is probed with one
rollout of the current strategy on the same deck (chance sampled once per round).
Train: python3 cfr.py [rounds]  -> output/a6_cfr.json"""
import copy
import json
import random
import sys
from pathlib import Path

from game import Game
from rl import features

CFR_FILE = Path(__file__).resolve().parent.parent / "output" / "a6_cfr.json"
ACTIONS = ("take", "pass")

# info set -> [regret_take, regret_pass, strat_sum_take, strat_sum_pass]
T = json.loads(CFR_FILE.read_text()) if CFR_FILE.exists() else {}


def sigma(key):
    """Current strategy (regret matching): [p_take, p_pass]."""
    r = T.get(key, (0, 0))
    pos = [max(r[0], 0), max(r[1], 0)]
    tot = sum(pos)
    return [pos[0] / tot, pos[1] / tot] if tot else [0.5, 0.5]


def average(key):
    """Average strategy, the one CFR converges with; current one if unseen."""
    t = T.get(key)
    if t and t[2] + t[3]:
        return [t[2] / (t[2] + t[3]), t[3] / (t[2] + t[3])]
    return sigma(key)


def payoffs(g):
    sc = g.scores()
    return [(sum(sc) - s) / (len(sc) - 1) - s for s in sc]  # margin vs others' mean, as rl.py


def clone(g):
    c = copy.copy(g)
    c.deck, c.tokens, c.cards, c.log = g.deck[:], g.tokens[:], [x[:] for x in g.cards], []
    return c


def key(g):
    """features() on a cheap view: no copies, no sorting (features does not need them)."""
    p = g.player
    return features({"me": p, "card": g.card, "pot": g.pot, "deck_left": len(g.deck),
                     "my_tokens": g.tokens[p], "cards": g.cards})


def rollout(g):
    while not g.over:
        legal = g.legal()
        a = "take" if len(legal) == 1 or random.random() < sigma(key(g))[0] else "pass"
        g.step(a)
    return payoffs(g)


def train(rounds, seed=0):
    rng = random.Random(seed)
    random.seed(seed)
    for r in range(rounds):
        g = Game(rng.random())
        nodes = []  # (player, info set, strategy, action index, value of the other action)
        while not g.over:
            p = g.player
            if len(g.legal()) == 1:
                g.step("take")
                continue
            k = key(g)
            s = sigma(k)
            a = 0 if random.random() < s[0] else 1
            alt = clone(g)
            alt.step(ACTIONS[1 - a])
            nodes.append((p, k, s, a, rollout(alt)[p]))
            g.step(ACTIONS[a])
        final = payoffs(g)
        for p, k, s, a, v_alt in nodes:
            v = [0.0, 0.0]
            v[a], v[1 - a] = final[p], v_alt
            ev = s[0] * v[0] + s[1] * v[1]
            t = T.setdefault(k, [0.0, 0.0, 0.0, 0.0])
            t[0] = max(t[0] + v[0] - ev, 0)  # CFR+: regrets floored at 0
            t[1] = max(t[1] + v[1] - ev, 0)
            t[2] += s[0]  # ponytail: uniform averaging; linear weighting converges faster
            t[3] += s[1]
        if (r + 1) % 5000 == 0:
            print(f"  {r + 1} rounds, {len(T)} info sets", flush=True)
    CFR_FILE.parent.mkdir(exist_ok=True)
    CFR_FILE.write_text(json.dumps({k: [round(x, 2) for x in t] for k, t in T.items()}))


def cfr_agent(view, legal):
    if legal == ["take"]:
        return "take", "obbligato: 0 gettoni"
    pt = average(features(view))[0]
    return ("take" if random.random() < pt else "pass"), f"strategia mista: prendo {pt:.0%}"


if __name__ == "__main__":
    from agents import heuristic, rand
    from rl import margin, rl_agent
    train(int(sys.argv[1]) if len(sys.argv) > 1 else 50000)
    random.seed(1)
    ms = {n: margin(cfr_agent, f) for n, f in (("Casuale", rand), ("Euristica", heuristic), ("RL", rl_agent))}
    print("A6 margin vs 3 " + ", vs 3 ".join(f"{n} {m:+.1f}" for n, m in ms.items()))
    assert ms["Casuale"] > 0, "CFR must beat random"
    print("cfr.py OK")
