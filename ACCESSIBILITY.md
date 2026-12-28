# Accessibility Statement — joulegap

**joulegap** is committed to providing an accessible experience for all users, including people navigating with keyboards, screen readers, zoom, or reduced-motion preferences.

---

## Conformance Target

We aim to conform to **WCAG 2.1 Level AA** on [joulegap.tanisheesh.in](https://joulegap.tanisheesh.in).

---

## Supported Environments

| Category | Supported Targets |
|---|---|
| **Desktop Browsers** | Current Chrome, Edge, Firefox and Safari. Only Chromium has been tested |
| **Mobile Viewports** | From 375 px wide without horizontal scrolling. Tested in an emulated viewport, not on a phone |
| **Input & Navigation** | Full keyboard navigation (`Tab`, `Shift+Tab`, `Enter`, `Space`, `Escape`) with visible `focus-visible` indicators |
| **Assistive Technology** | Semantic HTML landmarks (`<main>`, `<nav>`, `<footer>`), labeled form controls, and ARIA live regions (`aria-live="polite"`) for dynamic status |

---

## Built-In Practices & Testing

- **Semantic structure & contrast:** Text and interactive controls target WCAG AA contrast ratios (≥ 4.5:1 normal text, ≥ 3:1 large text and UI components).
- **No JavaScript needed:** The text, charts and tables are in the HTML. Scripts add filters, tooltips and the form.
- **No meaning by colour alone:** Every kind of result has its own shape in the charts.
- **Automated verification:** Playwright and axe-core check the home, paper, privacy, terms and 404 pages in CI at 375 px and 1280 px, in light and dark mode. Any WCAG 2.1 A or AA violation fails the build.

---

## Known Limitations

| Area | Limitation | Planned Mitigation / Workaround |
|---|---|---|
| Main chart | Single marks cannot be reached with the keyboard | **Show the numbers** below the chart opens a table with every comparison |
| Error page and API Docs | Not covered by the automatic checks. [API Docs](https://joulegap.tanisheesh.in/api-docs) is rendered by Scalar, a third-party component | The API description is plain JSON at [/api/openapi.json](https://joulegap.tanisheesh.in/api/openapi.json) |

---

## Reporting Accessibility Barriers

If you encounter an accessibility barrier on **joulegap**, please let us know so we can fix it:

1. **GitHub Issue:** [Open a bug report](../../issues/new?template=bug_report.yml) mentioning the page URL, browser/assistive tech used, and barrier encountered.
2. **Email:** [hi@tanisheesh.in](mailto:hi@tanisheesh.in) with the subject `Accessibility: joulegap`.

We aim to acknowledge accessibility reports within **5 business days** and prioritize fixes that block core navigation or content access.

---

<div align="center">

<h3>Tanish Poddar</h3>

<a href="https://tanisheesh.in"><img src="https://img.shields.io/badge/Website-tanisheesh.in-111111?style=flat-square&logo=googlechrome&logoColor=white" alt="Website"></a>
<a href="https://linkedin.com/in/tanisheesh"><img src="https://img.shields.io/badge/LinkedIn-tanisheesh-0A66C2?style=flat-square" alt="LinkedIn"></a>
<a href="https://github.com/tanisheesh"><img src="https://img.shields.io/badge/GitHub-tanisheesh-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub"></a>
<a href="mailto:hi@tanisheesh.in"><img src="https://img.shields.io/badge/Email-hi%40tanisheesh.in-EA4335?style=flat-square&logo=gmail&logoColor=white" alt="Email"></a>

</div>
