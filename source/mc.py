"""A8: Monte Carlo determinization, zero tokens, no training.
At each decision: sample the 9 removed cards among the unseen ones (each unseen card is still in
the deck with p = deck_left / (deck_left + 9)), play the round out and pick the action with the
best mean margin. Same samples for take and pass (common random numbers).
Rollouts: opponents drawn per sample from A5/A4/A6; A8 itself plays `extort` (milks own run cards).
Whether milking pays is decided by the samples: opponents take the card back when card - pot is low.
A9 (Pluribus-like): same search, but blueprint = A6 CFR average strategy for itself, and each
opponent plays one of k blueprint variants (plain, biased to take, biased to pass) or A5,
so the search does not trust a single opponent model."""
import random

from cfr import average, cfr_agent, payoffs
from game import CARDS, START_TOKENS, Game, score
from rl import features

N_SAMPLES = 32  # calibration knobs: rollouts per action, more = stronger and slower;
MILK_POT = 0    # in rollouts pass own run cards while pot < MILK_POT; 0 = off (3 and 6 measured worse)
MILK_MIN_TOKENS = 3  # ... and own tokens above this
BIAS = 5  # A9 variants: take (or pass) probability weighted x BIAS, then renormalised


def determinize(view, rng):
    """A full Game consistent with the view: random deck order among unseen cards,
    opponents' hidden tokens split evenly."""
    me, cards = view["me"], view["cards"]
    seen = {c for cs in cards for c in cs} | {view["card"]}
    unseen = [c for c in CARDS if c not in seen]
    n = len(cards)
    g = Game.__new__(Game)
    g.deck = rng.sample(unseen, view["deck_left"])
    g.card, g.pot, g.player, g.over, g.log = view["card"], view["pot"], me, False, []
    g.cards = [cs[:] for cs in cards]
    rest = n * START_TOKENS - view["my_tokens"] - view["pot"]
    # ponytail: even split of opponents' tokens; per-opponent estimate from passes if it matters
    g.tokens = [rest // (n - 1) + (i < rest % (n - 1)) for i in range(n - 1)]
    g.tokens.insert(me, view["my_tokens"])
    return g


def extort(view, legal):
    """A8's own rollout policy: A5, but keep passing a card that extends (or joins) own runs
    until the pot is worth it."""
    from agents import heuristic  # late import: agents imports this module
    mine = view["cards"][view["me"]]
    if (len(legal) == 2 and score(mine + [view["card"]], 0) <= score(mine, 0)
            and view["pot"] < MILK_POT and view["my_tokens"] > MILK_MIN_TOKENS):
        return "pass", "estorsione"
    return heuristic(view, legal)


def blueprint(bias=1.0):
    """A6 average strategy, optionally biased toward take (bias > 1) or pass (bias < 1)."""
    def agent(view, legal):
        if legal == ["take"]:
            return "take", ""
        pt = average(features(view))[0]
        pt = bias * pt / (bias * pt + 1 - pt)
        return ("take" if random.random() < pt else "pass"), ""
    return agent


VARIANTS = (blueprint(), blueprint(BIAS), blueprint(1 / BIAS))


def rollout(g, first, rng, me_pol, pool):
    me = g.player
    pol = [rng.choice(pool) for _ in g.tokens]
    pol[me] = me_pol
    g.step(first)
    while not g.over:
        p = g.player
        g.step(pol[p](g.view(p), g.legal())[0])
    return payoffs(g)


def search(view, me_pol, pool):
    """Mean margin of take and pass over N_SAMPLES determinizations."""
    v = {"take": 0.0, "pass": 0.0}
    for _ in range(N_SAMPLES):
        seed = random.random()
        for a in v:
            rng = random.Random(seed)
            v[a] += rollout(determinize(view, rng), a, rng, me_pol, pool)[view["me"]] / N_SAMPLES
    return v


def decide(v):
    a = "take" if v["take"] >= v["pass"] else "pass"
    return a, f"simulazione: prendo {v['take']:+.1f}, passo {v['pass']:+.1f}"


def mc_agent(view, legal):
    if legal == ["take"]:
        return "take", "obbligato: 0 gettoni"
    from agents import heuristic
    from rl import rl_agent
    return decide(search(view, extort, (heuristic, rl_agent, cfr_agent)))


def search_agent(view, legal):
    if legal == ["take"]:
        return "take", "obbligato: 0 gettoni"
    from agents import heuristic
    # A5 joins the variants: held-out check vs PPO +4.6 -> +7.7, vs MC +11.3 -> +9.5 (noise +-3)
    return decide(search(view, VARIANTS[0], VARIANTS + (heuristic,)))


if __name__ == "__main__":
    import sys
    import time
    from agents import heuristic, rand
    from rl import margin, rl_agent
    g = Game(3)
    d = determinize(g.view(0), random.Random(0))
    assert sum(d.tokens) + d.pot == 4 * START_TOKENS and len(d.deck) == len(g.deck)
    assert not set(d.deck) & {g.card}
    v = {"me": 0, "card": 21, "pot": 0, "my_tokens": 8, "cards": [[20], [], [], []]}
    MILK_POT = 3
    assert extort(v, ["take", "pass"])[0] == "pass" and extort({**v, "pot": 3}, ["take", "pass"])[0] == "take"
    MILK_POT = 0
    b = {"me": 0, "card": 30, "pot": 0, "my_tokens": 11, "cards": [[], [], [], []], "deck_left": 23}
    random.seed(0)
    freq = [sum(f(b, ["take", "pass"])[0] == "take" for _ in range(2000)) for f in VARIANTS]
    assert freq[2] <= freq[0] <= freq[1], freq
    agent, name = (search_agent, "A9") if sys.argv[1:] == ["A9"] else (mc_agent, "A8")
    random.seed(1)
    t = time.time()
    rounds = 200  # ponytail: few rounds, A8 is slow (~2*N_SAMPLES rollouts per move)
    ms = {n: margin(agent, f, rounds) for n, f in
          (("Casuale", rand), ("Euristica", heuristic), ("RL", rl_agent), ("CFR", cfr_agent))}
    print(f"{name} margin vs 3 " + ", vs 3 ".join(f"{n} {m:+.1f}" for n, m in ms.items()),
          f"({rounds} rounds, {time.time() - t:.0f}s)")
    assert ms["Casuale"] > 0, f"{name} must beat random"
    print("mc.py OK")
