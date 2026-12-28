# Using joulegap

Commands, examples and exit codes. For installation from source see [SETUP.md](SETUP.md).

---

## 1. Installation

joulegap is not on PyPI. Install it from a clone:

```bash
uv sync
uv run joulegap --help
```

---

## 2. Requirements

No login and no administrator rights are needed on Windows. On Linux the powercap energy files must be readable by your user; many distributions allow only root.

---

## 3. Commands

| Command | Main options | Defaults | Result |
|---|---|---|---|
| `doctor` | none | 5 reference runs | Checks the meter, mains power, background load and stability |
| `compare -- A -- B` | `--runs`, `--margin`, `--cooldown`, `--timeout`, `--seed` | 10 runs each, 5% margin, 1 s cooldown, 600 s timeout | Speedup, power ratio, energy ratio and a verdict |
| `profile script.py` | `--interval`, `--min-time` | sample every 5 ms, report functions above 100 ms | Estimated energy per Python function |
| `validate` | `--output`, `--repeats`, `--seconds` | 5 repeats of 10 s, saved to `results/validation.json` | Tests the meter from idle to full load |
| `experiment` | `--study`, `--runs`, `--seconds`, `--skip-reduced` | study `main`, 30 runs of 2 s | Runs or resumes the full study |
| `report` | `--study`, `--margin` | study `main`, 5% margin | Rebuilds tables and figures from saved runs |
| `restore-power` | none | none | Restores your power plan after an interrupted experiment |

`experiment` without `--skip-reduced` switches to a temporary copy of your power plan and switches back when it is done.

---

## 4. Examples

### Compare two versions of a program

```bash
uv run joulegap doctor
uv run joulegap compare --runs 10 -- python examples/count_primes.py --workers 1 -- python examples/count_primes.py --workers 6
```

The tool alternates the two commands in random order and prints ratios with 95% intervals.

### Try it without an energy meter

```bash
JOULEGAP_METER=fake uv run joulegap compare --runs 3 -- python examples/count_primes.py --workers 1 -- python examples/count_primes.py --workers 2
```

The fake meter produces invented energy values. It exists for tests and for trying the commands.

### Find the functions that use the most energy

```bash
uv run joulegap profile examples/count_primes.py --workers 1
```

---

## 5. Reading a verdict

| Verdict | Meaning |
|---|---|
| agrees | Time and energy moved in the same direction |
| diverges | Time and energy moved in opposite directions |
| equivalent | The energy change is shown to be inside the margin |
| no speedup | The time change is shown to be inside the margin |
| inconclusive | The data cannot decide. This does not mean "equal" |

A warning above the verdict means that other programs used more than 5% of the processor between the runs. Do not use that verdict: their power is included and can reverse it. Close them and run the command again.

The faster version uses more energy exactly when the power ratio is larger than the speedup.

---

## 6. Limits

- Energy is for the whole processor package. Other programs are included, so close them.
- Disk and screen are not measured, and memory probably is not.
- `compare` measures from launch to exit, so start-up is included.
- `profile` samples Python code and cannot time a function shorter than its sampling interval. It reports only functions that ran long enough in total.
- Comparisons shorter than about a second are noisy.

---

## 7. Errors

| Exit code | Meaning | What to do |
|---|---|---|
| `0` | Success | |
| `1` | `doctor` or `validate` found a problem | The failed check is named in the output |
| `2` | Wrong usage, no meter, or a command that failed | Read the message on standard error |
| `130` | Stopped with Ctrl+C | `experiment` continues when run again |

`profile` returns the exit code of the profiled script. A script that fails shows its traceback, and the energy it used until then is still reported.

---

## 8. Configuration

| Variable | Default | Description |
|---|---|---|
| `JOULEGAP_METER` | automatic | Set to `fake` to use invented energy values |
| `JOULEGAP_KERNELS` | `rust/target/release/` | Path to the compiled Rust kernels |

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
