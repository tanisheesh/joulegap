import Link from "next/link";
import { Logo } from "@/components/ui/logo";
import { REPO_URL, SITE_NAME, docUrl } from "@/lib/site";

const LINK = "inline-flex min-h-10 items-center text-quiet transition-colors hover:text-ink";

export function SiteHeader() {
  return (
    <header>
      <div className="mx-auto flex max-w-site items-center justify-between gap-4 px-5 py-3">
        <Link
          href="/"
          className="inline-flex min-h-10 items-center gap-2 text-lg font-semibold tracking-tight"
        >
          <Logo />
          {SITE_NAME}
        </Link>
        <nav aria-label="Main" className="flex items-center gap-4 text-sm sm:gap-6">
          <Link href="/#patterns" className={`${LINK} max-sm:hidden`}>
            Results
          </Link>
          <Link href="/#install" className={LINK}>
            Install
          </Link>
          <a href={docUrl("docs/USAGE.md")} className={LINK}>
            Usage
          </a>
          <a href={REPO_URL} className={LINK}>
            GitHub
          </a>
        </nav>
      </div>
    </header>
  );
}
