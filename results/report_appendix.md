## Appendix A. Parameters {.unnumbered}

Every parameter in `config.yaml`, with its source tag. The full source notes (data files, citations and
the `DECISIONS.md` entry behind each assumption) are in the file itself.

| Parameter | Value | Units | Source |
|:----------------------------------|:-----------------|:------------------------------------|:-----------|
| run.n\_reps | 200 | replications (days) | ASSUMPTION |
| run.master\_seed | 174 | integer seed | ASSUMPTION |
| run.warmup\_min | 240 | minutes | ASSUMPTION |
| run.drain\_hours | 24 | hours after day end that unfinished jobs may still run | ASSUMPTION |
| demand.fbo\_share | 0.5 | fraction of North Field itinerant traffic | ASSUMPTION |
| demand.field\_arrivals\_weekday | 58.8 | aircraft arrivals per day (whole North Field; ADS-B lower bound) | DATA |
| demand.field\_arrivals\_weekend | 56.2 | aircraft arrivals per day (whole North Field; ADS-B lower bound) | DATA |
| demand.demand\_mult | 1.0 | multiplier on all rates (sensitivity) | ASSUMPTION |
| demand.hourly\_shape | 24 values (hourly profile) | share of weekday arrivals by local hour of day 0..23 (normalised to sum 1 in code) | DATA |
| demand.field\_departures\_weekday | 58.5 | aircraft departures per day (whole North Field; ADS-B lower bound) | DATA |
| demand.field\_departures\_weekend | 52.9 | aircraft departures per day (whole North Field; ADS-B lower bound) | DATA |
| demand.dep\_hourly\_shape | 24 values (hourly profile) | share of weekday departures by local hour of day 0..23 (normalised to sum 1 in code) | DATA |
| demand.class\_names | [piston, turboprop, light_mid_jet, large_jet] | label | ASSUMPTION |
| demand.class\_probs | [0.418, 0.081, 0.328, 0.173] | probability | DATA |
| demand.fuel\_type | [100LL, JetA, JetA, JetA] | label per class | ASSUMPTION |
| demand.p\_fuel\_on\_arrival | [0.35, 0.5, 0.4, 0.5] | probability per class | ASSUMPTION |
| demand.dep\_jobset\_probs | [0.7, 0.2, 0.1] | probability of [fuel only, tow only, fuel+tow] | ASSUMPTION |
| demand.lead\_min | 30 | minutes (minimum request lead time) | ASSUMPTION |
| demand.lead\_mean\_excess | 90 | minutes (mean of exponential added to lead_min) | ASSUMPTION |
| demand.daily\_cv | 0.1 | coefficient of variation of a random daily rate multiplier (0 = plain Poisson; >0 = doubly stochastic extension) | DATA |
| demand.lead\_max | 480 | minutes (lead time truncated here) | ASSUMPTION |
| demand.p\_call\_ahead | [0.0, 0.5, 1.0, 1.0] | probability per class that the crew calls the FBO before landing | ASSUMPTION |
| demand.call\_ahead\_min | 30 | minutes before touchdown the FBO is told | ASSUMPTION |
| demand.call\_ahead\_walkout\_min | 5 | minutes before touchdown a tech walks out to the spot for an announced aircraft | ASSUMPTION |
| demand.p\_remote | [0.3, 0.0, 0.0, 0.0] | probability per class that the aircraft is parked at the old T-hangars (far end of North Field) | ASSUMPTION |
| demand.p\_quick\_turn | [0.5, 1.0, 1.0, 1.0] | probability per class that arrival fuel is requested as a quick turn (otherwise deferred) | ASSUMPTION |
| service.park\_min | 10 | minutes | ASSUMPTION |
| service.park\_max | 15 | minutes (Uniform(park_min, park_max)) | ASSUMPTION |
| service.tow\_min | 8 | minutes | ASSUMPTION |
| service.tow\_max | 15 | minutes (Uniform, 1 tech) | ASSUMPTION |
| service.gallons\_shape | [2, 2, 2, 2] | gamma shape per class | ASSUMPTION |
| service.gallons\_scale | [12, 75, 175, 500] | gallons (gamma scale) per class | ASSUMPTION |
| service.gallons\_lo | [5, 30, 100, 300] | gallons truncation lower bound | ASSUMPTION |
| service.gallons\_hi | [60, 350, 900, 2200] | gallons truncation upper bound | ASSUMPTION |
| service.fuel\_setup\_min | [5, 8, 8, 8] | minutes per class (hookup, grounding, paperwork) | ASSUMPTION |
| service.pump\_rate | 100LL: 30, JetA: 100 | gallons per minute | ASSUMPTION |
| service.duration\_mult | 1.0 | multiplier on every job duration (what-if knob for Experiment 2b only) | ASSUMPTION |
| service.remote\_drive\_min | 10 | minutes one way for a truck to drive to the old T-hangars (added twice to a fuel job there) | ASSUMPTION |
| service.defer\_window\_min | 120 | minutes after touchdown by which non-quick-turn fuel is normally delivered (its EDF deadline) | ASSUMPTION |
| service.arrival\_target\_wait | 60 | minutes; EDF treats an unannounced arrival as having deadline = touchdown + this | ASSUMPTION |
| resources.trucks | 100LL: 1, JetA: 2 | count | ASSUMPTION |
| costs.labor\_per\_tech\_hour | 45 | USD per tech-hour (loaded) | ASSUMPTION |
| costs.late\_departure | 200 | USD per late departure | ASSUMPTION |
| costs.arrival\_wait\_per\_min | 1 | USD per arrival-minute waiting to be parked | ASSUMPTION |
| costs.truck\_per\_day | 100LL: 100, JetA: 150 | USD per truck per day (lease + maintenance + insurance) | ASSUMPTION |
| costs.target\_on\_time | 0.95 | fraction of departures on time | ASSUMPTION |
| costs.target\_p90\_wait\_called | 5 | minutes; 90% of called-ahead arrivals met within this time (mean over days of the daily 90th percentile) | ASSUMPTION |
| costs.target\_p90\_wait\_unannounced | 10 | minutes; 90% of unannounced arrivals (pistons, some turboprops) met within this time | ASSUMPTION |
| costs.fuel\_margin | 100LL: 1.0, JetA: 1.45 | USD gross margin per gallon | PUBLISHED |
| shifts.shift\_hours | 8 | hours | ASSUMPTION |
| shifts.start\_hours | 14 values (hourly profile) | hour of day a shift may start | ASSUMPTION |
| shifts.min\_staff | 1 | minimum techs on shift in every hour (FBO is open 24 h) | ASSUMPTION |
| shifts.baseline\_starts | 6: 2, 14: 2, 22: 1 | techs starting at each hour: plausible current schedule (day / swing / night) | ASSUMPTION |
| shifts.tech\_cap | 12 | max total techs scheduled per day | ASSUMPTION |
| sipp.wait\_threshold\_min | 15 | minutes; SIPP staffs each hour so that P(wait > threshold) <= max_prob | ASSUMPTION |
| sipp.max\_prob | 0.05 | probability | ASSUMPTION |
| scenarios.event\_day\_mult | 1.6 | demand multiplier on a busy event day | ASSUMPTION |
| scenarios.event\_day\_class\_probs | [0.1, 0.1, 0.4, 0.4] | class mix on an event day (jet-heavy) | ASSUMPTION |
| scenarios.slow\_fuel\_pump\_jeta | 50 | gallons per minute; Jet-A pump rate in the longer-jet-fueling scenario | ASSUMPTION |
| scenarios.slow\_fuel\_setup | [5, 16, 16, 16] | minutes per class; setup in the longer-jet-fueling scenario | ASSUMPTION |
| scenarios.jsx\_arrivals\_per\_day | 7.2 | JSX arrivals per day at KOAK (1,317 in 184 days), used in the JSX-handled-by-us scenario | DATA |
| scenarios.overdispersed\_cv | 0.3 | daily_cv used in the overdispersed-demand scenario | ASSUMPTION |

Table: Model parameters (`config.yaml`).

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
