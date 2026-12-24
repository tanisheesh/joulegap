# Releasing joulegap

joulegap is a command-line tool. Nothing is hosted, so this page covers releases only. For development see [SETUP.md](SETUP.md).

---

## 1. What a release contains

| Part | Where it goes | How |
|---|---|---|
| Source and release notes | GitHub Releases | `.github/workflows/release.yml` on a version tag |
| Archive with a DOI | Zenodo | The same workflow, if the `ZENODO_TOKEN` secret is set |
| Python package | Not published | See section 4 |

---

## 2. Before a release

```bash
uv run ruff check . && uv run mypy . && uv run pytest -q
cargo test --release --manifest-path rust/Cargo.toml
uv run joulegap report --study main
git diff --exit-code results docs/figures
```

The last two commands rebuild the published tables and figures. A difference means the saved results and the code no longer match.

Then update the version in `pyproject.toml`, `rust/Cargo.toml` and `CITATION.cff`, and move the entries in `CHANGELOG.md` under the new version.

---

## 3. Release

```bash
git tag v1.0.0
git push origin v1.0.0
```

---

## 4. PyPI

The package is not published. The wheel contains only the Python code, so `experiment` would still need the Rust kernels built from source.

---

## 5. Undo a release

Delete the GitHub release and publish a fixed version under a new number. A Zenodo record cannot be deleted, so check the archive before tagging.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
