# Training summary

- Experiment: I49 Train75, GP seed 44, simulator seed 0, F4_BLOCKING, population 100, G0-G9, 8 workers.
- All G0/G1 fitnesses are retained. G1 P38/P86 completed as fresh, exact-key, audit-PASS evaluations. Checkpoint advanced to `next_generation=2`.
- Standard resume started at `2027-01-02T15:16:13.503040+00:00`; the 180-second G1 cooldown ended at `2027-01-02T15:19:14.957171+00:00`.
- G2 is active. Latest runner line: `2027-01-02T15:30:54.584068+00:00 stage=train config=F4 seed=44 G=2 done=25/79 queue=54 workers=8 active=17 cache=21 speed=0.036/s longest=699.4s CPU(machine/python)=73.57/65.32% RAMpeak=862.81MB ETA=1510.8s`.
- Training has not reached G9 yet. No Test25 was run.

## ETA

The latest runner estimate for G2 is about 25 minutes (1511 seconds), based on 25 of 79 fresh rollouts completed. A coarse observed-data scenario is 15-35 hours from G2 start through G9 (8 generations), with high uncertainty. The lower side uses the measured 6,868-second G0 generation wall time; the upper side reflects the 2.4-4.3 hour P86/P38 high-tail rollouts and possible route/candidate concentration in later generations. Those are only two long profiles, not a reliable generation distribution. The range will tighten after G2 completes and actual throughput/candidate volumes are known.

