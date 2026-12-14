\newpage

## Appendix A. Key inputs {.unnumbered}

The inputs that drive the results, and where each comes from: measured from the OpenSky data (Data),
taken from a published source (Published), or our own estimate (Assumption). Every other
parameter, with units and full source notes, is in `config.yaml`.

| Input | Value | Source |
|:------------------------------------------|:----------------------------|:-----------|
| Arrivals at Oakland (GA/business), weekday | 58.8 per day | Data |
| Departures at Oakland (GA/business), weekday | 58.5 per day | Data |
| Hourly pattern of arrivals and of departures | 24 hourly shares each (Section 2) | Data |
| Class mix: piston / turboprop / light-mid jet / large jet | 42% / 8% / 33% / 17% | Data |
| Day-to-day variation of traffic | coefficient of variation 0.1 | Data |
| Our FBO's share of that traffic | 50% | Assumption |
| Parking time | Uniform(10, 15) min | Assumption |
| Arrivals requesting fuel, by class | 35% / 50% / 40% / 50% | Assumption |
| Departure jobs: fuel / tow / both | 70% / 20% / 10% | Assumption |
| Departure request lead time | 30 + Exp(mean 90) min | Assumption |
| Gallons requested, by class | truncated gamma, 5-60 / 30-350 / 100-900 / 300-2200 gal | Assumption |
| Pump rate: 100LL / Jet-A | 30 / 100 gal/min | Assumption |
| Crews that call ahead, by class | 0% / 50% / 100% / 100%; 30 min notice | Assumption |
| Piston fuel as a quick turn (else within 2 h) | 50% | Assumption |
| Pistons at the old T-hangars; extra drive | 30%; 10 min each way | Assumption |
| Labor cost | $45 per tech-hour | Assumption |
| Truck cost: 100LL / Jet-A | $100 / $150 per day | Assumption |
| Late-departure penalty | $200 each | Assumption |
| Fuel margin: 100LL / Jet-A (weights the waiting cost) | $1.00 / $1.45 per gal | Published |
| Service standards | 95% on time; p90 wait 5 min called ahead, 10 min unannounced | Assumption |

Table: Key model inputs (`config.yaml`).

\needspace{20\baselineskip}

## Appendix B. Dispatch allowance on the baseline schedule {.unnumbered}

| Rule | On time % | Arrival wait, mean (min) | Arrival wait, P90 (min) | Total cost $/day |
|:------------------------------|:-----------|:-----------|:-----------|:-----------|
| EDF, arrivals due 5 min after landing | 93.6 ± 1.3 | 3.21 | 11.0 | 2,625 ± 97 |
| EDF, arrivals due 15 min after landing | 93.6 ± 1.3 | 3.29 | 11.4 | 2,623 ± 95 |
| EDF, arrivals due 30 min after landing | 94.1 ± 1.3 | 3.48 | 12.2 | 2,596 ± 92 |
| EDF, arrivals due 45 min after landing | 95.1 ± 1.2 | 3.79 | 13.6 | 2,537 ± 84 |
| EDF, arrivals due 60 min after landing | 96.1 ± 1.1 | 4.14 | 15.1 | 2,471 ± 77 |
| EDF, arrivals due 90 min after landing | 97.1 ± 0.9 | 4.87 | 17.8 | 2,412 ± 66 |
| EDF, arrivals due 120 min after landing | 97.5 ± 0.8 | 5.43 | 19.9 | 2,382 ± 56 |
| First come, first served | 95.3 ± 1.0 | 4.49 | 16.5 | 2,524 ± 77 |

Table: EDF with different allowances for unannounced arrivals, and first come first served, on the baseline schedule (200 days, `results/exp1_edf_slack_sweep.csv`).
