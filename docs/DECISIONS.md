# Engineering Decisions: joulegap

Choices that shape the results, with what was given up. Numbers without a source file are from working notes on the development laptop and are not results.

---

## ADR-01: Read energy through Windows EMI

**Context:** The laptop runs Windows 11 on an AMD Ryzen 5 5625U. Its RAPL counters must be read without a third-party kernel driver.

| Option | Needs | Works on this machine | Verdict |
|---|---|---|---|
| **Windows Energy Meter Interface (EMI)** | Nothing extra, no admin | Yes | ✅ **Chosen** |
| Third-party driver such as WinRing0 | Kernel driver with known security problems | Yes | ❌ Rejected |
| Linux in WSL | Nothing | No RAPL inside the VM | ❌ Rejected |
| Native Linux with powercap | Separate boot | Yes | Fallback if the meter fails validation |

**Decision & Reason:** EMI exposes the same package and core counters as RAPL to a normal user. A Linux powercap backend shares the interface, so the tool is not tied to Windows.

**Tradeoff Accepted:** Windows lists every core as its own device. Refreshing one costs about a millisecond, so the timed window reads only the package and the cores are read just outside it.

**Reversal Trigger:** `joulegap validate` fails on a quiet machine.

---

## ADR-02: Measure a marked region, not a whole process

**Context:** Python start-up takes longer than some kernels and would hide the difference between two variants.

| Option | Includes start-up | Works on any program | Verdict |
|---|---|---|---|
| **READY / GO / DONE handshake** | No | Only on our workloads | ✅ **Chosen** for the study |
| Launch to exit | Yes | Yes | ✅ **Chosen** for `compare` |

**Decision & Reason:** The workload sets up its data, prints `READY`, waits for `GO`, and reports its own elapsed time with `DONE`. A checksum is printed after the window so that work cannot be optimised away and variants can be checked against each other.

**Tradeoff Accepted:** `compare` and the study measure slightly different things. The docs say so.

**Reversal Trigger:** None expected.

---

## ADR-03: Fixed duration instead of fixed work

**Context:** Variants of one kernel can differ by a large factor in speed. With fixed work, the fast one finishes in milliseconds, where the counter is too coarse.

| Option | Equal measurement quality | Verdict |
|---|---|---|
| **Calibrate the unit count so each run takes about 2 s, report energy per unit** | Yes | ✅ **Chosen** |
| Same work for both variants | No, the faster one has few counter updates | ❌ Rejected |

**Decision & Reason:** Time and energy are divided by the number of units, so ratios still describe the same work.

**Tradeoff Accepted:** This compares steady states. Short bursts, where the processor may exceed its sustained power limit, are not covered.

**Reversal Trigger:** A study of short tasks.

---

## ADR-04: Six cases and an equivalence test

**Context:** "Not significant" is often read as "equal". The question here needs a real answer for "no difference".

**Decision & Reason:** Each comparison gets a two-sided test and an equivalence test (TOST) with a 5% margin, both corrected with Holm. A comparison that passes neither is labelled inconclusive.

**Tradeoff Accepted:** A strict correction over many comparisons makes some small effects inconclusive.

**Reversal Trigger:** The pilot shows run-to-run noise too large for a 5% margin.

---

## ADR-05: Keep the laptop's own power plan as the default state

**Context:** The active plan comes from a vendor utility and holds the minimum processor state at 100%.

| Option | Matches how the laptop is used | Changes the user's system | Verdict |
|---|---|---|---|
| **Measure the plan as found, record its settings** | Yes | No | ✅ **Chosen** |
| Switch to the Windows Balanced plan | No | Yes | ❌ Rejected |

**Decision & Reason:** The plan's settings are saved with each study. For the reduced state, a temporary copy of the plan limits the processor to 99%, which turns boost off. The original is restored in a `finally` block, and `joulegap restore-power` repairs an interrupted run.

**Tradeoff Accepted:** Idle and lightly loaded power may be higher than on a laptop with default settings. This is listed as a threat to validity.

**Reversal Trigger:** Results from a second machine.

---

## ADR-06: A two-parameter power curve as the predictor

**Context:** The predictor must work without an energy meter and must be tested on workloads it has not seen. There are only 13 workloads, and some are the same kernel in two languages.

| Option | Parameters | Risk of overfitting | Verdict |
|---|---|---|---|
| **Saturating curve of power against busy CPUs** | 2 | Low | ✅ **Chosen** |
| Regression on many counters | Many | High with 13 workloads | ❌ Rejected |
| Large language model | Unknown | Not testable at this size, and not asked for by the research plan | ❌ Rejected |

**Decision & Reason:** Speedup and busy CPUs are available in any profiler. The curve is fitted without the kernel being predicted, in either language. The baseline to beat is "energy follows time".

**Tradeoff Accepted:** It cannot see effects that change power at the same CPU use, such as wide vector instructions.

**Reversal Trigger:** Systematic errors on one pattern.

---

## ADR-07: Rust kernels with a small Python set

**Context:** Compiled kernels give control over instructions and memory. Python shows whether the findings carry over to an interpreter.

**Decision & Reason:** Eight kernels are in Rust and five workloads repeat a pattern in Python. Workers are pinned, one per physical core first and sibling threads last.

**Tradeoff Accepted:** Pinning removes scheduler effects that normal programs have.

**Reversal Trigger:** A study of unpinned programs.

---

## ADR-08: Leave out the search-indexing workflow

**Superseded on 2026-12-28 by ADR-10.** The project now has a website, so `seo-ping.yml` is included.

**Context:** The standard repository setup has a workflow that notifies search engines about a live site.

**Decision & Reason:** joulegap is a command-line tool with no site, so the workflow would do nothing. It is left out.

**Reversal Trigger:** The project gets a website.

---

## ADR-09: Check for a quiet machine before a run, not during it

**Context:** The first rule dropped runs in which other processes used more than 5% of the CPU. In the pilot this removed almost only parallel workloads.

| Option | Independent of the workload | Catches a burst during a run | Verdict |
|---|---|---|---|
| **Wait for a quiet second before the run** | Yes | No | ✅ **Chosen** |
| Limit the background during the run | No | Yes | ❌ Rejected after the pilot |
| Higher limit during the run | No, only less visible | Partly | ❌ Rejected |

**Decision & Reason:** Creating threads and processes makes Windows and the virus scanner work. That load belongs to the workload, so dropping it would bias the study against some designs. Details are in [PROTOCOL.md](PROTOCOL.md), section 9.

**Tradeoff Accepted:** A burst from another program during a run stays in the data. The report repeats the analysis without such runs and lists the verdicts that change.

**Reversal Trigger:** The sensitivity check changes many verdicts.

---

## ADR-10: The website is a Next.js app on Vercel

**Context:** The project needs a page that explains the result in a minute. Its numbers must come from `results/`.

| Option | Numbers from `results/` | Health check, security headers | Verdict |
|---|---|---|---|
| **Next.js on Vercel** | Through an export file that a test compares with the results | Yes | ✅ **Chosen** |
| Static files from a Python script on GitHub Pages | Read at build time | No server, no custom headers | ❌ Replaced on 2026-12-28 |
| MkDocs | Typed by hand | No | ❌ Rejected |

**Decision & Reason:** All other projects by the author use this stack, so components, checks and hosting settings are shared. `web/scripts/export_results.py` writes the saved comparisons to one JSON file. Tests check that this file is current and that each conclusion in the text still holds in the data.

**Tradeoff Accepted:** The repository has a second package manager, and a change to the results needs one more command.

**Reversal Trigger:** The site needs data that changes between releases. Then it should read that data from a server.

---

## Dependency licences

Checked on 2026-12-24 against GPL-3.0-or-later. All are compatible: MIT, BSD, 0BSD, Zlib, CC0, Apache-2.0, PSF, the Matplotlib licence, MIT-CMU, and MPL-2.0 for one development dependency (`pathspec`). The Rust crates are MIT or Apache-2.0. The website uses Next.js, React and Tailwind CSS (MIT), Lucide (ISC), and the Archivo and Martian Mono fonts (SIL Open Font License 1.1).

---

## What I'd improve next

- **A second machine:** every conclusion currently rests on one laptop.
- **A wall-power meter:** the counters do not show the screen, disk or power supply.
- **Short tasks:** measure bursts, where the sustained power limit may not apply.

---

## Explicit Non-Decisions (Deferred)

| Feature | Why Deferred | Trigger to Build |
|---|---|---|
| GPU energy | Different counters and different questions | A GPU workload to study |
| macOS support | No unprivileged counter with the same meaning | A contributor with the hardware |
| Automatic code changes | The study asks when a change pays, not how to make it | A predictor that holds on other machines |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
