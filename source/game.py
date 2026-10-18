"""No Thanks! engine: 4 players, single round (see docs/contratto.md)."""
import random

N_PLAYERS = 4
START_TOKENS = 11
CARDS = range(3, 36)
REMOVED = 9


def score(cards, tokens):
    """Each run scores only its lowest card; -1 per token left."""
    s = sorted(cards)
    return sum(c for i, c in enumerate(s) if i == 0 or s[i - 1] != c - 1) - tokens


class Game:
    def __init__(self, seed=None, n_players=N_PLAYERS):
        rng = random.Random(seed)
        deck = list(CARDS)
        rng.shuffle(deck)
        self.deck = deck[REMOVED:]  # 9 cards set aside unseen, never stored
        self.card = self.deck.pop()
        self.pot = 0
        self.tokens = [START_TOKENS] * n_players
        self.cards = [[] for _ in range(n_players)]
        self.player = rng.randrange(n_players)
        self.over = False
        self.log = []  # (player, card, pot, action, why)

    def legal(self):
        if self.over:
            return []
        return ["take", "pass"] if self.tokens[self.player] else ["take"]

    def step(self, action, why=""):
        if action not in self.legal():
            raise ValueError(f"illegal action {action!r} for player {self.player}")
        p = self.player
        self.log.append((p, self.card, self.pot, action, why))
        if action == "pass":
            self.tokens[p] -= 1
            self.pot += 1
            self.player = (p + 1) % len(self.tokens)
        else:  # taker keeps the turn on the next card
            self.cards[p].append(self.card)
            self.tokens[p] += self.pot
            self.pot = 0
            if self.deck:
                self.card = self.deck.pop()
            else:
                self.card, self.over = None, True

    def scores(self):
        return [score(c, t) for c, t in zip(self.cards, self.tokens)]

    def view(self, p):
        """What player p may see: own tokens only, everything else public."""
        return {
            "me": p,
            "player": self.player,
            "card": self.card,
            "pot": self.pot,
            "deck_left": len(self.deck),
            "my_tokens": self.tokens[p],
            "cards": [sorted(c) for c in self.cards],
            "over": self.over,
        }


if __name__ == "__main__":
    assert score([8, 13, 14, 15, 17], 13) == 25  # Brad, rules p.2
    assert score([8, 13, 14, 15, 16, 17], 0) == 21
    assert score([], 11) == -11

    for seed in range(2000):
        g, rng = Game(seed), random.Random(seed)
        assert len(g.deck) == 23 and 3 <= g.card <= 35
        while not g.over:
            if g.tokens[g.player] == 0:
                assert g.legal() == ["take"]
                try:
                    g.step("pass")
                    raise AssertionError("pass with 0 tokens accepted")
                except ValueError:
                    pass
            g.step(rng.choice(g.legal()))
            assert sum(g.tokens) + g.pot == N_PLAYERS * START_TOKENS
            assert all(t >= 0 for t in g.tokens)
        taken = [c for cs in g.cards for c in cs]
        assert len(taken) == 24 == len(set(taken)) and g.pot == 0
        assert "tokens" not in g.view(0)  # others' tokens stay hidden
    print("game.py OK")
