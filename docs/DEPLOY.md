# Releasing joulegap

joulegap is a command-line tool with a website. This page covers releases and the website. For development see [SETUP.md](SETUP.md).

---

## 1. What a release contains

| Part | Where it goes | How |
|---|---|---|
| Source and release notes | GitHub Releases | `.github/workflows/release.yml` on a version tag |
| Archive with a DOI | Zenodo | The same workflow, if the `ZENODO_TOKEN` secret is set |
| Python package | Not published | See section 4 |
| Website | Vercel | See section 6 |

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

## 6. Website

| | |
|---|---|
| Address | [joulegap.tanisheesh.in](https://joulegap.tanisheesh.in) |
| Host | Vercel, project `joulegap`, connected to this repository |
| Root directory | `web` |
| Node.js | 24, from `web/.nvmrc` |
| Region | `bom1` |
| DNS | `CNAME` from `joulegap` to `cname.vercel-dns.com` |
| Variables | `NEXT_PUBLIC_APP_URL` (public address), `INDEXNOW_KEY` (search indexing) |

A push to `main` goes live, and a pull request gets a preview. Changes outside `web/` do not start a build.

Check a deployment:

```bash
curl -s https://joulegap.tanisheesh.in/api/health                # "status":"ok"
curl -sI https://joulegap.tanisheesh.in | grep -i content-security
# INDEXNOW_KEY tells the tests that this site has a key. Any value works
cd web && INDEXNOW_KEY=set BASE_URL=https://joulegap.tanisheesh.in pnpm test:e2e
```

To go back, open the project on Vercel, choose the last good deployment and select *Instant Rollback*. Then revert the commit on `main`.

The workflow `seo-ping.yml` tells Bing and IndexNow about changes to the site after Vercel has deployed them. It needs the repository variable `INDEXNOW_KEY` on GitHub with the same value as on Vercel, and the address of the site as the homepage of the repository. Without them it does nothing.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
