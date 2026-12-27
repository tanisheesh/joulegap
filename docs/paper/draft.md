# When Does Faster Code Use Less Energy? Power, Speedup and Equivalence on a Power-Limited Laptop

**Tanish Poddar** · Draft, not peer reviewed

---

## Abstract

*To be written after the main run. It will say that all results come from one laptop.*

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

*The main run has not been made yet.*

---

## 5. Threats to validity

**One machine.** All results come from one laptop. Its low power limit is likely to matter for them. They should not be carried over to servers or desktops.

**Power plan.** The laptop's plan keeps the processor at a high minimum state. Idle and lightly loaded power may be higher than with default settings, which would make power ratios smaller.

**The counter.** We did not compare it with a wall-power meter. If readings are modelled, as on an older AMD server [10], differences caused by data or memory traffic may be missing. Memory energy is probably not visible, so memory-bound comparisons show only the processor's side.

**Background load.** The machine runs a normal desktop system. We wait for a quiet machine before each run and record background load, but cannot remove it. Some of it is caused by the workload, such as virus scans of new processes. That energy is counted as part of the run.

**Steady state.** Runs last about two seconds with a short pause between them. Short bursts can draw more power than the sustained limit allows, and they are not covered.

**Small kernels.** The workloads are controlled examples. Real programs mix patterns.

**Equivalence margin.** The 5% margin is a choice. A different margin moves comparisons between "equivalent" and "inconclusive".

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
