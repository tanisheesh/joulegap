# joulegap: Research and Build Plan

**One line:** Measure when making code faster also saves energy, when it does not, and predict which case you are in.

| Field | Value |
|---|---|
| Based on | `Energy-Aware Code Optimization — Project Explainer.md` |
| Profile (setup-toolkit) | Research / Academic, plus a CLI, so `docs/USAGE.md` applies |
| Package, CLI and repo name | `joulegap` (free on PyPI, no GitHub repo of that name on 2026-12-24) |
| Researched | 2026-12-24 |

Labels: **[verified]** means I read it at the source. **[abstract]** means I read only the abstract. **[measured]** means I ran it on this laptop. **[design]** is an untested proposal.

---

## 1. What changed from the explainer

| Explainer says | What I found | What to do |
|---|---|---|
| Energy and time often diverge | Contested. [van Kempen et al.](https://arxiv.org/abs/2410.05460) (ASE 2025) find that, once active cores and memory activity are controlled, language choice has no significant energy effect beyond execution time **[abstract]** | Treat "energy just follows time" as the null hypothesis and try to break it |
| Nobody has mapped the divergence | Parts are mapped. [Wang et al. 2026](https://arxiv.org/abs/2608.06620) study 68 Java refactoring types and 481 real commits. [Rani et al.](https://arxiv.org/abs/2503.20126) study 2,176 suggested Matlab optimisations. [Aneggi et al.](https://arxiv.org/abs/2602.12079) study ten performance antipatterns. Silveira et al. report that the energy-minimising thread count can be below the time-minimising one **[abstract or search summary]** | Claim a *predictive rule*, not the first map |
| GREENS is the next venue | [GREENS 2027](https://greensworkshop.github.io/) closed on 20 November 2026 (extended) **[verified]** | Aim for the following edition, probably late 2027 |
| RAPL works on any laptop | Works here, with limits (section 3) | Validate first, then experiment |
| Per-function energy from RAPL | RAPL reports the whole package, plus per-core on this CPU, at about 1 ms resolution. It does not see functions | Attribute by sampling and set a minimum duration |

## 2. The idea

Energy is average power times time, so for a baseline 1 and an optimised version 2:

```
E2 / E1 = (P2 / P1) / S        where S = t1 / t2 is the speedup
```

**A faster version uses more energy exactly when its power ratio is larger than its speedup.** That is arithmetic. The open questions are empirical: how large the power ratio gets for each kind of optimisation, and whether it can be predicted cheaply.

**The power-cap effect [measured, preliminary].** During my tests package power sat at 18.4 to 18.7 W whether about 30% or 100% of the CPU was busy. If the package is pinned at its limit, `P2/P1` is close to 1 and energy *must* track time. The same optimisation could therefore diverge on an uncapped machine and not on a capped laptop. My search did not surface work that makes this the central variable, though it was a short search.

### Research questions

1. **RQ1:** For which patterns does the faster version use more energy, and by how much?
2. **RQ2:** Does running at the power limit shrink the divergence?
3. **RQ3:** Can active cores, utilisation and speedup predict the sign of the energy change on unseen workloads?
4. **RQ4:** Where are time and energy equivalent within a set margin, rather than just "not significantly different"?

## 3. What this laptop can measure

Ryzen 5 5625U (Zen 3, 6 cores, 12 threads), Windows 11, 15 GB RAM.

| Finding | Status |
|---|---|
| Windows exposes RAPL through its Energy Meter Interface: one package channel and six per-core channels | **[measured]** |
| A normal user process can read it by `DeviceIoControl`; no extra driver installed, no admin prompt | **[measured]** |
| Counter updates about every 1.0 ms (761 updates seen in a second, on a busy machine) | **[measured]** |
| Pinning work to core 0 raised core 0 from 0.94 to 3.94 W; pinning to core 3 raised core 3 from 1.30 to 4.14 W | **[measured]** |
| True idle power and the low-load range | **Not measured.** Other jobs were using the CPU. Redo on a quiet machine |
| Accuracy against a wall meter | **Not measured** |
| RAPL inside WSL2 | Not available: no `/sys/class/powercap` **[measured]** |

EMI energy is in picowatt-hours (1 pWh = 3.6e-9 J) and EMI time is in 100 ns units.

**Limits to state in the paper.** The package figure includes the integrated GPU and uncore. Disk, screen and probably DRAM energy are not visible, so I/O patterns only show CPU-side cost. AMD's readings have known limitations ([Schöne et al.](https://arxiv.org/abs/2108.00808), Zen 2) **[abstract]**. Monitoring has a cost too: seven tools at 1 kHz added 0.25% to 46.75% time overhead ([Diamond and Stoico](https://arxiv.org/abs/2604.26815)) **[abstract]**.

**Plan B:** native Linux from a USB drive with `perf` or powercap. A second machine would also greatly strengthen the claims.

## 4. Patterns: six, then stop

| # | Pattern | Slow or baseline | Fast or variant | Expectation [design] |
|---|---|---|---|---|
| 1 | Degree of parallelism | 1 worker | 2, 4, 6, 12 workers | Diverges where scaling is poor |
| 2 | SMT use | 6 workers on 6 cores | 12 workers on 6 cores | Small speedup, unclear energy |
| 3 | Waiting strategy | Blocking wait | Busy polling | Lower latency, much more energy |
| 4 | Vectorisation | Scalar loop | SIMD or NumPy | Both improve |
| 5 | Memory access order | Column-wise | Row-wise or blocked | Both improve |
| 6 | Allocation churn | Allocate per item | Reuse buffers | Mostly follows time |

Patterns 4 to 6 are expected to agree. They matter as controls: a map containing only divergent cases is not a map.

## 5. Architecture and stack

```mermaid
flowchart LR
  M[meter: EMI on Windows, powercap on Linux] --> R[runner: warm-up, random order, cooldown]
  W[workloads: Rust and Python variants] --> R
  R --> S[(runs as Parquet)]
  S --> A[analysis: ratios, CIs, equivalence tests]
  A --> P[map + predictor]
  M --> F[profile: sampled function attribution]
```

| Part | Choice | Why |
|---|---|---|
| Tool and analysis | Python 3.12+, `polars` or `pandas`, `scipy` | Standard |
| Meter | `ctypes` to Win32 EMI, with a `Meter` protocol so Linux and a fake backend fit | No dependency on third-party kernel drivers |
| Workloads | Rust (already installed) for controlled kernels, Python/NumPy for the everyday case | Rust avoids interpreter noise |
| Sampling | Separate low-rate process, or before/after reads only | Keeps overhead small and measurable |
| Quality | `pytest`, `ruff`, `mypy --strict`, `cargo test`, `clippy` | Toolkit CI |

**CLI:** `joulegap doctor` (is this machine fit to measure?), `joulegap compare -- A -- B`, `joulegap profile script.py`, `joulegap experiment`, `joulegap report`.

**Function attribution.** Sample the stack, sum energy over intervals, and refuse to report a function with less than a set amount of accumulated time (start at 100 ms, about 100 counter updates). A sub-millisecond function must be looped.

[CodeGreen](https://arxiv.org/abs/2603.17924) already offers fine-grained multi-language energy measurement **[abstract]**. The profiler is therefore an instrument here, not the contribution.

## 6. Experiment design

- Plugged in, fixed power plan, other apps closed. `doctor` refuses to start when background CPU use is above a threshold.
- 30 runs per configuration, randomised order in blocks, warm-up discarded, cooldown between runs.
- Subtract nothing silently. Report total package energy first and idle-adjusted energy second, labelled.
- Bootstrap 95% intervals on time, power and energy ratios. TOST for equivalence with a margin fixed **before** the main run (suggest ±5%). Correct for multiple comparisons.
- Repeat a subset at two power states (default and a reduced processor limit) for RQ2. Save the user's power plan first and restore it afterwards, even on a crash.
- Hold out whole workloads, not random runs, when testing the predictor.

**Time budget:** 6 patterns × about 4 configurations × 3 input sizes × 30 runs × about 5 s is 10,800 s, so roughly 3 hours of machine time before cooldowns. The laptop must be left alone during it.

## 7. Phases

| Phase | Output | Exit check |
|---|---|---|
| 0 | Meter validated on a quiet machine | Idle well below load; repeat readings stable; package responds between idle and full load |
| 1 | Meter library, `doctor`, `compare` | Fake backend tests plus one real comparison |
| 2 | Six patterns, variants give identical results | Correctness tests pass |
| 3 | Pilot at 5 runs each | Variance known, margin and run count fixed in writing |
| 4 | Main run, analysis, predictor | All figures regenerate from raw data |
| 5 | `profile`, docs, paper draft | Limits section complete |

**Phase 0 is a gate.** If package power does not separate idle from load on a quiet machine, switch to Linux before building anything else.

## 8. Risks

| Risk | Response |
|---|---|
| Energy follows time everywhere | A publishable replication, provided equivalence is tested properly |
| Power cap hides every effect | That is RQ2. Test reduced loads and power states |
| One laptop is weak evidence | Say so. Ship the runner so others can add machines |
| Background jobs corrupt data | `doctor` gate, and record background CPU for every run |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
