<p align="center"><img src="docs/assets/logo.svg" width="64" height="64" alt="joulegap logo"></p>

<h1 align="center">joulegap</h1>

<p align="center">
  <strong>Measure when making code faster also saves energy, when it does not, and predict which case you are in.</strong>
</p>

<p align="center">
  <a href="docs/USAGE.md">Usage</a> ·
  <a href="docs/PROTOCOL.md">Protocol</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="docs/SETUP.md">Setup</a> ·
  <a href="docs/DECISIONS.md">Decisions</a>
</p>

<p align="center">
  <a href="https://github.com/tanisheesh/joulegap/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/tanisheesh/joulegap/ci.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI" alt="CI"></a>
  <a href="https://github.com/tanisheesh/joulegap/actions/workflows/codeql.yml"><img src="https://img.shields.io/github/actions/workflow/status/tanisheesh/joulegap/codeql.yml?branch=main&style=flat-square&logo=github&logoColor=white&label=CodeQL" alt="CodeQL"></a>
  <img src="https://img.shields.io/badge/License-GPL--3.0-257de0?style=flat-square" alt="License">
  <a href="https://github.com/sponsors/tanisheesh"><img src="https://img.shields.io/badge/Sponsor-GitHub_Sponsors-EA4AAA?style=flat-square&logo=githubsponsors&logoColor=white" alt="Sponsor"></a>
  <a href="https://buymeacoffee.com/tanisheesh"><img src="https://img.shields.io/badge/Buy_Me_a_Coffee-FFDD00?style=flat-square&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee"></a>
  <br>
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Rust-000000?style=flat-square&logo=rust&logoColor=white" alt="Rust">
  <img src="https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white" alt="NumPy">
  <img src="https://img.shields.io/badge/SciPy-8CAAE6?style=flat-square&logo=scipy&logoColor=white" alt="SciPy">
  <img src="https://img.shields.io/badge/Polars-CD792C?style=flat-square&logo=polars&logoColor=white" alt="Polars">
</p>

---

## What is joulegap?

Energy is power times time. A faster version of a program therefore uses more energy exactly when its power goes up by a larger factor than its speed. joulegap measures both factors for two versions of a program and says whether the energy change is real, absent or undecided.

It is also a study. Thirteen workloads in Rust and Python cover six common optimisation patterns, and a small model tries to predict the energy change from speedup and CPU use alone.

---

## What you get

- **`joulegap doctor`** checks that the machine is quiet and stable enough to measure.
- **`joulegap compare`** runs two commands in random order and gives speedup, power ratio, energy ratio and a verdict.
- **`joulegap profile`** estimates the energy used by each function of a Python script.
- **`joulegap experiment`** and **`joulegap report`** repeat the study and rebuild every table and figure.

On Windows it reads the processor's own energy counters without administrator rights or an extra driver.

---

## Results

The main run has not been made yet, so there are no results to report.

---

## Limits

- All conclusions come from one laptop with a low power limit.
- The counters cover the processor package. Disk and screen are not included, and memory probably is not.
- The counters update about once per millisecond, so very short functions cannot be measured.

---

## Live stats

<p align="center">
  <a href="https://github.com/tanisheesh/joulegap/blob/repo-traffic/history.json"><img src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Ftanisheesh%2Fjoulegap%2Frepo-traffic%2Fbadges%2Fviews.json&style=flat-square" alt="Views"></a>
  <a href="https://github.com/tanisheesh/joulegap/blob/repo-traffic/history.json"><img src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Ftanisheesh%2Fjoulegap%2Frepo-traffic%2Fbadges%2Fvisitors.json&style=flat-square" alt="Unique visitors (14 days)"></a>
  <a href="https://github.com/tanisheesh/joulegap/graphs/commit-activity"><img src="https://img.shields.io/github/commit-activity/m/tanisheesh/joulegap?style=flat-square&label=commits&color=2563EB" alt="Commits per month"></a>
</p>

---

## Stack

| Layer | Tech |
|---|---|
| Tool and analysis | Python · NumPy · SciPy · Polars · Matplotlib |
| Workloads | Rust · Python |
| Energy counters | Windows Energy Meter Interface · Linux powercap |
| Quality | pytest · mypy · Ruff · Clippy |

---

## Engineering Decisions

**Why not install a RAPL driver?**
The usual drivers run in the kernel and some have known security holes. Windows already offers the same counters to normal users.

**Why test for equivalence?**
A result that is not significant only means that the data could not decide. Saying "no difference" needs a test of its own.

**Why a model with two parameters?**
There are only thirteen workloads, and the model must predict kernels it has not seen. More parameters would fit noise.

More in [Decisions](docs/DECISIONS.md).

---

## Citation

GitHub's "Cite this repository" button uses [CITATION.cff](CITATION.cff).

```bibtex
@software{poddar_joulegap,
  author = "Poddar, Tanish",
  title  = "joulegap",
  year   = "2026",
  url    = "https://github.com/tanisheesh/joulegap"
}
```

---

## Docs

| Document | Description |
|---|---|
| [Usage](docs/USAGE.md) | Commands, examples and exit codes |
| [Protocol](docs/PROTOCOL.md) | Study rules, fixed before the main run |
| [Architecture](docs/ARCHITECTURE.md) | Components, measurement sequence and saved files |
| [Decisions](docs/DECISIONS.md) | Choices, trade-offs and dependency licences |
| [Setup](docs/SETUP.md) | Install from source, run the checks, repeat the study |
| [Release](docs/DEPLOY.md) | How a release is made |
| [PRD](docs/PRD.md) | Goals, requirements and limits of scope |
| [Research plan](docs/research/RESEARCH.md) | The original plan |
| [Sources](docs/research/SOURCES.md) | Papers read and searches made |
| [Contributing](CONTRIBUTING.md) | Workflow, checks and commit style |
| [Changelog](CHANGELOG.md) | Release history |
| [Security](SECURITY.md) | How to report a vulnerability |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
