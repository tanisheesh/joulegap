<p align="center"><img src="docs/assets/logo.svg" width="64" height="64" alt="joulegap logo"></p>

<h1 align="center">joulegap</h1>

<p align="center">
  <strong>Measure when making code faster also saves energy, when it does not, and predict which case you are in.</strong>
</p>

<p align="center">
  <a href="https://joulegap.tanisheesh.in"><strong>Live Demo</strong></a> ·
  <a href="https://joulegap.tanisheesh.in/api-docs">API Docs</a> ·
  <a href="docs/USAGE.md">Usage</a> ·
  <a href="docs/PROTOCOL.md">Protocol</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="docs/SETUP.md">Setup</a> ·
  <a href="docs/DECISIONS.md">Decisions</a>
</p>

<p align="center">
  <a href="https://github.com/tanisheesh/joulegap/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/tanisheesh/joulegap/ci.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI" alt="CI"></a>
  <a href="https://github.com/tanisheesh/joulegap/actions/workflows/codeql.yml"><img src="https://img.shields.io/github/actions/workflow/status/tanisheesh/joulegap/codeql.yml?branch=main&style=flat-square&logo=github&logoColor=white&label=CodeQL" alt="CodeQL"></a>
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Rust-000000?style=flat-square&logo=rust&logoColor=white" alt="Rust">
  <img src="https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white" alt="NumPy">
  <img src="https://img.shields.io/badge/SciPy-8CAAE6?style=flat-square&logo=scipy&logoColor=white" alt="SciPy">
  <img src="https://img.shields.io/badge/Polars-CD792C?style=flat-square&logo=polars&logoColor=white" alt="Polars">
  <img src="https://img.shields.io/badge/Next.js-000000?style=flat-square&logo=next.js&logoColor=white" alt="Next.js">
  <img src="https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white" alt="TypeScript">
  <img src="https://img.shields.io/badge/License-GPL--3.0-257de0?style=flat-square" alt="License">
  <a href="https://github.com/sponsors/tanisheesh"><img src="https://img.shields.io/badge/Sponsor-GitHub_Sponsors-EA4AAA?style=flat-square&logo=githubsponsors&logoColor=white" alt="Sponsor"></a>
  <a href="https://buymeacoffee.com/tanisheesh"><img src="https://img.shields.io/badge/Buy_Me_a_Coffee-FFDD00?style=flat-square&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee"></a>
  <img src="https://komarev.com/ghpvc/?username=tanisheesh-joulegap&style=flat-square&color=06b6d4&label=views" alt="Views">
</p>

---

## What is joulegap?

Energy is power times time. A faster version of a program therefore uses more energy exactly when its power goes up by a larger factor than its speed. joulegap measures both factors for two versions of a program and says whether the energy change is real, absent or undecided.

It is also a study. Thirteen workloads in Rust and Python cover six common optimisation patterns, and a small model tries to predict the energy change from speedup and CPU use alone.

> **Live demo →** [joulegap.tanisheesh.in](https://joulegap.tanisheesh.in) shows every comparison in a chart and places your own speedup in it.

---

## What you get

- **`joulegap doctor`** checks that the machine is quiet and stable enough to measure.
- **`joulegap compare`** runs two commands in random order and gives speedup, power ratio, energy ratio and a verdict.
- **`joulegap profile`** estimates the energy used by each function of a Python script.
- **`joulegap experiment`** and **`joulegap report`** repeat the study and rebuild every table and figure.

On Windows it reads the processor's own energy counters without administrator rights or an extra driver.

---

## Results

One laptop (AMD Ryzen 5 5625U, Windows 11), 90 comparisons, 30 runs each. Ratios are new version over old, for the whole processor package.

![Speedup against power ratio for six patterns](docs/figures/map.png)

- **Energy mostly followed time.** Time and energy moved in the same direction in 84 of 90 comparisons.
- **Waiting was the exception.** Spinning instead of sleeping reacted faster but used more energy in 4 of 6 comparisons, up to 2.6 times as much.
- **Outside waiting, power barely moved.** Power ratios stayed between 0.95 and 1.19, because one busy core already drew almost as much as twelve threads.
- **More workers could be slower and cost more.** All 25 changes outside waiting that ran slower also used more energy. More than half were runs on the smallest task size.
- **The predictor helped only for waiting.** It got 87 of 88 signs right, against 84 for "energy follows time". Outside waiting the simple rule was right 82 of 82 times and the model 81.
- **The power limit question stays open.** With boost turned off, extra workers raised power more, but spinning raised it less. The planned overall estimate is inconclusive.

The [paper draft](docs/paper/draft.md) has the numbers with intervals. The raw runs are in [`results/main`](results/main).

---

## Limits

- All conclusions come from one laptop with a low power limit.
- The counters cover the processor package. Disk and screen are not included, and memory probably is not.
- The counters update about once per millisecond, so very short functions cannot be measured.

---

## Stack

| Layer | Tech |
|---|---|
| Tool and analysis | Python · NumPy · SciPy · Polars · Matplotlib |
| Workloads | Rust · Python |
| Energy counters | Windows Energy Meter Interface · Linux powercap |
| Website | Next.js · TypeScript · Tailwind CSS · Vercel |
| Quality | pytest · mypy · Ruff · Clippy · Vitest · Playwright · axe |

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
| [Setup](docs/SETUP.md) | Install from source, run the checks, repeat the study, run the website |
| [Release](docs/DEPLOY.md) | How a release is made and how the website is deployed |
| [PRD](docs/PRD.md) | Goals, requirements and limits of scope |
| [Research plan](docs/research/RESEARCH.md) | The original plan |
| [Sources](docs/research/SOURCES.md) | Papers read and searches made |
| [Accessibility](ACCESSIBILITY.md) | Accessibility of the website |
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
