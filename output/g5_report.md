# G5 report: No Thanks! tournament (zero-token agents)

Mixed tables: all 35 sets of 4 different agents out of 7, 100 decks per table, each deck played 4 times with seats rotated (duplicate format). 14000 rounds; every agent plays 8000 and meets every other agent equally often.

Margin = mean score of the other 3 at the table minus own score (higher is better). Win = share of rounds with the lowest score (ties split; 25% = par). ± = standard error (rounds treated as independent, so slightly pessimistic for duplicate decks).

## Ranking

| # | agent | margin | win | margin, no Casuale | win, no Casuale |
|---|---|---|---|---|---|
| 1 | **PPO** | +23.11 ±0.34 | 44.2% | +4.48 ±0.43 | 32.5% |
| 2 | **RL** | +18.45 ±0.30 | 29.5% | +2.62 ±0.37 | 25.0% |
| 3 | **Ricerca** | +17.28 ±0.27 | 26.4% | +6.41 ±0.37 | 32.1% |
| 4 | **MC** | +16.79 ±0.29 | 26.5% | +2.16 ±0.39 | 25.8% |
| 5 | **CFR** | +13.34 ±0.30 | 22.8% | -0.74 ±0.38 | 22.8% |
| 6 | **Euristica** | +8.75 ±0.39 | 25.6% | -14.93 ±0.42 | 11.8% |
| 7 | **Casuale** | -97.72 ±0.37 | 0.0% | — | — |

## Head to head, all tables

Row vs column: mean of (column's score - row's score) over rounds where both sat; positive = row did better.

| | PPO | RL | Ricerca | MC | CFR | Euristica | Casuale |
|---|---|---|---|---|---|---|---|
| **PPO** | — | +3.4 | +3.4 | +5.0 | +8.3 | +14.2 | +104.4 |
| **RL** | -3.4 | — | +0.2 | +1.0 | +3.0 | +11.0 | +98.8 |
| **Ricerca** | -3.4 | -0.2 | — | +0.2 | +4.7 | +6.8 | +95.6 |
| **MC** | -5.0 | -1.0 | -0.2 | — | +3.1 | +6.1 | +97.7 |
| **CFR** | -8.3 | -3.0 | -4.7 | -3.1 | — | +6.0 | +93.2 |
| **Euristica** | -14.2 | -11.0 | -6.8 | -6.1 | -6.0 | — | +96.6 |
| **Casuale** | -104.4 | -98.8 | -95.6 | -97.7 | -93.2 | -96.6 | — |

## Head to head, tables without Casuale

Row vs column: mean of (column's score - row's score) over rounds where both sat; positive = row did better.

| | Ricerca | PPO | RL | MC | CFR | Euristica |
|---|---|---|---|---|---|---|
| **Ricerca** | — | +2.8 | +3.2 | +3.4 | +6.7 | +16.0 |
| **PPO** | -2.8 | — | +1.3 | +1.4 | +4.8 | +17.6 |
| **RL** | -3.2 | -1.3 | — | -0.1 | +1.8 | +16.0 |
| **MC** | -3.4 | -1.4 | +0.1 | — | +2.5 | +12.9 |
| **CFR** | -6.7 | -4.8 | -1.8 | -2.5 | — | +12.1 |
| **Euristica** | -16.0 | -17.6 | -16.0 | -12.9 | -12.1 | — |
