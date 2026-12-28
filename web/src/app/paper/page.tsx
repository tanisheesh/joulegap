import type { Metadata } from "next";
import { ButtonLink } from "@/components/ui/button-link";
import { PAPER, PAPER_BIBTEX, PAPER_DOI_URL, paperJsonLd } from "@/data/paper";
import { SITE_URL } from "@/lib/site";

// Google Scholar reads the citation_* tags, and only accepts a PDF from the same folder.
export const metadata: Metadata = {
  title: "Paper: When Faster Code Uses Less Energy",
  description:
    "Preprint on when faster code saves energy: 90 comparisons with 30 paired runs each on one power-limited laptop, a simple power model, and the limits of both.",
  alternates: { canonical: "/paper" },
  other: {
    citation_title: PAPER.title,
    citation_author: "Poddar, Tanish",
    citation_publication_date: PAPER.published.replaceAll("-", "/"),
    citation_doi: PAPER.doi,
    citation_pdf_url: `${SITE_URL}${PAPER.pdf}`,
  },
};

export default function PaperPage() {
  return (
    <main id="main" className="mx-auto w-full max-w-site flex-1 px-5 py-14">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(paperJsonLd).replace(/</g, "\\u003c") }}
      />
      <h1 className="max-w-3xl text-3xl font-semibold tracking-tight">{PAPER.title}</h1>
      <p className="mt-3 text-sm text-quiet">
        Tanish Poddar · <time dateTime={PAPER.published}>{PAPER.published}</time> · Preprint ·{" "}
        <a href={PAPER_DOI_URL} className="text-accent underline underline-offset-4">
          doi.org/{PAPER.doi}
        </a>
      </p>
      <div className="mt-7">
        <ButtonLink href={PAPER.pdf}>Read the PDF</ButtonLink>
      </div>
      <section className="mt-10 max-w-2xl">
        <h2 className="text-lg font-semibold">Abstract</h2>
        <p className="mt-2 leading-7 text-quiet">{PAPER.abstract}</p>
      </section>
      <section className="mt-10 max-w-2xl">
        <h2 className="text-lg font-semibold">Cite this paper</h2>
        <pre
          tabIndex={0}
          role="region"
          aria-label="BibTeX entry"
          className="mt-3 overflow-x-auto rounded-md border border-line bg-panel p-4 font-mono text-[13px] leading-6"
        >
          {PAPER_BIBTEX}
        </pre>
      </section>
    </main>
  );
}
