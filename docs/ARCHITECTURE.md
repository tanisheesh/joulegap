# joulegap: Architecture

How the parts fit together, what is measured when, and what is saved.

---

## 1. Stack

| Layer | Technology | Notes |
|---|---|---|
| Tool | Python, typed | `ruff` and `mypy --strict` |
| Kernels | Rust | One binary, pinned worker threads |
| Meter | Windows EMI through `ctypes`, Linux powercap, fake backend | No kernel driver |
| Analysis | Polars, NumPy, SciPy, Matplotlib | Reads saved runs only |
| Storage | JSON Lines while running, Parquet and CSV for results | Append-only log |
| Website | Next.js, TypeScript, Tailwind CSS, on Vercel | Static pages, no database |

---

## 2. Components

```mermaid
flowchart LR
  M[meter] --> R[runner]
  W[workloads: Rust and Python] --> R
  X[experiment: plan and resume] --> R
  R --> S[(runs.jsonl)]
  S --> A[analysis: ratios, tests, verdicts]
  A --> F[tables and figures]
  A --> P[predictor]
  M --> C[compare]
  M --> D[doctor]
  M --> Q[profile]
```

```text
src/joulegap/
  meter/         energy counters behind one interface
  system.py      CPU load, mains power, sensors, machine details
  power_plan.py  temporary processor limit with guaranteed restore
  runner.py      one measured run
  stats.py       ratios, bootstrap, equivalence, verdicts
  doctor.py      is this machine fit to measure?
  compare.py     two commands against each other
  validate.py    meter check from idle to full load
  experiment/    design, calibration, order, storage, execution
  analysis/      loading, outcomes, predictor, figures, report
  profile/       stack sampling and energy attribution
  workloads/     Python kernels
rust/            Rust kernels
web/             website
  scripts/       writes results/main to src/data/results.json
  src/app/       pages and routes
  src/components/ building blocks (ui) and parts of this site (features)
  src/lib/       numbers, chart geometry, site details
```

The website has one API route. `GET /api/health` returns `200` with `{"status": "ok", "service", "uptimeSeconds", "timestamp", "checks"}` and is never cached. Its description is at `/api/openapi.json` and `/api-docs`.

---

## 3. One measured run

```mermaid
sequenceDiagram
  participant R as runner
  participant W as workload
  participant M as package counter
  R->>W: start process
  W->>W: allocate and fill data
  W-->>R: READY pid
  R->>M: read
  R->>W: GO
  W->>W: timed work
  W-->>R: DONE elapsed time, child CPU time
  R->>M: read
  R->>W: newline
  W-->>R: SUM checksum
```

- Start-up, imports and data creation happen before the window.
- Only the package channel is read right at the edges. The per-core channels take several milliseconds in total to refresh, so they are read just outside.
- Time comes from the workload. Energy and its clock come from the counter.
- Background CPU is the machine's busy time minus the workload's own CPU time. It includes what the system does for the workload, so it is recorded but does not decide which runs count.

---

## 4. The study

1. **Calibrate.** Find the number of work units that makes each configuration run for the target time.
2. **Plan.** Each block holds every configuration once, in random order, plus an idle sample. Power states are separate segments of a block, also in random order.
3. **Run.** Append each attempt to `runs.jsonl`. A run starts only once the machine is quiet. Attempts that never got a quiet start, or ran on battery, are repeated at the end of the segment.
4. **Report.** Drop block 0, pair variants by block, compute ratios and verdicts, fit the predictor, draw figures.

The plan depends only on the design and the seed. After an interruption the same plan is rebuilt and finished runs are skipped.

---

## 5. Saved files

| File | Content |
|---|---|
| `results/validation.json` | Meter check from idle to full load |
| `results/<study>/study.json` | Settings, unit counts, machine, power plan, commit |
| `results/<study>/runs.jsonl` | Every attempt, including failed and disturbed ones |
| `results/<study>/runs.parquet` | The same attempts as a table |
| `results/<study>/comparisons.csv` | Ratios, intervals, corrected p-values and verdicts |
| `results/<study>/predictions.csv` | Predicted and measured energy ratios |
| `results/<study>/variation.csv`, `exclusions.csv`, `summary.json` | Noise per configuration, dropped attempts, headline counts |

---

## 6. Statistics

- Ratios are geometric means of paired per-block ratios with 95% bootstrap intervals.
- A verdict needs a corrected test. Equivalence means that the ratio is shown to be within the margin.
- The predictor models package power as a curve that rises with busy CPUs and levels off. It is fitted without the kernel it predicts, in either language.

---

## 7. Safety and failure handling

| Failure | Behaviour |
|---|---|
| Workload hangs | Killed with its children after the timeout, recorded as failed |
| Crash while the processor limit is active | Plan restored in a `finally` block. A state file lets `restore-power` repair a hard stop |
| Counter overflow | Handled for Linux powercap, whose counters wrap |
| Laptop would go to sleep | Sleep is blocked while the study runs |

Commands are started from an argument list, never through a shell. Nothing uses the network.

---

## 8. Limits

| Limit | Consequence |
|---|---|
| The counter updates about once per millisecond | Short regions are not measured directly |
| Package energy only | Disk and screen are invisible, memory probably too |
| Readings may be modelled rather than measured | Ratios are more trustworthy than absolute joules |
| The profiler samples Python stacks | Time in native code is charged to the Python function that called it |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
