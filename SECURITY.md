# Security Policy

> [!IMPORTANT]
> **Never open a public GitHub issue, discussion, or pull request for a suspected security vulnerability.** Always report vulnerabilities privately through GitHub Security Advisories or email below.

---

## Supported Versions

Only the latest code on `main` (and the active deployment at [joulegap.tanisheesh.in](https://joulegap.tanisheesh.in)) receives security updates.

| Branch / Release | Security Updates |
|---|---|
| Latest (`main`) | ✅ Supported |
| Older commits / tags | ❌ Not supported, upgrade to latest |

---

## Reporting a Vulnerability

Report suspected vulnerabilities through either private channel:

1. **GitHub Security Advisories (preferred):** [Security → Report a vulnerability](../../security/advisories/new)
2. **Email:** [hi@tanisheesh.in](mailto:hi@tanisheesh.in) with subject `Security: joulegap`

Include enough detail to reproduce and verify the issue quickly:

- Affected command, file path or URL
- Clear step-by-step reproduction instructions or minimal proof of concept
- Assessed impact (for example code execution or changed system settings)
- Suggested remediation or patch, if you have one (optional)

---

## Response SLAs by Severity

| Severity | Examples | Initial Acknowledgement | Triage & Severity Confirmation | Target Remediation |
|---|---|---|---|---|
| **Critical** | Code execution without the user's intent, secret exposure | Within **24 hours** | Within **48 hours** | Expedited patch |
| **High** | Changing system settings beyond the documented power plan copy | Within **72 hours** | Within **5 days** | Priority patch release |
| **Medium** | Machine details leaked into saved results | Within **72 hours** | Within **7 days** | Scheduled fix release |
| **Low** | Hardening improvements, minor configuration gaps | Within **7 days** | Within **14 days** | Included in next routine update |

---

## Automated Security Controls

This repository runs continuous automated checks to reduce attack surface before code ships:

| Layer | Control |
|---|---|
| **Static Analysis (SAST)** | GitHub CodeQL scans on pull requests, pushes to `main`, and weekly schedule |
| **Secret Prevention** | Gitleaks workflow + GitHub Secret Scanning & Push Protection |
| **Supply Chain** | Dependency Review PR gate (blocking high/critical CVEs & incompatible licenses) + automated Renovate security updates |
| **Runtime Hardening** | Tool: no network access, no administrator rights, no kernel driver, and commands started without a shell. Website: security headers, a content security policy, and no input that reaches a server |

---

## Scope

### In Scope

- Source code and build/workflow configuration in this repository
- Handling of the power plan, child processes and saved results
- The website at [joulegap.tanisheesh.in](https://joulegap.tanisheesh.in)

### Out of Scope

- Vulnerabilities solely in upstream third-party infrastructure (GitHub, Vercel, Windows, Python and npm packages). Report those directly to the vendor
- `joulegap compare` and `joulegap profile` running the program you give them. That is their purpose
- Social engineering, phishing, or physical attacks
- Unverified scanner output without a concrete, demonstrated exploit or impact

---

## Coordinated Disclosure & Safe Harbor

- **Coordinated Disclosure:** Once a report is confirmed, we coordinate a fix in a private GitHub Security Advisory branch before public disclosure (targeting disclosure within **90 days** or upon patch release, whichever comes first). Reporters are credited in the advisory and release notes unless they prefer anonymity.
- **Safe Harbor:** Security research conducted in good faith under this policy — avoiding access to, modification of, or destruction of other users' data and avoiding service degradation — is considered authorized. We will not pursue legal action against researchers who follow these guidelines.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
