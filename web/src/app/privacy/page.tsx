import type { Metadata } from "next";
import { LegalLink, LegalPage } from "@/components/ui/legal-page";
import { CONTACT_EMAIL } from "@/lib/site";

export const metadata: Metadata = {
  title: "Privacy Policy",
  description:
    "The joulegap website has no accounts, cookies or analytics, and the tool runs on your own computer and sends nothing. This page explains hosting and contact.",
  alternates: { canonical: "/privacy" },
};

const SECTIONS = [
  {
    heading: "What this website collects",
    body: "Nothing that you enter. There are no accounts, analytics or advertising trackers. Numbers that you type next to the chart stay in the open page.",
  },
  {
    heading: "What the tool collects",
    body: "joulegap runs on your own computer and sends nothing over the network. Results are saved only in the folder you choose.",
  },
  {
    heading: "Hosting and third parties",
    body: "The site is hosted by Vercel, which processes technical data such as IP address, browser and time of a request to deliver and protect it. The API Docs page also loads one script from the jsDelivr network, which sees the same kind of data.",
  },
  {
    heading: "Cookies and local storage",
    body: "This website sets no cookies. The API Docs page may keep its display settings in the local storage of your browser.",
  },
  {
    heading: "Contact",
    body: (
      <>
        For questions about your data, write to{" "}
        <LegalLink href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</LegalLink>.
      </>
    ),
  },
];

export default function PrivacyPage() {
  return <LegalPage title="Privacy Policy" sections={SECTIONS} />;
}
