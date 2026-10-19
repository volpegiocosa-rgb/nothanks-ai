"""A10 Autodidatta: AlphaZero-style loop on top of A9's search, zero tokens.
Start (distillation): A9's rollout search labels states with mean margin for take / pass; an MLP learns them.
Loop (`az`): the net replaces the rollouts. `net_search` plays the move, lets the opponents (blueprint variants
and A5) answer until it is my turn again, and scores that leaf with the net (or the real score if the round
ended). Net-search labels new self-play states, the net retrains on them, and the new net is kept only if it
beats the old one head to head. The playing agent is `net_search` with the current net, no rollouts.
Run: .venv/bin/python distill.py gen [games]       -> output/a10_data.npz (A9 labels, iteration 0)
     .venv/bin/python distill.py train [ae]        -> output/a10.npz
     .venv/bin/python distill.py az [iterations]   -> self-play loop, replaces output/a10.npz when it wins
     .venv/bin/python distill.py                   -> self-check"""
import random
import shutil
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from cfr import payoffs
from game import CARDS, Game, score
from mc import VARIANTS, decide, determinize, search

OUT = Path(__file__).resolve().parent.parent / "output"
DATA, MODEL, PREV = OUT / "a10_data.npz", OUT / "a10.npz", OUT / "a10_prev.npz"
SEATS = ("Euristica", "RL", "CFR")  # fixed teachers at self-play tables; the current net takes the other seats
N_IN = 2 * len(CARDS) + 6
N_NET = 16  # net-search samples per action, per move at play time and for labels (calibration knob)


def vec(view):
    """Me-relative features: own cards, others' cards, card, pot, tokens, deck left, net cost, adjacency."""
    me, card = view["me"], view["card"]
    mine = view["cards"][me]
    other = {c for p, cs in enumerate(view["cards"]) if p != me for c in cs}
    net = score(mine + [card], 0) - score(mine, 0) - view["pot"]
    adj = card - 1 in other or card + 1 in other
    return np.array([c in mine for c in CARDS] + [c in other for c in CARDS]
                    + [card / 35, view["pot"] / 20, view["my_tokens"] / 11, view["deck_left"] / 24,
                       max(-10, min(30, net)) / 30, adj], dtype=np.float32)


# --- inference: numpy only, so playing needs no torch ---
_NP = {}


def np_net(path=MODEL):
    """path -> f(x) giving [q_take, q_pass] (expected final margin vs the others' mean)."""
    if path not in _NP:
        w = np.load(path)
        layers = [(w[f"{i}.weight"], w[f"{i}.bias"]) for i in (0, 2, 4)]

        def f(x):
            for W, b in layers[:-1]:
                x = np.maximum(x @ W.T + b, 0)
            return x @ layers[-1][0].T + layers[-1][1]
        _NP[path] = f
    return _NP[path]


def net_agent(path=MODEL):
    """The bare net: compare its two predicted values, no search."""
    def agent(view, legal):
        if legal == ["take"]:
            return "take", "obbligato: 0 gettoni"
        t, p = np_net(path)(vec(view))
        return ("take" if t >= p else "pass"), f"rete: prendo {t:+.1f}, passo {p:+.1f}"
    return agent


def net_search(view, q, n=N_NET):
    """Mean margin of take / pass over n determinizations, leaf valued by the net."""
    from agents import heuristic
    pool, me = VARIANTS + (heuristic,), view["me"]
    v = {"take": 0.0, "pass": 0.0}
    for _ in range(n):
        seed = random.random()
        for a in v:
            rng = random.Random(seed)
            g = determinize(view, rng)
            pol = [rng.choice(pool) for _ in g.tokens]
            g.step(a)
            while not g.over and g.player != me:
                g.step(pol[g.player](g.view(g.player), g.legal())[0])
            if g.over:
                v[a] += payoffs(g)[me] / n
            else:
                qq = q(vec(g.view(me)))
                v[a] += (qq[0] if g.legal() == ["take"] else qq.max()) / n
    return v


def az_agent(view, legal):
    """A10: net-guided search with the current net."""
    if legal == ["take"]:
        return "take", "obbligato: 0 gettoni"
    a, why = decide(net_search(view, np_net()))
    return a, why.replace("simulazione", "ricerca con rete")


# --- data ---
def play_game(args):
    """One self-play table; labels from A9's rollout search (teacher='rollout') or from net_search."""
    seed, teacher = args
    from agents import AGENTS, heuristic
    random.seed(seed)
    net = net_agent() if MODEL.exists() else None
    pool = [*SEATS, "Ricerca"] if teacher == "rollout" else [*SEATS, "Net", "Net"]
    seats = [random.choice(pool) for _ in range(4)]
    g, X, Y = Game(5 * 10**6 + seed), [], []
    while not g.over:
        p, legal = g.player, g.legal()
        view = g.view(p)
        if legal != ["take"]:
            v = (search(view, VARIANTS[0], VARIANTS + (heuristic,)) if teacher == "rollout"
                 else net_search(view, np_net()))
            X.append(vec(view))
            Y.append((v["take"], v["pass"]))
        g.step(*(net(view, legal) if seats[p] == "Net" else AGENTS[seats[p]](view, legal)))
    return X, Y


def gen(games, teacher="rollout", offset=0):
    X, Y = [], []
    with Pool() as pool:
        for i, (x, y) in enumerate(pool.imap_unordered(play_game, [(offset + s, teacher) for s in range(games)],
                                                       chunksize=4)):
            X += x
            Y += y
            if i % 200 == 0:
                print(f"  {i}/{games} games, {len(X)} states", flush=True)
    np.savez_compressed(DATA, X=np.array(X), Y=np.array(Y, dtype=np.float32))


# --- training (torch only here) ---
def net():
    import torch.nn as nn
    return nn.Sequential(nn.Linear(N_IN, 128), nn.ReLU(), nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 2))


def autoencode(X, latent=12, epochs=30):
    """Unsupervised stage: encoder 72 -> latent trained to rebuild the state, no labels used."""
    import torch
    import torch.nn as nn
    enc = nn.Sequential(nn.Linear(N_IN, 48), nn.ReLU(), nn.Linear(48, latent))
    dec = nn.Sequential(nn.Linear(latent, 48), nn.ReLU(), nn.Linear(48, N_IN))
    opt = torch.optim.Adam([*enc.parameters(), *dec.parameters()], 2e-3)
    for e in range(epochs):
        perm = torch.randperm(len(X))
        for i in range(0, len(X), 512):
            b = X[perm[i:i + 512]]
            loss = torch.nn.functional.mse_loss(dec(enc(b)), b)
            opt.zero_grad()
            loss.backward()
            opt.step()
    print(f"  autoencoder reconstruction mse {loss.item():.4f}", flush=True)
    return enc


def train(epochs=40, ae=False, init=None, out=MODEL):
    """Regress the labels in DATA (last 10% held out). ae=True: frozen autoencoder latent feeds a small head,
    only to compare with the direct net (scored worse, not saved). init: warm start from an .npz."""
    import torch
    import torch.nn as nn
    d = np.load(DATA)
    X, Y = torch.tensor(d["X"]), torch.tensor(d["Y"])
    cut = len(X) * 9 // 10
    if ae:
        enc = autoencode(X)
        with torch.no_grad():
            X = enc(X)
        m = nn.Sequential(nn.Linear(X.shape[1], 64), nn.ReLU(), nn.Linear(64, 2))
    else:
        m = net()
        if init:
            w = np.load(init)
            m.load_state_dict({k: torch.tensor(w[k]) for k in w.files})
    opt = torch.optim.Adam(m.parameters(), 2e-3, weight_decay=1e-5)
    for e in range(epochs):
        perm = torch.randperm(cut)
        for i in range(0, cut, 512):
            b = perm[i:i + 512]
            loss = torch.nn.functional.mse_loss(m(X[b]), Y[b])
            opt.zero_grad()
            loss.backward()
            opt.step()
        if e % 5 == 4 or e == epochs - 1:
            with torch.no_grad():
                p = m(X[cut:])
                mse = torch.nn.functional.mse_loss(p, Y[cut:]).item()
                agree = ((p[:, 0] >= p[:, 1]) == (Y[cut:, 0] >= Y[cut:, 1])).float().mean().item()
            print(f"  epoch {e + 1}: held-out mse {mse:.1f}, same choice as the labels on {agree:.1%}", flush=True)
    if not ae:
        np.savez(out, **{k: v.numpy() for k, v in m.state_dict().items()})
        _NP.pop(out, None)


def az(iterations=3, games=1500, rounds=1000):
    """Self-play loop: label with net_search, retrain, keep the new net only if it beats the old one."""
    from rl import margin
    for it in range(1, iterations + 1):
        shutil.copy(MODEL, PREV)
        print(f"iteration {it}: self-play with net search", flush=True)
        gen(games, "net", offset=10**5 * it)
        new = OUT / "a10_new.npz"
        train(20, init=MODEL, out=new)
        m = margin(net_agent(new), net_agent(PREV), rounds)
        print(f"iteration {it}: new net vs 3 old nets, margin {m:+.2f} ({rounds} rounds)", flush=True)
        if m <= 0:
            print("  not better, kept the old net")
            break
        shutil.move(new, MODEL)
        _NP.clear()


if __name__ == "__main__":
    if sys.argv[1:2] == ["gen"]:
        gen(int(sys.argv[2]) if len(sys.argv) > 2 else 1500)
    elif sys.argv[1:2] == ["train"]:
        train(ae=sys.argv[2:] == ["ae"])
    elif sys.argv[1:2] == ["az"]:
        az(int(sys.argv[2]) if len(sys.argv) > 2 else 3)
    else:
        from agents import heuristic, rand
        from rl import margin
        assert vec(Game(1).view(0)).shape == (N_IN,)
        random.seed(1)
        ms = {n: margin(az_agent, f, 100) for n, f in (("Casuale", rand), ("Euristica", heuristic))}
        print("A10 margin vs 3 " + ", vs 3 ".join(f"{n} {m:+.1f}" for n, m in ms.items()))
        assert ms["Casuale"] > 0
        print("distill.py OK")
