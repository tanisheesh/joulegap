import type { Metadata } from "next";
import { LegalLink, LegalPage } from "@/components/ui/legal-page";
import { CONTACT_EMAIL, REPO_URL } from "@/lib/site";

export const metadata: Metadata = {
  title: "Terms of Use",
  description:
    "Terms for the joulegap website and tool: lawful use, the GPL-3.0 licence of the source code, no warranty, and why to measure on your own machine as well.",
  alternates: { canonical: "/terms" },
};

const SECTIONS = [
  {
    heading: "Use of the website",
    body: "Use the site lawfully. Do not disrupt it or try to get around its protection.",
  },
  {
    heading: "Use of the tool",
    body: "joulegap runs the commands you give it, and it runs them many times. You are responsible for what those commands do.",
  },
  {
    heading: "Licence",
    body: (
      <>
        The source code is at <LegalLink href={REPO_URL}>github.com/tanisheesh/joulegap</LegalLink>{" "}
        under the GNU General Public License, version 3 or later. The Archivo and Martian Mono fonts
        use the SIL Open Font License.
      </>
    ),
  },
  {
    heading: "No warranty",
    body: "The website, the tool and the measurements are provided as they are, without warranty of any kind. The published results come from one laptop. Measure on your own machine before you rely on them.",
  },
  {
    heading: "Contact",
    body: (
      <>
        Send questions about these terms to{" "}
        <LegalLink href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</LegalLink>.
      </>
    ),
  },
];

export default function TermsPage() {
  return <LegalPage title="Terms of Use" sections={SECTIONS} />;
}
