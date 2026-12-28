# Releasing joulegap

joulegap is a command-line tool with a static landing page. This page covers releases and the landing page. For development see [SETUP.md](SETUP.md).

---

## 1. What a release contains

| Part | Where it goes | How |
|---|---|---|
| Source and release notes | GitHub Releases | `.github/workflows/release.yml` on a version tag |
| Archive with a DOI | Zenodo | The same workflow, if the `ZENODO_TOKEN` secret is set |
| Python package | Not published | See section 4 |
| Landing page | GitHub Pages | See section 6 |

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

## 6. Landing page

The page is live at [joulegap.tanisheesh.in](https://joulegap.tanisheesh.in). It is built from the files in `results/main`, so its numbers change only when the results do.

```bash
uv run python -m web.build --url http://localhost:8000
uv run python -m http.server 8000 --directory web/dist
```

`.github/workflows/pages.yml` builds and deploys it on a push to `main` that changes the page or the results.

1. In the repository settings, open **Pages** and set the source to **GitHub Actions**.
2. Run the **Deploy landing page** workflow once.
3. The custom domain is set in the same place, with a DNS `CNAME` record from `joulegap` to `tanisheesh.github.io`. The build reads the address from the settings.
4. For search engines, set the repository variable `INDEXNOW_KEY` and the repository's homepage. `seo-ping.yml` does the rest.

GitHub Pages cannot send custom security headers, so the content security policy is a `<meta>` tag in the page. To undo a deployment, revert the commit or run the workflow again from an older one.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
