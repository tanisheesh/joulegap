# joulegap: Architecture

How the parts fit together, what is measured when, and what is saved.

---

## 1. Stack & Runtime

| Layer | Technology | Notes |
|---|---|---|
| Tool | Python, typed | `ruff` and `mypy --strict` |
| Kernels | Rust | One binary, pinned worker threads |
| Meter | Windows EMI through `ctypes`, Linux powercap, fake backend | No kernel driver |
| Analysis | Polars, NumPy, SciPy, Matplotlib | Reads saved runs only |
| Storage | JSON Lines for runs, CSV and JSON for results | Append-only log |
| Website | Next.js, TypeScript, Tailwind CSS, on Vercel | Static pages, no database |

---

## 2. System Topology & Components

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
  options.py     limits for the numbers on the command line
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
  src/components/ building blocks and page shell (ui), parts of this site (features)
  src/lib/       numbers, chart geometry, site details
```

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
| `results/<study>/comparisons.csv` | Ratios, intervals, corrected p-values and verdicts |
| `results/<study>/predictions.csv` | Predicted and measured energy ratios |
| `results/<study>/variation.csv`, `exclusions.csv`, `summary.json` | Noise per configuration, dropped attempts, headline counts |

---

## 6. Statistics

- Ratios are geometric means of paired per-block ratios with 95% bootstrap intervals.
- A verdict needs a corrected test. Equivalence means that the ratio is shown to be within the margin.
- The predictor models package power as a curve that rises with busy CPUs and levels off. It is fitted without the kernel it predicts, in either language.

---

## 7. State, resuming and concurrency

- **Resuming:** the plan is a function of design and seed. A run is identified by its block, state and configuration, so a finished one is never repeated.
- **One study at a time:** runs are measured one after another. Two at once would add to each other's energy.
- **Mixed designs:** a study folder refuses settings that differ from the saved ones.
- **Caching on the website:** pages are static. `/api/openapi.json` and `/api-docs` are cached for 5 minutes and `/llms.txt` for an hour. `/api/health` is never cached.

---

## 8. API Contracts

The tool has no web API. The website has these routes, all public and read-only. None takes any input.

| Method | Route | Response |
|---|---|---|
| `GET` | `/api/health` | `200 { status: "ok", service, uptimeSeconds, timestamp, checks }`, or `503` with `status: "degraded"` |
| `GET` | `/api/openapi.json` | `200` with the OpenAPI 3.1 description |
| `GET` | `/api-docs` | `200` with the reference as a page |
| `GET` | `/paper`, `/paper.pdf` | `200` with the page and the PDF of the preprint |
| `GET` | `/llms.txt`, `/robots.txt`, `/sitemap.xml` | `200` with text for crawlers |
| `GET` | `/indexnow-key.txt` | `200` with the key, or `404` if none is set |

---

## 9. Security Controls

- **Secrets:** the tool has none. The website has one optional server variable, `INDEXNOW_KEY`, which is public by design.
- **Commands:** programs start from an argument list, never through a shell.
- **System changes:** only a temporary copy of the power plan. No driver, no firmware setting, no administrator rights.
- **Network:** the tool uses none.
- **Website input:** the form is evaluated in the browser. Nothing reaches a server.
- **HTTP headers:** `web/vercel.json` sets `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy` and `Strict-Transport-Security`. `web/next.config.ts` sets the content security policy. The script behind `/api-docs` is pinned to a version and checked by its hash.

---

## 10. Error Handling, Reliability & Observability

| Failure | Behaviour |
|---|---|
| Workload hangs | Killed with its children after 60 s, recorded as failed with its error |
| Machine is busy during `compare` | A warning above the verdict, from the CPU use between the runs |
| Machine is busy during a study | The run waits up to ten times for a quiet second, then is marked as disturbed and repeated |
| Crash while the processor limit is active | Plan restored in a `finally` block. A state file lets `restore-power` repair a hard stop |
| Counter overflow | Handled for Linux powercap, whose counters wrap |
| Laptop would go to sleep | Sleep is blocked while the study runs |

Every attempt is in `runs.jsonl` with its status, background CPU, temperature and clock. The website reports its state at `/api/health`, and the footer shows it.

---

## 11. Performance Budgets & Scale Ceilings

| Parameter | Value now | At 10 times the size | Next step |
|---|---|---|---|
| Study length | 90 comparisons with 30 runs in 4.4 hours | About two days of an idle laptop | Fewer sizes, or several machines |
| Run log | 4,809 attempts, read into memory at once | Still small | Read it in parts |
| Correction for many tests | Holm over 90 comparisons | Small effects end up inconclusive more often | Plan fewer comparisons per question |
| Chart on the website | 90 marks in one SVG | Marks overlap | Show one pattern at a time |

---

## 12. Measurement limits

| Limit | Consequence |
|---|---|
| The counter updates about once per millisecond | Short regions are not measured directly |
| Package energy only | Disk and screen are invisible, memory probably too |
| Readings may be modelled rather than measured | Ratios are more trustworthy than absolute joules |
| The profiler samples Python stacks | Time in native code is charged to the Python function that called it |

---

## 13. Explicit Scope Cuts

- **GPU energy:** other counters and other questions.
- **macOS:** no counter with the same meaning for normal users.
- **Accounts, uploads or a database on the website:** it shows one finished study.
- **Automatic code changes:** the project asks when a change pays.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
