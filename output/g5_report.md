# G5 report: No Thanks! tournament (zero-token agents)

Mixed tables: all 70 sets of 4 different agents out of 8, 100 decks per table, each deck played 4 times with seats rotated (duplicate format). 28000 rounds; every agent plays 14000 and meets every other agent equally often.

Margin = mean score of the other 3 at the table minus own score (higher is better). Win = share of rounds with the lowest score (ties split; 25% = par). ± = standard error (rounds treated as independent, so slightly pessimistic for duplicate decks).

## Ranking

| # | agent | margin | win | margin, no Casuale | win, no Casuale |
|---|---|---|---|---|---|
| 1 | **Autodidatta** | +20.38 ±0.22 | 36.3% | +8.76 ±0.27 | 35.8% |
| 2 | **PPO** | +18.09 ±0.27 | 39.7% | +0.99 ±0.32 | 28.9% |
| 3 | **Ricerca** | +15.40 ±0.21 | 26.2% | +5.50 ±0.26 | 29.8% |
| 4 | **RL** | +15.16 ±0.23 | 28.1% | +1.32 ±0.27 | 24.0% |
| 5 | **MC** | +13.58 ±0.23 | 24.9% | +0.10 ±0.27 | 22.7% |
| 6 | **CFR** | +10.60 ±0.23 | 21.8% | -1.39 ±0.27 | 22.4% |
| 7 | **Euristica** | +5.08 ±0.29 | 23.1% | -15.28 ±0.30 | 11.4% |
| 8 | **Casuale** | -98.29 ±0.28 | 0.0% | — | — |

## Head to head, all tables

Row vs column: mean of (column's score - row's score) over rounds where both sat; positive = row did better.

| | Autodidatta | PPO | Ricerca | RL | MC | CFR | Euristica | Casuale |
|---|---|---|---|---|---|---|---|---|
| **Autodidatta** | — | +4.2 | +3.6 | +4.7 | +6.3 | +8.8 | +13.7 | +101.2 |
| **PPO** | -4.2 | — | +0.4 | +2.3 | +3.7 | +7.1 | +13.2 | +104.2 |
| **Ricerca** | -3.6 | -0.4 | — | +1.0 | +1.2 | +5.1 | +8.2 | +96.2 |
| **RL** | -4.7 | -2.3 | -1.0 | — | +1.2 | +2.3 | +12.1 | +98.5 |
| **MC** | -6.3 | -3.7 | -1.2 | -1.2 | — | +2.7 | +6.8 | +98.0 |
| **CFR** | -8.8 | -7.1 | -5.1 | -2.3 | -2.7 | — | +7.5 | +92.8 |
| **Euristica** | -13.7 | -13.2 | -8.2 | -12.1 | -6.8 | -7.5 | — | +97.0 |
| **Casuale** | -101.2 | -104.2 | -96.2 | -98.5 | -98.0 | -92.8 | -97.0 | — |

## Head to head, tables without Casuale

Row vs column: mean of (column's score - row's score) over rounds where both sat; positive = row did better.

| | Autodidatta | Ricerca | RL | PPO | MC | CFR | Euristica |
|---|---|---|---|---|---|---|---|
| **Autodidatta** | — | +2.1 | +6.2 | +8.8 | +7.6 | +8.3 | +19.6 |
| **Ricerca** | -2.1 | — | +3.8 | +5.2 | +4.1 | +6.4 | +15.6 |
| **RL** | -6.2 | -3.8 | — | -0.1 | +0.8 | +0.9 | +16.4 |
| **PPO** | -8.8 | -5.2 | +0.1 | — | +0.6 | +3.8 | +15.4 |
| **MC** | -7.6 | -4.1 | -0.8 | -0.6 | — | +1.7 | +11.9 |
| **CFR** | -8.3 | -6.4 | -0.9 | -3.8 | -1.7 | — | +12.8 |
| **Euristica** | -19.6 | -15.6 | -16.4 | -15.4 | -11.9 | -12.8 | — |
