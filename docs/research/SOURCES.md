# Sources and search log

What was read for this project, how much of it, and what it says that matters here. Only papers marked **read** may be cited in the paper draft.

## Papers

| Paper | Read | What matters here |
|---|---|---|
| van Kempen et al., [It's Not Easy Being Green](https://arxiv.org/abs/2410.05460) | Full text | With one pinned core, minimum frequency and turbo off, power was constant across languages, so energy followed time. Active cores were the main driver of power: `31 log2(cores) + 246` W on a 128-thread Xeon server, R² 0.72. Doubling cores there paid off if throughput rose by at least 13% |
| Aneggi et al., [Performance Antipatterns: Angel or Devil](https://arxiv.org/abs/2602.12079) | Full text | Ten antipatterns in one-CPU containers on an Intel laptop. Several reached CPU saturation, where power stayed nearly constant and further slowdown meant longer time, not higher power |
| Wang et al., [Energy Impact of Software Refactoring](https://arxiv.org/abs/2608.06620) | Abstract, conclusion | 68 refactoring types and 481 commits in Java. Execution time explained energy changes in the controlled benchmark but only weakly in real commits. Neither metric-based nor LLM predictors reliably found regressions |
| Rani et al., [Can We Make Code Green?](https://arxiv.org/abs/2503.20126) | Abstract, conclusion | 2,176 suggested optimisations for Matlab scripts. Time and energy correlated strongly, with some outliers |
| Queiroz de Medeiros et al., [C++ and Java contest solutions](https://arxiv.org/abs/2412.14877) | Abstract, conclusion | 900 C++ and 450 Java programs. Energy was close to linear in time |
| Falsafi et al., [Unlocking Energy](https://www.usenix.org/conference/atc16/technical-sessions/presentation/falsafi) | Abstract, introduction, conclusion | Busy waiting costs power, but the overhead of sleeping usually made sleeping locks less energy efficient. Throughput and energy efficiency went together for locks |
| Kambadur and Kim, [Energy Management Across the Stack](https://doi.org/10.1145/2660193.2660196) | Abstract, parallelism results, conclusion | 41 applications. Going from 1 to 16 threads saved energy for every one of them, 55% on average |
| Petoumenos et al., [Power Capping: What Works, What Does Not](https://doi.org/10.1109/ICPADS.2015.72) | Abstract, conclusion | RAPL capping works well at high limits; using fewer threads is usually better at low limits |
| Zhang and Hoffmann, [Maximizing Performance Under a Power Cap](https://people.cs.uchicago.edu/~hankhoffmann/zhang-asplos2016.pdf) | Abstract | Hardware capping changes only voltage and frequency; also choosing cores and threads performed 1.18 to 2.4 times better |
| Schöne et al., [Energy Efficiency Aspects of Zen 2](https://arxiv.org/abs/2108.00808) | Conclusion, RAPL section | On a Zen 2 server, RAPL values looked modelled rather than measured, missed part of memory energy, had no DRAM domain, and did not show data-dependent power. The authors call it unsuitable for optimising total energy |
| Diamond and Stoico, [Cost of Energy Monitoring](https://arxiv.org/abs/2604.26815) | Abstract, conclusion | Existing tools polling at 1 kHz added 0.25% to 46.75% time |
| Rajput, [CodeGreen](https://arxiv.org/abs/2603.17924) | Abstract, conclusion | Function-level energy measurement for several languages already exists |

`Silveira et al., Thread-Count Tuning for Carbon-Efficient Multicore HPC Applications (SSCAD 2026)` appears in RESEARCH.md as a search summary. Only its abstract could be reached, so it is not cited in the draft.

## Searches on 2026-12-24

1. Power cap effect on energy and performance of optimised or parallel software, package power limit, race to idle.
2. Predicting energy change from speedup and CPU use without a power meter; time as a proxy for energy.
3. Energy-optimal thread count below the time-optimal one.
4. Thread count under a processor power cap, concurrency throttling, RAPL.
5. Energy of spinning against blocking.

These were web searches, not a systematic review. They found prior work on every ingredient of this study: power as a function of active cores, saturation of power, thread choice under a cap, and time as a proxy. The draft therefore makes no claim to be first. What it adds is a set of measurements on one capped laptop, with equivalence tests and a held-out test of a simple predictor.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
