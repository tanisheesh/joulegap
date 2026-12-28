# Contributing to joulegap

Thanks for helping improve **joulegap**! Bug reports, focused fixes, tests, new workloads, results from other machines, and documentation updates are always welcome.

> [!IMPORTANT]
> Before writing code, read [`AGENTS.md`](AGENTS.md) for this repo's code style, measurement, safety, and testing rules, and [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) to see where modules live.
> For security issues, **do not** open a public issue. Report privately via [`SECURITY.md`](SECURITY.md).

---

## Before You Start

- **Found a bug?** Search existing issues first, then open a [bug report](../../issues/new?template=bug_report.yml).
- **Proposing a feature or refactor?** Open a [feature request](../../issues/new?template=feature_request.yml) first so we align on scope and architecture before you invest time.
- **Small fixes** (typos, docs, broken links, isolated bugs with a regression test) can go straight to a pull request.
- Participation is governed by the [Code of Conduct](CODE_OF_CONDUCT.md).

---

## Local Development

Full environment setup, environment variables, and troubleshooting live in [`docs/SETUP.md`](docs/SETUP.md). Quick summary:

```bash
git clone https://github.com/your-username/joulegap   # your fork
cd joulegap
uv sync
cargo build --release --manifest-path rust/Cargo.toml
uv run pytest -q
```

---

## Development Workflow

1. **Create a focused branch** from `main` (one logical change per PR):

   | Branch prefix | Use for |
   |---|---|
   | `feat/` | New feature (e.g. `feat/new-workload`) |
   | `fix/` | Bug fix (e.g. `fix/meter-overflow`) |
   | `docs/` | Documentation updates |
   | `refactor/` | Internal cleanup without behavior change |
   | `test/` | Test coverage additions |
   | `chore/` | Tooling, CI, config, dependencies |

2. **Follow repo conventions** in [`AGENTS.md`](AGENTS.md): keep files under 300 lines, avoid dead code, and add tests for the normal case and the edge cases.
3. **Run all local checks** before pushing:

   ```bash
   uv run ruff check . && uv run mypy . && uv run pytest -q
   cargo clippy --release --all-targets --manifest-path rust/Cargo.toml -- -D warnings
   cargo test --release --manifest-path rust/Cargo.toml
   # only for changes in web/, inside that folder
   pnpm lint && pnpm format:check && pnpm typecheck && pnpm test && pnpm build && pnpm test:e2e
   ```

4. **Open a pull request** targeting `main`:
   - Use the commit format for the PR title too, because the squash merge turns it into the commit on `main` (e.g. `✨ report: add csv export for the table`).
   - Fill out the PR template explaining **what** changed, **why**, and **how** it was verified.
   - Update the docs in the **same PR** when behavior changes.

---

## Automated PR Gates

Every pull request runs automated checks before it can be squash-merged into `main`:

| Check | What it enforces |
|---|---|
| **CI** | Linting, formatting, type checking, Rust and website builds, and all tests, with the fake meter and in a browser |
| **CodeQL** | Static security analysis across application code |
| **Secret Scan** | Gitleaks check blocking committed tokens or credentials |
| **Dependency Review** | Blocks new high/critical CVEs and incompatible licenses |
| **Automated Review** | CodeRabbit checks adherence to `AGENTS.md`, maintainability, and edge cases |

> [!TIP]
> Never bypass failing checks by deleting tests, skipping suites, or adding lint suppressions. If an unrelated test fails, call it out explicitly in the PR description.

---

## AI-Assisted Contributions

Using AI coding assistants is fine, provided the contributor takes full ownership of the submission:

- You must understand every line in the diff and run the full local verification suite yourself.
- Submissions must follow [`AGENTS.md`](AGENTS.md). No invented measurements or unverified refactors.
- Disclose significant AI assistance in the PR description if applicable.

---

## Commit Messages

Commits follow an emoji-prefixed format:

```text
<emoji> [#issue] [scope:] <message in present tense, lowercase>
```

| Emoji | Type | Example |
|---|---|---|
| ✨ | New feature | `✨ #12 add csv export` |
| 🐛 | Bug fix | `🐛 meter: handle counter overflow` |
| 🎊 | Improvement | `🎊 speed up report` |
| ♻️ | Refactor | `♻️ extract scoring into its own module` |
| 📚 | Docs | `📚 add deploy guide` |
| 🧪 | Tests | `🧪 cover an empty run log` |
| 🔨 | Chore / config | `🔨 update ci workflow config` |
| 👆 | Dependency update | `👆 upgrade polars` |
| 🔒 | Security | `🔒 tighten workflow permissions` |
| 💀 | Code deletion | `💀 remove unused kernel` |

Breaking changes add `🚨 BREAKING CHANGE: <what breaks>` in the commit body.

---

## Pull Request Checklist

- [ ] Branch is up to date with `main`
- [ ] Lint, format, typecheck, build, and tests pass locally
- [ ] New logic/bugfixes include corresponding unit, integration, or regression tests
- [ ] Changes follow [`AGENTS.md`](AGENTS.md) (file structure, measurement, and safety rules)
- [ ] Docs and `CHANGELOG.md` updated where relevant
- [ ] PR title follows the commit format and the description explains **what** and **why**

PRs are reviewed promptly. Feedback is always about the code, never the person.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
