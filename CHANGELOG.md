# Changelog

All notable changes to **joulegap** are documented here.

This format is based on [Keep a Changelog](https://keepachangelog.com), and versions have two numbers: `MAJOR.MINOR`, starting at `1.0`.

---

## [Unreleased]

### ✨ Added
- The paper as a [preprint](https://doi.org/10.5281/zenodo.25711729) and as a page on the website
- A demo video on the website

---

## [1.0] — 2026-12-28

### ✨ Added
- `doctor` checks whether a machine is fit to measure
- `compare` gives speedup, power ratio, energy ratio and a verdict for two commands
- `profile` estimates energy per Python function
- `validate` tests the energy meter from idle to full load
- `experiment` and `report` run the study and rebuild its tables and figures
- `restore-power` puts the power plan back after an interrupted study
- Thirteen workloads in Rust and Python that cover six optimisation patterns
- Results of the first full study, with raw runs, tables and figures
- Website with a chart of every comparison, built with Next.js from the saved results

### 🐛 Fixed
- `compare` starts programs given as a relative path with forward slashes on Windows
- The tests no longer wait for the charger when a laptop runs on battery
- Search engines can read the API reference of the website
- A study can no longer be resumed with a different meter, or started with runs longer than the timeout
- The same study can no longer run twice at once and record runs double
- `compare` counts every restart of the Linux energy counter during a long command
- `validate` uses the number of processors that the machine has
- `profile` refuses a machine with two processor packages on Windows, as the other commands do
- The power model accepts machines that draw more than 200 W
- `compare` warns when other programs are busy, because their power can reverse the verdict
- Impossible options and outputs that cannot be written are refused before anything is measured
- Damaged study files and locked output files give a message that names the file
- `profile` shows the message of `sys.exit`, the traceback of a failing script, and its report in every case
- `report` stops when runs of the same work returned different checksums
- The Rust kernels stop when a processor cannot be used, and accept more workers than parts
- The chart gives every kind of result its own shape and says when your change lies outside it

### 💀 Removed
- `runs.parquet`, which repeated `runs.jsonl`

### 👆 Dependencies
- Tested with Python 3.12 and 3.15

---

[Unreleased]: https://github.com/tanisheesh/joulegap/compare/v1.0...HEAD
[1.0]: https://github.com/tanisheesh/joulegap/releases/tag/v1.0

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
