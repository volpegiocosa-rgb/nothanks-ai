# G6B report: LLM agents at mixed tables

Each agent plays the same 300 setups (seat k%4, opponents cycle through the 20 triples of Euristica, RL, CFR, PPO, MC, Ricerca); Euristica plays them too as a paired baseline. Margin = mean score of the other 3 minus own (higher is better). ± = standard error; diff = paired mean margin difference vs Euristica, ± its standard error.

| agent | rounds | margin | win | diff vs Euristica | diff vs Autodidatta |
|---|---|---|---|---|---|
| **Haiku** | 133 | +12.08 ±1.79 | 35% | +21.77 ±3.00 | -0.06 ±2.60 |
| **Autodidatta** | 300 | +10.93 ±1.39 | 41% | +21.52 ±2.05 | — |
| **Ricerca** | 300 | +9.63 ±1.36 | 35% | +20.22 ±2.04 | -1.30 ±1.80 |
| **Rinforzo** | 69 | +8.05 ±2.39 | 33% | +17.76 ±2.96 | -5.02 ±3.14 |
| **Regolamento** | 82 | +5.36 ±2.46 | 30% | +15.68 ±3.66 | -7.68 ±3.33 |
| **Esperto** | 30 | +4.90 ±5.12 | 30% | +13.16 ±6.12 | -5.91 ±5.75 |
| **PPO** | 300 | +3.14 ±1.48 | 31% | +13.73 ±2.02 | -7.79 ±2.00 |
| **RL** | 300 | +0.98 ±1.33 | 23% | +11.57 ±2.09 | -9.95 ±1.89 |
| **CFR** | 300 | -0.36 ±1.45 | 29% | +10.23 ±2.03 | -11.29 ±1.93 |
| **MC** | 300 | -2.32 ±1.45 | 20% | +8.27 ±2.04 | -13.25 ±1.94 |
| **Euristica** | 300 | -10.59 ±1.49 | 14% | — | -21.52 ±2.05 |
| **Casuale** | 300 | -100.29 ±1.95 | 0% | -89.69 ±2.45 | -111.21 ±2.43 |
