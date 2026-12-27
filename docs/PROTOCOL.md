# Study Protocol

**Status: final, 2026-12-28.** This version was committed before the main run started. A pilot set the number of runs, confirmed the margin and changed one exclusion rule, as described in section 9. Any later change is listed in section 10 with its reason.

---

## 1. Questions and how each is answered

| Question | Answer comes from |
|---|---|
| **RQ1.** For which patterns does the faster version use more energy, and by how much? | Verdicts and energy ratios of all comparisons in the default power state |
| **RQ2.** Does running at the power limit shrink the divergence? | Change in the log power ratio and log energy ratio between the default and the reduced state, for `mandel`, `triad` and `poll` |
| **RQ3.** Can active cores and speedup predict the sign of the energy change on unseen workloads? | Signs predicted for held-out kernels, against the rule "energy follows time" |
| **RQ4.** Where are time and energy equivalent within a margin? | Equivalence tests on the energy ratio and on the power ratio |

The null hypothesis is that energy follows time: the power ratio is 1.

---

## 2. Gate

The study starts only if both hold on a quiet, plugged-in machine:

1. `joulegap doctor` passes: background CPU at most 5%, variation of five reference runs at most 5%, at least 50 counter updates per second.
2. `joulegap validate` passes: no idle repeat overlaps a loaded one, median idle power is at most 60% of full-load power, and repeats at each level vary by at most 10%.

On 2026-12-28 `doctor` failed once because the reference runs varied by 5.3%. A second attempt passed with 4.4%. The limit was not changed. `validate` then passed, with its data in `results/validation.json`.

---

## 3. Workloads

| Pattern | Workloads | Baseline | Variants |
|---|---|---|---|
| Parallelism | `mandel`, `triad`, `lock`, `primes_py` | 1 worker | 2, 4, 6 and 12 workers |
| SMT | the same four | 6 workers | 12 workers |
| Waiting | `poll`, `poll_py` | Sleep | Spin |
| Vectorisation | `dot`, `dot_py` | Scalar, Python loop | SSE2 and AVX2, NumPy |
| Access order | `matsum`, `transpose`, `matsum_py` | By column, naive | By row, in blocks |
| Allocation | `alloc`, `alloc_py` | New buffer each time | Reused buffer |

Names ending in `_py` are Python, the rest are Rust. Each runs at three sizes. That gives 117 configurations and 90 comparisons in the default state, and 36 configurations in the reduced state. Variants of a workload must return the same checksum.

---

## 4. Procedure

- **Work:** unit counts are calibrated so that a run takes about 2 s. Time and energy are reported per unit.
- **Order:** every block holds each configuration once in random order, with an idle sample in each power state. The seed is 1.
- **Warm-up:** the first block is run and discarded.
- **Runs:** 30 blocks after the warm-up.
- **Cooldown:** 1 s before every run, 5 s after a change of power state.
- **Quiet start:** the CPU use of the whole machine is measured during the cooldown. If it is above 5%, the run waits for another second, up to ten times.
- **Power states:** *default* is the laptop's active plan as found. *Reduced* is a temporary copy of it with the maximum processor state at 99%, which turns boost off.
- **Recorded for every run:** time, package energy, core energy, CPU time, background CPU before and during the run, mains power, temperature before and after, processor performance.

---

## 5. Exclusions

- A run is *disturbed* if the machine was still busier than 5% after the last check before it, or if the laptop was on battery. It is repeated at the end of its segment.
- A run is *failed* if the workload crashed or took longer than 60 s. It is repeated in the same way.
- After three attempts a configuration is left without a run in that block. The comparison then uses the remaining blocks.
- No run is removed for having an unusual time or energy value, or for background CPU during the run. That CPU use depends on the workload itself (section 9).
- All attempts stay in the log, and the report counts them.

---

## 6. Analysis

- **Main measure:** total package energy per unit of work. Nothing is subtracted. Energy minus idle power times time is reported as a second, labelled measure.
- **Ratios:** variant over baseline, paired by block, as geometric means with 95% percentile bootstrap intervals (10,000 resamples).
- **Tests:** a two-sided t-test on the log ratios for a difference, and two one-sided tests for equivalence.
- **Margin:** 5%.
- **Correction:** Holm, separately for each kind of test within a power state. The level is 0.05.
- **Verdicts,** in this order:
  1. *equivalent*: energy ratio shown to be within the margin
  2. *no speedup*: time ratio shown to be within the margin
  3. *inconclusive*: time or energy not shown to differ
  4. *agrees* or *diverges*: time and energy moved in the same or in opposite directions

A result that is not significant is never described as equal.

**Sensitivity check:** the analysis is repeated without runs whose background CPU was more than 5 percentage points above the median of their own configuration. Every verdict that changes is listed.

---

## 7. RQ2 and RQ3

**RQ2.** A positive change means that the variant's relative power is higher in the reduced state, as expected if the power limit had hidden a difference. The interval resamples whole workloads. With three workloads it is a rough guide, so the individual comparisons are shown as well.

**RQ3.** The model is package power as a function of busy logical CPUs `n`:

```
P(n) = idle + span * (1 - exp(-n / scale))
```

`idle` is measured. `span` and `scale` are fitted on all kernels except the one being predicted. If a kernel exists in Rust and Python, both are held out. The predicted energy ratio is `P(n2) / P(n1) / speedup`.

The score is the share of correct signs among comparisons whose verdict is *agrees* or *diverges*, with the faster version always compared to the slower one. Found divergences, false alarms and the mean absolute log error are reported too. The rule to beat predicts `1 / speedup`, so it can never find a divergence.

The speedup and CPU use come from the measured runs. The test is about power, not about predicting speed.

---

## 8. What would count against the idea

- No divergence outside the waiting pattern would mean that energy follows time for ordinary optimisations on this laptop.
- A model that does not beat the simple rule would mean that active cores are not enough to predict the sign.
- No change in the reduced state would mean that the power limit is not what hides differences here.

Each of these would be reported as the result.

---

## 9. What the pilot changed

The pilot (`results/pilot/`) made 5 blocks after a warm-up with the settings above and the earlier exclusion rule. Its runs are not part of the main analysis.

- **Runs and margin.** The standard deviation of a paired log energy ratio had a median of 0.045 and a 90th percentile of 0.097 over the 90 default comparisons (`pair_noise` in `results/pilot/summary.json`). With 30 blocks that gives 95% intervals of about ±1.7% and ±3.6%. This is enough for a 5% margin in most comparisons, so both planned values stay.
- **Exclusion rule.** The draft dropped a run when other processes used more than 5% of the CPU *during* it. That marked 331 of 1,165 attempts as disturbed, and 327 of them were `primes_py`, `triad` or `mandel`, mostly with many workers. Per-process CPU times, looked at once and not saved, showed that the workloads caused this load. The virus scanner checks each process that `primes_py` starts, and Windows itself works to create threads and handle interrupts. The rule therefore removed runs because of their configuration. The machine is now checked before each run instead.
- **What was seen.** The pilot's verdicts and predictor score were visible before this version was written. The questions, workloads, comparisons, tests and prediction model were not changed afterwards.

---

## 10. Changes after the main run started

None.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
