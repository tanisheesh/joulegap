# joulegap: Product Requirements Document

| Field | Value |
|---|---|
| **Status** | Live. Version 1.0 is not tagged yet |
| **Owner** | Tanish Poddar |
| **Live URL** | [joulegap.tanisheesh.in](https://joulegap.tanisheesh.in) |
| **One-liner** | Measure when making code faster also saves energy, when it does not, and predict which case you are in |

---

## 1. Problem & Quantified Impact

Developers usually optimise for time and assume that energy follows. Energy is power times time, so that holds only while power stays put. A faster version uses more energy exactly when its power ratio is larger than its speedup. Published studies disagree on how often this happens, and checking it on your own code takes care: background load, warm-up and noise can all be larger than the effect.

| Dimension | Without joulegap | With joulegap |
|---|---|---|
| Checking a machine | By hand, or not at all | `joulegap doctor` tests meter, power, load and stability |
| Comparing two versions | One run each, read two numbers | Random order, intervals and a verdict |
| "No difference" | Read from a non-significant test | Shown with an equivalence test, 5% margin |
| Assuming that energy follows time | Wrong direction in 4 of the 90 measured comparisons, by up to 2.6 times | The verdict "diverges" names them |
| Repeating a study | Settings and raw runs often missing | One command rebuilds every table from 4,809 logged attempts |

---

## 2. Goals (MVP)

1. `doctor`, `compare` and `profile` work on a Windows laptop with no administrator rights and no added driver.
2. The study covers six patterns and gives every comparison an interval and a verdict.
3. A predictor is tested on workloads it was not fitted on, against the rule "energy follows time".
4. Every published number can be rebuilt from saved runs with one command.
5. Tests pass on a machine that has no energy meter.

---

## 3. Non-Goals (Explicit Scope Cuts)

- **Optimising code automatically.** The project asks when a change pays, not how to make it.
- **Energy per function below a millisecond.** The counters are too slow for it.
- **Whole-computer energy.** The counters cover the processor package only.
- **Claims about other machines.** The study runs on one laptop. A second machine would change this.

---

## 4. Users & Personas

**Primary:** performance engineers and researchers who want to know whether an optimisation also saves energy.

**Secondary:** people who want to repeat the study on another machine.

---

## 5. User Stories & Acceptance Criteria

### Story 1: Is my machine ready?
- **Given** a plugged-in, quiet laptop, **when** I run `joulegap doctor`, **then** all checks pass and the exit code is 0.
- **Given** a busy laptop, **when** I run it, **then** the failed check is named with its value and limit, and the exit code is 1.

### Story 2: Which version uses less energy?
- **Given** two commands, **when** I run `joulegap compare -- A -- B`, **then** I get speedup, power ratio, energy ratio, 95% intervals and a verdict.
- **Given** noisy data, **then** the verdict is "inconclusive" and never "equal".
- **Given** a command that fails, **then** the comparison stops with its error and the exit code is 2.

### Story 3: Which function uses the energy?
- **Given** a Python script, **when** I run `joulegap profile script.py`, **then** I get estimated energy per function.
- **Given** a function that ran for less than the minimum time, **then** it is not given a number.

### Story 4: Repeat the study
- **Given** an interrupted run, **when** I start the same command, **then** it continues without repeating finished runs.

---

## 6. Functional Requirements

### 6.1 Measurement
- Read the package counter directly before and after the measured region.
- Record background CPU, mains power, temperature and processor performance for every run.
- Wait for a quiet machine before each run. Repeat a run that did not get one or was on battery, up to three attempts, and keep every attempt in the log.

### 6.2 Study
- Randomise the order within blocks from a saved seed and discard the first block.
- Save settings, software versions, machine details, power plan and commit with the results.
- Restore the user's power plan after the reduced state, including after an error.

### 6.3 Analysis
- Pair runs by block and give bootstrap intervals for time, power and energy ratios.
- Test for difference and for equivalence, both corrected for the number of comparisons.
- Report total package energy first and label idle-adjusted energy.

---

## 7. Edge-Case & Failure Behavior Matrix

| Scenario | Behaviour |
|---|---|
| No energy meter | Clear message, exit code 2 |
| Other programs are busy during `compare` | Warning above the verdict |
| Impossible option or output that cannot be written | Refused before anything is measured |
| Study with different checksums for the same work | The report stops and names the workload |
| Laptop unplugged during the study | Pauses until the charger is back |
| Workload crashes or hangs | Recorded as failed with its error, child processes stopped |
| Study restarted with other settings | Refused, so that two designs are never mixed |
| Same study started twice at once | The second one is refused |
| Interrupted while the power plan is changed | `joulegap restore-power` puts the plan back |

---

## 8. Non-Functional Requirements & Budgets

- **Safety:** no kernel driver, no firmware or voltage changes, no administrator rights.
- **Privacy:** no network access. Machine details are limited to what affects the measurement.
- **Reproducibility:** locked dependencies, fixed seeds, raw runs kept.
- **Time limits:** 60 s for a study run, 600 s for a `compare` run. Both stop the program and its children.
- **Website:** WCAG 2.1 AA, no sideways scrolling at 375 px and 1280 px, and all text readable without JavaScript.

---

## 9. Unit Economics & Quota Budget

joulegap calls no paid service and no language model. Its cost is time on an idle laptop.

| Resource | Limit | Measured use | Note |
|---|---|---|---|
| Laptop time | None | 4.4 hours for the full study, about 2 s per run | A stopped study continues where it was |
| Disk | None | 3 MB for the results of the full study | Runs, tables and settings |
| GitHub Actions | Free for public repositories, 25 minutes per CI job | About 3 minutes per push | |
| Website | One small function, all pages static | No database and no stored data | Changes outside `web/` start no build |

---

## 10. Success Metrics & Instrumentation

| Metric | Target | Result | How measured |
|---|---|---|---|
| Runs lost in the main study | 0 failed | 0 failed, 4 disturbed and repeated | `results/main/exclusions.csv` |
| Decided comparisons | Most of 90 | 89 of 90 have a verdict, 1 is inconclusive | `results/main/summary.json` |
| Published numbers can be rebuilt | No difference | No difference | `joulegap report --study main`, then `git diff` |
| Website matches the results | Always | Checked in CI | `tests/test_web.py` |
| Accessibility | 0 violations of WCAG 2.1 A and AA | 0 | Playwright with axe in CI |

---

## 11. Risks, Assumptions & Open Questions

| Item | Impact | Mitigation / Status |
|---|---|---|
| Energy follows time everywhere | Medium | Did not happen for waiting. Equivalence is tested directly, so it would still be a result |
| The package power limit hides differences | High | Part of the study was repeated with boost off. The overall estimate is inconclusive |
| One laptop is weak evidence | High | Stated in the abstract. The study is easy to repeat |
| The counter may be modelled, not measured | Medium | Ratios are reported first. A wall-power meter is still missing |
| Does the predictor hold for other workloads? | Medium | Open. Its whole advantage came from one pattern |

---

## 12. Future Roadmap

- **More machines**, including one without a tight power limit. Needs the hardware.
- **A comparison with a wall-power meter.** Needs the meter.
- **Short tasks**, where the processor may exceed its sustained power limit. Needs a new way to start and stop the measurement.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
