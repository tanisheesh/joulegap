# Local Setup: joulegap

> **Just want to see the results?** Open [joulegap.tanisheesh.in](https://joulegap.tanisheesh.in). It needs no setup.

How to install joulegap from source, run the checks and fix common problems.

---

## Prerequisites

- [uv](https://docs.astral.sh/uv/), which also installs the right Python
- [Rust](https://rustup.rs), only for `experiment`
- [Node.js](https://nodejs.org) 24 and [pnpm](https://pnpm.io), only for the website
- Windows on a processor with RAPL counters, or Linux with readable powercap files, for real measurements. Everything else works anywhere with the fake meter.

---

## 1. Clone & Install

```bash
git clone https://github.com/tanisheesh/joulegap
cd joulegap
uv sync
cargo build --release --manifest-path rust/Cargo.toml
```

---

## 2. Environment Variables

None are required and joulegap has no secrets. `.env.example` lists the two optional ones. Set them in your shell; the tool does not read `.env` files.

| Variable | Format | Required | Default |
|---|---|---|---|
| `JOULEGAP_METER` | `fake` | No | Automatic choice of the real meter |
| `JOULEGAP_KERNELS` | File path | No | `rust/target/release/joulegap-kernels` |

---

## 3. Run the quick example

```bash
uv run joulegap doctor
uv run joulegap compare --runs 5 -- python examples/count_primes.py --workers 1 -- python examples/count_primes.py --workers 6
```

On a machine without a meter, set `JOULEGAP_METER=fake` first. The energy values are then invented.

---

## 4. Run Verification & Full Test Suite

These are the checks CI runs:

```bash
uv run ruff check .
uv run mypy .
uv run pytest -q
cargo fmt --check --manifest-path rust/Cargo.toml
cargo clippy --release --all-targets --manifest-path rust/Cargo.toml -- -D warnings
cargo test --release --manifest-path rust/Cargo.toml
```

The tests always use the fake meter.

For the website, run this in `web/`:

```bash
pnpm install --frozen-lockfile
pnpm exec playwright install chromium
pnpm lint && pnpm format:check && pnpm typecheck && pnpm test && pnpm build && pnpm test:e2e
```

`pnpm dev` starts it at `http://localhost:3000`. Two optional variables are explained in `web/.env.example`. If the `coderabbit` CLI is installed, `coderabbit review --agent --uncommitted` reviews changes before a commit.

After a change to `results/main`, export the numbers again from the root of the repository:

```bash
uv run python web/scripts/export_results.py
```

---

## 5. Repeat the study

Plug in the charger, close other programs, then:

```bash
uv run joulegap doctor
uv run joulegap validate
uv run joulegap experiment --study my-study
uv run joulegap report --study my-study
```

The run takes several hours. If it stops, run the same command again and it continues. [PROTOCOL.md](PROTOCOL.md) lists the rules fixed before the published run.

---

## 6. Known Local-Only Limitations

- Virtual machines, WSL and most CI servers have no energy counter. Use the fake meter there.
- On battery, `doctor` fails and the study waits for the charger.
- `pnpm dev` and `pnpm start` send the content security policy, but not the other security headers. Vercel adds those from `web/vercel.json`.
- `/indexnow-key.txt` answers with `404` as long as `INDEXNOW_KEY` is not set.
- `/api-docs` loads its viewer from a CDN, so it needs an internet connection.

---

## 7. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `doctor` fails on background CPU | Other programs are running | Close them, or wait for updates and scans to finish |
| `Rust kernels not found` | The kernels are not built | Run the `cargo build` command above |
| `started with different settings` | A study folder already exists with other options | Use the same options or a new `--study` name |
| The power plan looks wrong after a crash | The experiment was interrupted in its reduced state | `uv run joulegap restore-power` |
| `Executable doesn't exist` in the browser tests | Playwright has no browser yet | `pnpm exec playwright install chromium` |
| No meter found on Linux | The powercap files are readable only by root | Give your user read access to `energy_uj` |

---

## 8. Deploy to Production

See [DEPLOY.md](DEPLOY.md) for hosting, releases, smoke checks and rollback.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
