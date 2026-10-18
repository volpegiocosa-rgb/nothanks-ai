"""A4: tabular Monte Carlo Q-learning by self-play, zero tokens. Cold training for A2 too.
Train: python3 rl.py [rounds]  -> output/a4_q.json"""
import json
import random
import sys
from pathlib import Path

from game import Game, score

Q_FILE = Path(__file__).resolve().parent.parent / "output" / "a4_q.json"
EPSILON = 0.1      # exploration during self-play
ALPHA_MIN = 0.02   # step-size floor: self-play opponents keep changing

Q = json.loads(Q_FILE.read_text()) if Q_FILE.exists() else {}  # state -> [q_take, q_pass, n_take, n_pass]


def features(view):
    """Compact state: net cost of taking, own tokens, round phase, card useful to an opponent."""
    me, card = view["me"], view["card"]
    mine = view["cards"][me]
    net = score(mine + [card], 0) - score(mine, 0) - view["pot"]
    adj = any(card - 1 in cs or card + 1 in cs for p, cs in enumerate(view["cards"]) if p != me)
    return f"{max(-10, min(30, net))},{min(view['my_tokens'], 12)},{view['deck_left'] * 3 // 24},{int(adj)}"


def q_values(view):
    """(q_take, q_pass) as expected final margin vs opponents' mean, None when unseen."""
    q = Q.get(features(view))
    if q is None:
        return None, None
    return (q[0] if q[2] else None), (q[1] if q[3] else None)


def choose(view, legal, eps=0.0):
    if legal == ["take"]:
        return "take"
    if random.random() < eps:
        return random.choice(legal)
    qt, qp = q_values(view)
    if qt is None or qp is None:  # ponytail: unseen state, explore/guess; more rounds shrink this
        return "pass" if qt is None and qp is not None else "take" if qp is None and qt is not None else random.choice(legal)
    return "take" if qt >= qp else "pass"


def rl_agent(view, legal):
    if legal == ["take"]:
        return "take", "obbligato: 0 gettoni"
    a = choose(view, legal)
    qt, qp = q_values(view)
    fmt = lambda q: "?" if q is None else f"{q:+.1f}"
    return a, f"valore atteso prendo {fmt(qt)} / passo {fmt(qp)}"


def train(rounds, seed=0):
    rng = random.Random(seed)
    random.seed(seed)
    for r in range(rounds):
        g = Game(rng.random())
        visits = [[] for _ in g.tokens]
        while not g.over:
            p, legal, v = g.player, g.legal(), g.view(g.player)
            a = choose(v, legal, EPSILON)
            if len(legal) == 2:
                visits[p].append((features(v), 0 if a == "take" else 1))
            g.step(a)
        sc = g.scores()
        for p, vs in enumerate(visits):
            ret = (sum(sc) - sc[p]) / (len(sc) - 1) - sc[p]  # margin: >0 beats the table
            for s, i in vs:
                q = Q.setdefault(s, [0.0, 0.0, 0, 0])
                q[2 + i] += 1
                q[i] += max(1 / q[2 + i], ALPHA_MIN) * (ret - q[i])
        if (r + 1) % 20000 == 0:
            print(f"  {r + 1} rounds, {len(Q)} states")
    Q_FILE.parent.mkdir(exist_ok=True)
    Q_FILE.write_text(json.dumps({s: [round(q[0], 2), round(q[1], 2), q[2], q[3]] for s, q in Q.items()}))


def margin(agent, opponent, rounds=2000):
    """Mean margin of agent in seat 0 vs 3 opponents (0 = equal strength)."""
    tot = 0
    for s in range(rounds):
        g = Game(10**6 + s)
        while not g.over:
            p = g.player
            g.step((agent if p == 0 else opponent)(g.view(p), g.legal())[0])
        sc = g.scores()
        tot += sum(sc[1:]) / 3 - sc[0]
    return tot / rounds


if __name__ == "__main__":
    from agents import heuristic, rand
    train(int(sys.argv[1]) if len(sys.argv) > 1 else 200000)
    m_rand = margin(rl_agent, rand)
    m_heur = margin(rl_agent, heuristic)
    print(f"A4 margin vs 3 Casuale {m_rand:+.1f}, vs 3 Euristica {m_heur:+.1f}")
    assert m_rand > 0, "RL must beat random"
    print("rl.py OK")
