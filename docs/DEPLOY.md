# Deploying joulegap

> **Live:** [joulegap.tanisheesh.in](https://joulegap.tanisheesh.in) · **Host:** Vercel · **Auto-deploy:** on push to `main`

joulegap is a command-line tool with a website. This page covers both. For development see [SETUP.md](SETUP.md).

---

## 1. Production Topology & Resource Limits

| Component | Host / Service | Region & Runtime | Limits |
|---|---|---|---|
| Website | Vercel, project `joulegap`, root directory `web` | `bom1`, Node.js 24 from `web/.nvmrc` | Static pages and two small routes. No database |
| DNS & TLS | GoDaddy to Vercel | `joulegap.tanisheesh.in` | `CNAME` to `cname.vercel-dns.com`, certificate from Vercel |
| Source and release notes | GitHub Releases | `.github/workflows/release.yml` on a version tag | Two-number tags only |
| Archive with a DOI | Zenodo | The same workflow, if the secret `ZENODO_TOKEN` is set | A record is permanent |
| Python package | Not published | See section 3 | |

---

## 2. Production Environment Variables

| Variable | Required | Where | Sensitivity |
|---|---|---|---|
| `NEXT_PUBLIC_APP_URL` | No | Vercel, Production and Preview | Public address of the site |
| `INDEXNOW_KEY` | No | Vercel, and as a repository variable on GitHub with the same value | Low. The site shows it at `/indexnow-key.txt` |
| `ZENODO_TOKEN` | Only for a DOI | GitHub repository secret | High. Allows publishing on Zenodo |

A changed variable reaches the site only with the next deployment.

---

## 3. Deploy & Release

### Website

A push to `main` goes live, and a pull request gets a preview. Changes outside `web/` do not start a build. The settings of the project come from the setup toolkit:

```powershell
..\setup-toolkit\scripts\setup-vercel-project.ps1 -Project "joulegap" -RepoPath . -Region "bom1" -IgnoreDocsOnlyBuilds
```

### Release

Versions have two numbers: `1.0`, `1.1`, and `2.0` for a big change. Only `rust/Cargo.toml` and `web/package.json` need a third one, which is always `.0`. First rebuild everything:

```bash
uv run ruff check . && uv run mypy . && uv run pytest -q
cargo test --release --manifest-path rust/Cargo.toml
uv run joulegap report --study main
git diff --exit-code results docs/figures
```

A difference in the last step means that the saved results and the code no longer match.

Then set the version in `pyproject.toml`, `src/joulegap/__init__.py`, `rust/Cargo.toml`, `web/package.json`, `web/src/app/api/openapi.json/route.ts` and `CITATION.cff`. Add `date-released` to `CITATION.cff`, and move the entries in `CHANGELOG.md` under the new version with the date. Push the tag:

```bash
git tag v1.0 && git push origin v1.0
```

If Zenodo was too slow, `gh workflow run release.yml -f tag=v1.0` finishes the release without a second DOI.

### PyPI

The package is not published. The wheel contains only the Python code, so `experiment` would still need the Rust kernels built from source.

---

## 4. Migrations & Backups

There is no database. The results are files in this repository, so Git is their backup. A study writes to its own folder and never changes an older one.

---

## 5. Custom Domain & Security Headers

```powershell
..\setup-toolkit\scripts\setup-subdomain.ps1 -Subdomain "joulegap" -Platform Vercel -VercelProject "joulegap"
```

- **By hand:** add the domain to the project on Vercel, then point the `CNAME` record `joulegap` to `cname.vercel-dns.com`.
- **Security headers:** `web/vercel.json` and, for the content security policy, `web/next.config.ts`. [ARCHITECTURE.md](ARCHITECTURE.md) lists them.

---

## 6. Post-Deploy Smoke Verification

```bash
curl -fsS https://joulegap.tanisheesh.in/api/health        # "status":"ok"
curl -sI https://joulegap.tanisheesh.in | grep -iE "content-security|x-frame-options|x-content-type|strict-transport|referrer-policy"
curl -s -o /dev/null -w "%{http_code}\n" https://joulegap.tanisheesh.in/no-such-page   # 404
curl -s https://joulegap.tanisheesh.in/robots.txt | grep openapi.json
# INDEXNOW_KEY tells the tests that this site has a key. Any value works
cd web && INDEXNOW_KEY=set BASE_URL=https://joulegap.tanisheesh.in pnpm test:e2e
```

The last command opens the live site at 375 px and 1280 px and also checks for console errors.

---

## 7. Rollback Procedure

| Layer | Action |
|---|---|
| Website | On Vercel open the last good deployment and choose *Instant Rollback* |
| Code | Revert the commit on `main`, with the reason in its message. Otherwise the next push deploys the fault again |
| Release | Publish a fixed version under the next number. Tags are protected, and a Zenodo record cannot be deleted |

---

## 8. Incident Runbooks

| Incident | Action |
|---|---|
| The footer shows *System Degraded* | Open `/api/health`, then the logs of the project on Vercel. Roll back if a deployment caused it |
| `/api-docs` stays empty | The CDN or the hash of the viewer changed. Update version and hash in `web/src/app/api-docs/route.ts` |
| A build fails after a dependency update | Revert the update. The live site stays on the last good deployment |
| A secret may have leaked | Revoke it at the provider, replace it on GitHub or Vercel, deploy again, then check Secret Scan |
| The laptop keeps the reduced power plan after a crash | `uv run joulegap restore-power` |

---

## 9. Monitoring & Automated Maintenance

- **Logs and errors:** the project on Vercel.
- **State:** `/api/health`, also shown in the footer.
- **Search engines:** `seo-ping.yml` tells Bing and IndexNow about a change after Vercel has deployed it. It needs `INDEXNOW_KEY` and the homepage of the repository on GitHub.
- **Maintenance:** Renovate, CodeQL, Gitleaks and a weekly report run from `.github/workflows/`.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
