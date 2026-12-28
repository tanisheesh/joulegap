import { FACTS } from "@/lib/results";
import { CONTACT_EMAIL, DESCRIPTION, REPO_URL, SITE_NAME, SITE_URL, docUrl } from "@/lib/site";

// Keep the pages in step with sitemap.ts.
const LLMS_TXT = `# ${SITE_NAME}

> ${DESCRIPTION}

joulegap is a command line tool and a study. The study made ${FACTS.total} comparisons with ${FACTS.runs} runs each on one laptop (AMD Ryzen 5 5625U, Windows 11). Time and energy moved in the same direction in ${FACTS.agree}. In ${FACTS.diverge} the faster version used more energy, and all of them replaced sleeping with spinning. These results may not hold on other machines.

## Pages

- [Home](${SITE_URL}/): the results, a chart of every comparison, limits and install steps
- [Paper](${SITE_URL}/paper): preprint with the method, all results and their intervals
- [API Docs](${SITE_URL}/api-docs): the health endpoint of this website
- [Privacy Policy](${SITE_URL}/privacy): what the website processes
- [Terms of Use](${SITE_URL}/terms): terms and licence

## Documentation

- [Usage](${docUrl("docs/USAGE.md")}): all commands and options
- [Protocol](${docUrl("docs/PROTOCOL.md")}): how the study was planned and measured
- [Architecture](${docUrl("docs/ARCHITECTURE.md")}): how the tool works
- [Paper as Markdown](${docUrl("docs/paper/draft.md")}): source text of the preprint

## Source and author

- [GitHub repository](${REPO_URL})
- [Tanish Poddar](https://tanisheesh.in), ${CONTACT_EMAIL}
- [Sponsor](https://github.com/sponsors/tanisheesh)
`;

export const dynamic = "force-static";

export function GET() {
  return new Response(LLMS_TXT, {
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "public, max-age=3600",
    },
  });
}
