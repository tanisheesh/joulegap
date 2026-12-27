# joulegap: Product Requirements Document

| Field | Value |
|---|---|
| **Status** | 1.0.0, not yet published |
| **Owner** | Tanish Poddar |
| **One-liner** | Measure when making code faster also saves energy, when it does not, and predict which case you are in |

---

## 1. Problem

Developers usually optimise for time and assume that energy follows. Energy is power times time, so that holds only while power stays put. A faster version uses more energy exactly when its power ratio is larger than its speedup. Published studies disagree on how often this happens, and checking it on your own code takes care: background load, warm-up and noise can all be larger than the effect.

| Dimension | Without joulegap | With joulegap |
|---|---|---|
| Checking a machine | By hand, or not at all | `joulegap doctor` tests meter, power, load and stability |
| Comparing two versions | One run each, read two numbers | Random order, intervals and a verdict |
| "No difference" | Read from a non-significant test | Shown with an equivalence test |

---

## 2. Goals

1. `doctor`, `compare` and `profile` work on a Windows laptop with no administrator rights and no added driver.
2. The study covers six patterns and gives every comparison an interval and a verdict.
3. A predictor is tested on workloads it was not fitted on, against the rule "energy follows time".
4. Every published number can be rebuilt from saved runs with one command.
5. Tests pass on a machine that has no energy meter.

---

## 3. Non-Goals

- **Optimising code automatically.** The project asks when a change pays, not how to make it.
- **Energy per function below a millisecond.** The counters are too slow for it.
- **Whole-computer energy.** The counters cover the processor package only.
- **Claims about other machines.** The study runs on one laptop.

---

## 4. Users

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

## 7. Edge Cases & Failures

| Scenario | Behaviour |
|---|---|
| No energy meter | Clear message, exit code 2 |
| Laptop unplugged during the study | Pauses until the charger is back |
| Workload crashes or hangs | Recorded as failed with its error, child processes stopped |
| Study restarted with other settings | Refused, so that two designs are never mixed |
| Interrupted while the power plan is changed | `joulegap restore-power` puts the plan back |

---

## 8. Non-Functional Requirements

- **Safety:** no kernel driver, no firmware or voltage changes, no administrator rights.
- **Privacy:** no network access. Machine details are limited to what affects the measurement.
- **Reproducibility:** locked dependencies, fixed seeds, raw runs kept.
- **Cost:** none. The study needs only several hours of an idle laptop.

---

## 9. Risks

| Risk | Response |
|---|---|
| Energy follows time everywhere | Still a useful result, because equivalence is tested directly |
| The package power limit hides differences | Repeat part of the study in a reduced processor state |
| One laptop is weak evidence | Say so in the abstract, and make the study easy to repeat |

---

## 10. Later

- Results from more machines, including one without a tight power limit.
- A comparison with a wall-power meter.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
