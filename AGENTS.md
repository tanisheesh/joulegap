# joulegap: Agent Development Guidelines

Follow these rules on every file you create or change in **joulegap**.

---

## 1. File Organization & Architecture

- **Naming:** `snake_case` for Python modules, functions and variables, `PascalCase` for classes. Rust follows `rustfmt`. TypeScript files use `kebab-case`.
- **File size:** under 300 lines. Split a file before it grows past that.
- **Layers:**
  - `src/joulegap/meter/` reads energy counters and nothing else.
  - `src/joulegap/runner.py` measures one run. It does not know about the study.
  - `src/joulegap/experiment/` plans, runs and saves. It does no statistics.
  - `src/joulegap/analysis/` reads saved runs. It never measures.
  - `src/joulegap/cli.py` parses arguments and prints.
  - `web/` is a Next.js app. It shares no code with the tool, and the tool never depends on it.
- **Workloads:** a kernel must return the same checksum for every variant. Add the pair to `experiment/catalog.py` and an agreement test.

---

## 2. Code Style

- Everything is typed. `ruff` and `mypy` in strict mode must pass without new ignores.
- No dead code, commented-out code or debug prints.
- Raise a clear `ValueError`, `MeterError`, `RunError` or `PowerPlanError`. The CLI turns these into a message and an exit code. Never swallow an exception silently.
- Add a dependency only when the standard library or an existing dependency cannot do the job, and check that its licence is compatible with GPL-3.0.

---

## 3. Measurement and Honesty Rules

- Every number in the docs comes from a file in `results/` that `joulegap report` or `joulegap validate` can rebuild. Never type in a number from memory.
- Results from the fake meter, or from a machine that fails `joulegap doctor`, are not results.
- Rules in `docs/PROTOCOL.md` are fixed before a main run. A later change is recorded there with its reason.
- "Not significant" is not "equal". Use the equivalence test.
- Report total package energy first. Label anything idle-adjusted.
- Keep failed and disturbed runs in the log. Report how many there were.
- Do not write that something is the first or only one of its kind.

---

## 4. Safety Rules

- Never change BIOS settings, voltage or drivers, and never install a kernel driver.
- Change the power plan only through `power_plan.processor_limit`, which restores it.
- Stop only processes that joulegap started.
- Never commit `.env*` files or secrets.

---

## 5. Website Rules (`web/`)

- **App Router only.** Pages and layouts stay server components. `"use client"` belongs in the small interactive parts.
- **Components:** `components/ui/` has general building blocks, `components/features/` has the parts of this site. Use what is there before you add a new one.
- **Colours** come from the variables in `web/src/app/globals.css`. Blue and orange carry meaning in the charts. No gradients, glows, glass effects or decorative cards.
- **Numbers** come from `web/src/data/results.json`, which `web/scripts/export_results.py` writes from `results/main`. Never edit that file by hand. Every conclusion in the text has a check in `tests/test_web.py`.
- **Types:** no `any`, `@ts-ignore` or `@ts-expect-error`.
- **API:** describe every route in `/api/openapi.json` and in the `<noscript>` part of `/api-docs`. `robots.ts` must allow `/api/openapi.json`.
- **Pages** need a title under 60 characters, a description of 150 to 160 characters, a canonical address, and an entry in `sitemap.ts` and `llms.txt`.
- **Accessibility:** WCAG 2.1 AA, keyboard use, and no sideways scrolling at 375 px and 1280 px.

---

## 6. Testing & Verification

- Each module has tests for the normal case and at least two edge cases.
- A bug fix comes with a test that fails without it.
- Tests must pass on a machine with no energy meter. `tests/conftest.py` selects the fake meter.
- Never delete, skip or weaken a test to make a check pass.

```bash
uv run ruff check .
uv run mypy .
uv run pytest -q
cargo fmt --check --manifest-path rust/Cargo.toml
cargo clippy --release --all-targets --manifest-path rust/Cargo.toml -- -D warnings
cargo test --release --manifest-path rust/Cargo.toml
```

If the `coderabbit` CLI is installed, `coderabbit review --agent --uncommitted` gives a review before the commit.

After a change to `results/main`, run `uv run python web/scripts/export_results.py`. For changes in `web/`, run these in that folder:

```bash
pnpm lint
pnpm format:check
pnpm typecheck
pnpm test
pnpm build
pnpm test:e2e
```

---

## 7. Git & Commit Rules

- **Commits:** `<emoji> [#issue] [scope:] <present tense lowercase message>`, one change each. See [CONTRIBUTING.md](CONTRIBUTING.md).
- **Pull requests:** the title uses the commit format, because a squash merge turns it into the commit on `main`. Update docs and tests in the same pull request.
- **Versions** have two numbers and start at `1.0` (`1.1`, `1.2`, big change `2.0`). Only `Cargo.toml` and `package.json` write `1.0.0`.
- **Safety:** never force-push or run `git reset --hard` on `main`. Record the commit and the reason of a production rollback in a commit.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
