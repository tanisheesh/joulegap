# When Does Faster Code Use Less Energy? Power, Speedup and Equivalence on a Power-Limited Laptop

**Tanish Poddar** · Draft, not peer reviewed

---

## Abstract

A faster program uses less energy unless its power rises by more than its speed. We measured how often that happens on one power-limited laptop. All results come from this single machine. Thirteen Rust and Python workloads cover six optimisation patterns in 90 comparisons, with 30 paired runs each and tests for both difference and equivalence. Time and processor energy moved in the same direction in 84 comparisons. In 4 the faster version used more energy, and all 4 replaced sleeping with spinning. Outside waiting, power ratios stayed between 0.95 and 1.19, because a single boosted core already drew almost the full power budget. A two-parameter model of power against busy cores predicted 87 of 88 signs on held-out kernels, against 84 for the rule that energy follows time. Its whole advantage came from the waiting pattern. Repeating three workloads with boost turned off made extra workers cost more power and spinning less, so the overall effect of the power limit remained inconclusive.

---

## 1. Problem

Energy is average power times time. For a baseline 1 and a variant 2 that do the same work,

```
E2 / E1 = (P2 / P1) / S,   with speedup S = t1 / t2
```

so a faster variant uses more energy exactly when its power ratio is larger than its speedup. This is arithmetic. What has to be measured is how large the power ratio gets for common optimisations, and whether it can be predicted without an energy meter.

We take the simplest view as the null hypothesis: energy follows time, and the power ratio is 1. We ask four questions.

- **RQ1.** For which optimisation patterns does the faster version use more energy, and by how much?
- **RQ2.** Does running at the processor's power limit shrink the divergence?
- **RQ3.** Can active cores and speedup predict the sign of the energy change on unseen workloads?
- **RQ4.** Where are time and energy equivalent within a set margin, rather than just not significantly different?

---

## 2. Related work

**Energy follows time.** Van Kempen et al. [1] revisit claims about the energy use of programming languages. With one pinned core at a fixed low frequency, power hardly differed between languages, so energy followed time. The number of active cores was the main driver of power on their server. Queiroz de Medeiros et al. [2] measured 900 C++ and 450 Java contest solutions and found energy close to linear in time. Rani et al. [3] found a strong correlation for optimised Matlab scripts, with some outliers.

**Energy does not always follow time.** Wang et al. [4] measured 68 types of Java refactoring and 481 real commits. Execution time explained energy changes in the controlled benchmark but only weakly in the commits, and neither metric-based classifiers nor a language model identified energy regressions reliably. Aneggi et al. [5] studied ten performance antipatterns in containers with one CPU. For several of them the processor was saturated and power stayed nearly constant.

**Parallelism.** Kambadur and Kim [6] ran 41 applications in 220 configurations. Going from 1 to 16 threads saved energy for all of them. Van Kempen et al. [1] report that doubling the cores on their server paid off if throughput rose by at least 13%.

**Power limits.** Hardware enforces a limit by lowering voltage and frequency. Zhang and Hoffmann [7] show that also choosing the number of cores and threads gives better performance under the same limit. Petoumenos et al. [8] find that using fewer threads is usually the better choice at low limits.

**Waiting.** Falsafi et al. [9] show that busy waiting costs power, but that the overhead of sleeping usually made sleeping locks less energy efficient. In their systems throughput and energy efficiency improved together.

**Measurement.** Schöne et al. [10] found that RAPL on an AMD Zen 2 server appeared to be modelled rather than measured and missed part of the memory energy. Diamond and Stoico [11] measured 0.25% to 46.75% extra time from existing tools that poll at 1 kHz. CodeGreen [12] already offers energy measurement at function level for several languages, so our profiler is an instrument and not a contribution.

**What this paper adds.** Each ingredient above is known. We measure six patterns side by side on one power-limited laptop, test for equivalence and not only for difference, repeat part of the study below the power limit, and test a two-parameter predictor on kernels it has not seen. The searches behind this section are listed in [SOURCES.md](../research/SOURCES.md). They were not a systematic review.

---

## 3. Method

The rules were written down before the main run. The [protocol](../PROTOCOL.md) has the full list.

**Machine.** An AMD Ryzen 5 5625U laptop with 6 cores and 12 threads, running Windows 11. Its power plan is measured as found. That plan holds the minimum processor state at 100%.

**Energy.** We read the processor's package energy counter through the Windows Energy Meter Interface. The package includes the integrated GPU and shared logic. It does not include disk or screen, and probably not memory.

**Workloads.** Thirteen workloads cover six patterns: degree of parallelism, use of sibling threads (SMT), waiting strategy, vectorisation, memory access order and allocation. Eight are in Rust and five in Python. Every variant of a workload does the same work and returns the same checksum. Each runs at three sizes, which gives 90 comparisons.

**A run.** The workload prepares its data, signals that it is ready and waits. The counter is read, the work runs, and the counter is read again. Start-up is not included. Work is scaled so that each run takes about two seconds, and results are per unit of work.

**Order.** Each block holds every configuration once in random order. The first block is discarded. A run starts once the whole machine has used at most 5% of the CPU for a second. Runs that never get such a start are repeated, and every attempt is kept in the log.

**Power states.** Three workloads are repeated with the processor limited to 99% of its nominal maximum, which turns boost off.

**Analysis.** Variant and baseline are paired by block. We report geometric mean ratios with 95% bootstrap intervals. Each comparison is tested for a difference and for equivalence within a 5% margin, with Holm's correction. The main measure is total package energy with nothing subtracted.

**Predictor.** Package power is modelled as `idle + span * (1 - exp(-n / scale))` for `n` busy logical CPUs. The two free parameters are fitted without the kernel being predicted, in either language. The rule to beat is that energy follows time.

---

## 4. Results

The main run took 4.4 hours. It made 4,809 attempts, of which 155 belong to the warm-up block. Four were disturbed and repeated, and none failed. Every comparison has all 30 pairs. Leaving out the 29 runs with a burst of background CPU changes no verdict.

### 4.1 The meter and the power limit

In the validation run, package power was 5.2 W when idle and 12.8 W with one busy worker (medians). It stayed at 12.75 W with 2, 4, 6 and 12 workers ([figure](../figures/validation.png)). In the main run the limit was higher. `mandel` drew 13.5 to 13.9 W with one worker and 14.8 to 15.3 W with twelve. One boosted core therefore leaves little room for power to rise.

### 4.2 RQ1: where energy and time diverge

![Speedup against power ratio](../figures/map.png)

| Pattern | Comparisons | Agree | Diverge | Equivalent energy | Inconclusive | Power ratios |
|---|---|---|---|---|---|---|
| Parallelism | 48 | 47 | 0 | 0 | 1 | 1.01 to 1.19 |
| SMT | 12 | 11 | 0 | 1 | 0 | 0.98 to 1.04 |
| Waiting | 6 | 2 | 4 | 0 | 0 | 2.01 to 2.81 |
| Vectorisation | 9 | 9 | 0 | 0 | 0 | 0.95 to 1.07 |
| Access order | 9 | 9 | 0 | 0 | 0 | 0.99 to 1.03 |
| Allocation | 6 | 6 | 0 | 0 | 0 | 0.99 to 1.02 |

"Agree" includes changes that made a program slower and used more energy.

**Waiting.** Spinning avoids the delay of waking up, so it finished sooner in every case. It also kept one core busy and drew 2.0 to 2.8 times the power.

| Workload | Wait | Speedup | Energy ratio (95% interval) | Verdict |
|---|---|---|---|---|
| `poll` | 0.1 ms | 5.23 | 0.39 (0.37 to 0.40) | agrees |
| `poll` | 1 ms | 1.72 | 1.36 (1.28 to 1.43) | diverges |
| `poll` | 5 ms | 1.07 | 2.33 (2.24 to 2.42) | diverges |
| `poll_py` | 0.1 ms | 4.70 | 0.45 (0.44 to 0.46) | agrees |
| `poll_py` | 1 ms | 1.73 | 1.55 (1.52 to 1.59) | diverges |
| `poll_py` | 5 ms | 1.08 | 2.60 (2.52 to 2.67) | diverges |

At 0.1 ms the wake-up delay is so long compared with the wait that spinning saved energy as well.

**Parallelism.** More workers did not always help. Outside waiting, 25 variants were slower than their baseline, and all 25 had an energy ratio above 1. For 23 of them both changes were significant. Fourteen of the 25 used the smallest task size. Twelve workers on the smallest `mandel` task ran 3.7 times slower and used 4.0 times the energy of one worker. On the largest task they were 5.9 times faster and used 0.19 times the energy.

**Idle-adjusted energy.** This second measure subtracts idle power from every run. It is not useful for waiting here. A sleeping workload drew about as much as the idle samples, or slightly less, so the baseline is close to zero and three ratios are undefined.

### 4.3 RQ2: turning boost off

![Energy ratios in both power states](../figures/power-limit.png)

The planned estimate is the mean change in the log power ratio over 33 comparisons. It is 0.21 with a 95% interval from −0.66 to 0.31, so the study does not show an overall effect in either direction.

The three workloads explain the wide interval. The following split was not planned. The log power ratio rose by 0.31 for `mandel` and 0.28 for `triad`, but fell by 0.66 for `poll`. Without boost, one `mandel` worker drew 4.9 to 5.0 W and twelve drew 8.6 to 9.9 W, so power could rise with the number of workers. Spinning became much cheaper, at 4.8 to 4.9 W instead of 12.5 to 12.9 W.

The extra power did not create new divergences. One comparison diverged (`poll` at 5 ms), against two of the same 33 in the default state. In one case, four workers on the largest `triad` took as long as one worker within the margin and used 15% more energy (interval 14% to 16%).

### 4.4 RQ3: predicting the sign

![Predicted and measured power ratios](../figures/predictor.png)

| Comparisons | Decided | Model: signs right | Rule: signs right | Model: mean absolute log error | Rule: mean absolute log error |
|---|---|---|---|---|---|
| All | 88 | 87 | 84 | 0.040 | 0.105 |
| Waiting | 6 | 6 | 2 | 0.110 | 0.873 |
| Other patterns | 82 | 81 | 82 | 0.035 | 0.050 |

The model found all 4 divergences and raised one false alarm, for `triad` with two workers at the largest size. The errors cover all 90 comparisons.

The split by pattern was not planned, but it matters. Every divergence comes from one kernel, written in two languages. Outside waiting there was nothing to find, and the model was slightly closer in size but no better in sign. This is weak evidence for the model as a general predictor.

### 4.5 RQ4: equivalence

Energy was equivalent within 5% in 1 of 90 comparisons: twelve instead of six workers on the smallest `lock` task. Equal energy is rare because most changes altered the time.

The power ratio was equivalent to 1 in 42 of 90 comparisons, which supports "energy follows time" for them. That covers 9 of 9 for access order, 5 of 6 for allocation, 10 of 12 for SMT, 4 of 9 for vectorisation, 14 of 48 for parallelism and none for waiting. With boost off it held in 4 of 33. In the other comparisons power was not shown to be equal. That does not mean the difference was large.

### 4.6 What it means

On this laptop, making ordinary code faster also saved energy. The advice that follows is narrow: avoid spinning for waits of a millisecond or more, and do not split small tasks over many workers. Both can be checked with a timer and a count of busy cores.

---

## 5. Threats to validity

**One machine.** All results come from one laptop. Its low power limit is likely to matter for them. They should not be carried over to servers or desktops.

**Power plan.** The laptop's plan keeps the processor at a high minimum state. Idle and lightly loaded power may be higher than with default settings, which would make power ratios smaller.

**The counter.** We did not compare it with a wall-power meter. If readings are modelled, as on an older AMD server [10], differences caused by data or memory traffic may be missing. Memory energy is probably not visible, so memory-bound comparisons show only the processor's side.

**Background load.** The machine runs a normal desktop system. We wait for a quiet machine before each run and record background load, but cannot remove it. Some of it is caused by the workload, such as virus scans of new processes. That energy is counted as part of the run.

**Steady state.** Runs last about two seconds with a short pause between them. Short bursts can draw more power than the sustained limit allows, and they are not covered.

**Small kernels.** The workloads are controlled examples. Real programs mix patterns.

**Equivalence margin.** The 5% margin is a choice. A different margin moves comparisons between "equivalent" and "inconclusive".

**Boost and the limit change together.** Turning boost off lowers the clock and also leaves the power limit out of reach. The study cannot separate the two.

**Waiting depends on the system.** The delay after a sleep comes from the Windows timer and scheduler. Another system would give other speedups for spinning, and so other verdicts.

**The limit moves.** Full-load power was about 12.75 W in the validation run and about 15 W in the main run. Pairing by block removes slow drift from the ratios, but absolute watts should not be compared between sessions.

**Predictor inputs.** Speedup and CPU use come from the same measured runs as the energy. The test shows whether power can be predicted, not whether speed can.

---

## 6. Data and code

The runs, tables and figures are in `results/` and `docs/figures/`. `joulegap report --study main` rebuilds them from the raw log.

---

## References

1. N. van Kempen et al. It's Not Easy Being Green: On the Energy Efficiency of Programming Languages. [arXiv:2410.05460](https://arxiv.org/abs/2410.05460)
2. S. Queiroz de Medeiros, M. Borges Nogueira, G. Quezado. Investigating the Energy Consumption of C++ and Java Solutions Mined from a Programming Contest Site. [arXiv:2412.14877](https://arxiv.org/abs/2412.14877)
3. P. Rani et al. Can We Make Code Green? Understanding Trade-Offs in LLMs vs. Human Code Optimizations. [arXiv:2503.20126](https://arxiv.org/abs/2503.20126)
4. H. Wang, H. Li, S. H. Tan. Understanding the Energy Impact of Software Refactoring. [arXiv:2608.06620](https://arxiv.org/abs/2608.06620)
5. Aneggi et al. Performance Antipatterns: Angel or Devil for Power Consumption? [arXiv:2602.12079](https://arxiv.org/abs/2602.12079)
6. M. Kambadur, M. A. Kim. An Experimental Survey of Energy Management Across the Stack. OOPSLA 2014. [doi:10.1145/2660193.2660196](https://doi.org/10.1145/2660193.2660196)
7. H. Zhang, H. Hoffmann. Maximizing Performance Under a Power Cap. ASPLOS 2016. [PDF](https://people.cs.uchicago.edu/~hankhoffmann/zhang-asplos2016.pdf)
8. P. Petoumenos et al. Power Capping: What Works, What Does Not. ICPADS 2015. [doi:10.1109/ICPADS.2015.72](https://doi.org/10.1109/ICPADS.2015.72)
9. B. Falsafi, R. Guerraoui, J. Picorel, V. Trigonakis. Unlocking Energy. USENIX ATC 2016. [USENIX](https://www.usenix.org/conference/atc16/technical-sessions/presentation/falsafi)
10. R. Schöne et al. Energy Efficiency Aspects of the AMD Zen 2 Architecture. [arXiv:2108.00808](https://arxiv.org/abs/2108.00808)
11. J. Diamond, V. Stoico. What Is the Cost of Energy Monitoring? EASE 2026. [arXiv:2604.26815](https://arxiv.org/abs/2604.26815)
12. S. Rajput. CodeGreen: Towards Improving Precision and Portability in Software Energy Measurement. [arXiv:2603.17924](https://arxiv.org/abs/2603.17924)

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
