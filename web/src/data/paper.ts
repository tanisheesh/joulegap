import { SITE_URL } from "@/lib/site";

// Title and abstract repeat docs/paper/draft.md. tests/test_web.py compares them.
export const PAPER = {
  title:
    "When Does Faster Code Use Less Energy? Power, Speedup and Equivalence on a Power-Limited Laptop",
  abstract:
    "A faster program uses less energy unless its power rises by more than its speed. We measured how often that happens on one power-limited laptop. All results come from this single machine. Thirteen Rust and Python workloads cover six optimisation patterns in 90 comparisons, with 30 paired runs each and tests for both difference and equivalence. Time and processor energy moved in the same direction in 84 comparisons. In 4 the faster version used more energy, and all 4 replaced sleeping with spinning. Outside waiting, power ratios stayed between 0.95 and 1.19, because a single boosted core already drew almost the full power budget. A two-parameter model of power against busy cores predicted 87 of 88 signs on held-out kernels, against 84 for the rule that energy follows time. Its whole advantage came from the waiting pattern. Repeating three workloads with boost turned off made extra workers cost more power and spinning less, so the overall effect of the power limit remained inconclusive.",
  doi: "10.5281/zenodo.25711729",
  published: "2026-12-28",
  pdf: "/paper.pdf",
} as const;

export const PAPER_DOI_URL = `https://doi.org/${PAPER.doi}`;

export const PAPER_BIBTEX = `@misc{tanisheesh_joulegap_paper,
  author    = {Poddar, Tanish},
  title     = {${PAPER.title}},
  year      = {${PAPER.published.slice(0, 4)}},
  publisher = {Zenodo},
  doi       = {${PAPER.doi}},
  url       = {${PAPER_DOI_URL}},
  note      = {Preprint}
}`;

export const paperJsonLd = {
  "@context": "https://schema.org",
  "@type": "ScholarlyArticle",
  headline: PAPER.title,
  abstract: PAPER.abstract,
  datePublished: PAPER.published,
  creativeWorkStatus: "Preprint",
  identifier: PAPER_DOI_URL,
  url: `${SITE_URL}/paper`,
  license: "https://creativecommons.org/licenses/by/4.0/",
  author: {
    "@type": "Person",
    name: "Tanish Poddar",
    url: "https://tanisheesh.in",
    sameAs: "https://orcid.org/0009-0008-3809-4192",
  },
};
