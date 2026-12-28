<p align="center"><img src="docs/assets/logo.svg" width="64" height="64" alt="joulegap logo"></p>

<h1 align="center">joulegap</h1>

<p align="center">
  <strong>Measure when making code faster also saves energy, when it does not, and predict which case you are in.</strong>
</p>

<p align="center">
  <a href="https://joulegap.tanisheesh.in"><strong>Live Demo</strong></a> ·
  <a href="https://joulegap.tanisheesh.in/api-docs">API Docs</a> ·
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
  <a href="https://doi.org/10.5281/zenodo.25711630"><img src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25711630-024DAD?style=flat-square&logo=zenodo&logoColor=white" alt="DOI"></a>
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

## Demo

<p align="center">
  <a href="https://joulegap.tanisheesh.in/#video"><img src="web/public/joulegap-demo.jpg" width="720" alt="Watch the 23 second demo: 84 of 90 changes agree, 4 are faster but use more energy"></a>
</p>

Music in the video: "Happy Beats / Business Moves Vol. 12" by Sascha Ende, [ende.app](https://ende.app/en), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), shortened.

---

## Posts about this project

Find the blog post and the other posts about joulegap here:

<p align="center">
  <a href="https://dev.to/tanisheesh/faster-code-used-less-energy-in-most-of-my-90-tests-spinning-instead-of-sleeping-was-the-exception-53gi"><img src="https://img.shields.io/badge/DEV-0A0A0A?style=flat-square&logo=devdotto&logoColor=white" alt="DEV"></a>
  <a href="https://www.linkedin.com/feed/update/urn:li:share:7543244444175847424"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square" alt="LinkedIn"></a>
  <a href="https://x.com/tanisheeshh/status/2137494266293493850"><img src="https://img.shields.io/badge/X-000000?style=flat-square&logo=x&logoColor=white" alt="X"></a>
  <a href="https://www.threads.com/@tanisheesh/post/DhfKw-aEXXd"><img src="https://img.shields.io/badge/Threads-000000?style=flat-square&logo=threads&logoColor=white" alt="Threads"></a>
  <a href="https://bsky.app/profile/tanisheesh.bsky.social/post/3n5psqko26w2p"><img src="https://img.shields.io/badge/Bluesky-0285FF?style=flat-square&logo=bluesky&logoColor=white" alt="Bluesky"></a>
  <a href="https://mastodon.social/@tanisheesh/117863192680258900"><img src="https://img.shields.io/badge/Mastodon-6364FF?style=flat-square&logo=mastodon&logoColor=white" alt="Mastodon"></a>
  <a href="https://www.reddit.com/user/tanisheesh/comments/1yvhbf2"><img src="https://img.shields.io/badge/Reddit-FF4500?style=flat-square&logo=reddit&logoColor=white" alt="Reddit"></a>
</p>

---

## What you get

- **`joulegap doctor`** checks that the machine is quiet and stable enough to measure.
- **`joulegap compare`** runs two commands in random order and gives speedup, power ratio, energy ratio and a verdict.
- **`joulegap profile`** estimates the energy used by each function of a Python script.
- **`joulegap experiment`** and **`joulegap report`** repeat the study and rebuild every table and figure.

On Windows it reads the processor's own energy counters without administrator rights or an extra driver.

---

## By the numbers

One laptop (AMD Ryzen 5 5625U, Windows 11). Ratios are new version over old, for the whole processor package.

| Metric | Value | Source |
|---|---|---|
| Comparisons | 90 across 6 patterns, 30 paired runs each | [`study.json`](results/main/study.json), [`comparisons.csv`](results/main/comparisons.csv) |
| Time and energy moved the same way | 84 of 90 | [`summary.json`](results/main/summary.json) |
| Faster but used more energy | 4 of 90, all of them spinning instead of sleeping, up to 2.6 times the energy | [`comparisons.csv`](results/main/comparisons.csv) |
| Power ratio outside waiting | 0.95 to 1.19 | [`summary.json`](results/main/summary.json) |
| Slower and used more energy, outside waiting | All 25 changes that ran slower, and all of them added workers | [`summary.json`](results/main/summary.json) |
| Signs predicted on unseen kernels | 87 of 88, against 84 for "energy follows time". Outside waiting 81 against 82 | [`summary.json`](results/main/summary.json) |
| Effect of the power limit | Inconclusive | [`summary.json`](results/main/summary.json) |

![Speedup against power ratio for six patterns](docs/figures/map.png)

The [paper](https://joulegap.tanisheesh.in/paper), a preprint, has the numbers with intervals. The raw runs are in [`results/main`](results/main).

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

**What would you improve next?**
Repeat the study on a second machine without a tight power limit, and check the counter against a wall-power meter. Until then every conclusion rests on one laptop.

---

## Citation

If you use the results, please cite the paper, and for the tool the software:

```bibtex
@misc{tanisheesh_joulegap_paper,
  author    = "Poddar, Tanish",
  title     = "When Does Faster Code Use Less Energy? Power, Speedup and Equivalence on a Power-Limited Laptop",
  year      = "2026",
  publisher = "Zenodo",
  doi       = "10.5281/zenodo.25711729",
  url       = "https://doi.org/10.5281/zenodo.25711729",
  note      = "Preprint"
}

@software{tanisheesh_joulegap,
  author    = "Poddar, Tanish",
  title     = "joulegap",
  year      = "2026",
  publisher = "Zenodo",
  doi       = "10.5281/zenodo.25711630",
  url       = "https://doi.org/10.5281/zenodo.25711630"
}
```

---

## Docs

| Document | Description |
|---|---|
| [PRD](docs/PRD.md) | Problem, acceptance criteria, edge cases, cost and success metrics |
| [Architecture](docs/ARCHITECTURE.md) | Components, measurement sequence, saved files, API and limits |
| [Decisions](docs/DECISIONS.md) | Choices, trade-offs, reversal triggers and dependency licences |
| [Protocol](docs/PROTOCOL.md) | Study rules, fixed before the main run |
| [Usage](docs/USAGE.md) | Commands, examples and exit codes |
| [Setup](docs/SETUP.md) | Install from source, run the checks, repeat the study, run the website |
| [Deploy](docs/DEPLOY.md) | Hosting, releases, smoke checks, rollback and incident steps |
| [Sources](docs/research/SOURCES.md) | Papers read and searches made |
| [Contributing](CONTRIBUTING.md) | Workflow, checks and commit style |
| [Changelog](CHANGELOG.md) | Release history |
| [Security](SECURITY.md) | How to report a vulnerability, and automatic controls |
| [Accessibility](ACCESSIBILITY.md) | Accessibility of the website |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
