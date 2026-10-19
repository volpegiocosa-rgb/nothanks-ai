# G52 report: LLM agents at mixed tables

Each agent plays the same 60 setups (seat k%4, opponents cycle through the 20 triples of Euristica, RL, CFR, PPO, MC, Ricerca); Euristica plays them too as a paired baseline. Margin = mean score of the other 3 minus own (higher is better). ± = standard error; diff = paired mean margin difference vs Euristica, ± its standard error.

| agent | rounds | margin | win | diff vs Euristica |
|---|---|---|---|---|
| **Haiku** | 30 | +12.24 ±4.06 | 40% | +20.50 ±5.41 |
| **Regolamento** | 30 | +9.91 ±3.80 | 37% | +18.17 ±5.35 |
| **Rinforzo** | 60 | +9.13 ±2.44 | 32% | +17.87 ±3.14 |
| **Esperto** | 30 | +4.90 ±5.12 | 30% | +13.16 ±6.12 |
| **Euristica** | 60 | -8.73 ±2.74 | 8% | — |
