# G51 report: LLM agents at mixed tables

Each agent plays the same 300 setups (seat k%4, opponents cycle through the 20 triples of Euristica, RL, CFR, PPO, MC, Ricerca); Euristica plays them too as a paired baseline. Margin = mean score of the other 3 minus own (higher is better). ± = standard error; diff = paired mean margin difference vs Euristica, ± its standard error.

| agent | rounds | margin | win | diff vs Euristica | diff vs Autodidatta |
|---|---|---|---|---|---|
| **Haiku** | 133 | +12.08 ±1.79 | 35% | +21.77 ±3.00 | -0.06 ±2.60 |
| **Autodidatta** | 300 | +10.93 ±1.39 | 41% | +21.52 ±2.05 | — |
| **Regolamento** | 30 | +9.91 ±3.80 | 37% | +18.17 ±5.35 | -0.90 ±5.60 |
| **Rinforzo** | 60 | +9.13 ±2.44 | 32% | +17.87 ±3.14 | -3.58 ±3.41 |
| **Esperto** | 30 | +4.90 ±5.12 | 30% | +13.16 ±6.12 | -5.91 ±5.75 |
| **Euristica** | 300 | -10.59 ±1.49 | 14% | — | -21.52 ±2.05 |
