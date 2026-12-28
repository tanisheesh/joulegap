import { Section } from "@/components/ui/section";
import { SITE_URL } from "@/lib/site";

const VIDEO = {
  src: "/joulegap-demo.mp4",
  poster: "/joulegap-demo.jpg",
  title: "The study in 23 seconds",
  description:
    "What 90 code changes did to time and energy, how to place your own change in the chart, and what spinning instead of sleeping costs.",
  uploaded: "2026-12-28",
} as const;

const VIDEO_JSON_LD = {
  "@context": "https://schema.org",
  "@type": "VideoObject",
  name: `joulegap: ${VIDEO.title}`,
  description: VIDEO.description,
  uploadDate: VIDEO.uploaded,
  duration: "PT23S",
  contentUrl: `${SITE_URL}${VIDEO.src}`,
  thumbnailUrl: `${SITE_URL}${VIDEO.poster}`,
};

const TEXT_LINK = "text-accent underline underline-offset-4";

const POSTS = [
  {
    site: "DEV",
    href: "https://dev.to/tanisheesh/faster-code-used-less-energy-in-most-of-my-90-tests-spinning-instead-of-sleeping-was-the-exception-53gi",
  },
  {
    site: "LinkedIn",
    href: "https://www.linkedin.com/feed/update/urn:li:share:7543244444175847424",
  },
  { site: "X", href: "https://x.com/tanisheeshh/status/2137494266293493850" },
  { site: "Threads", href: "https://www.threads.com/@tanisheesh/post/DhfKw-aEXXd" },
  { site: "Bluesky", href: "https://bsky.app/profile/tanisheesh.bsky.social/post/3n5psqko26w2p" },
  { site: "Mastodon", href: "https://mastodon.social/@tanisheesh/117863192680258900" },
  { site: "Reddit", href: "https://www.reddit.com/user/tanisheesh/comments/1yvhbf2" },
] as const;

export function DemoVideo() {
  return (
    <Section id="video" title={VIDEO.title} intro={VIDEO.description}>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(VIDEO_JSON_LD).replace(/</g, "\\u003c") }}
      />
      <video
        controls
        playsInline
        preload="none"
        poster={VIDEO.poster}
        aria-label={VIDEO.title}
        className="aspect-video w-full max-w-4xl rounded-md border border-line"
      >
        <source src={VIDEO.src} type="video/mp4" />
      </video>
      <p className="mt-3 text-sm text-quiet">
        No speech, only music: &quot;Happy Beats / Business Moves Vol. 12&quot; by Sascha Ende (
        <a href="https://ende.app/en" className={TEXT_LINK}>
          ende.app
        </a>
        ),{" "}
        <a href="https://creativecommons.org/licenses/by/4.0/" className={TEXT_LINK}>
          CC BY 4.0
        </a>
        , shortened.
      </p>
    </Section>
  );
}

export function ProjectPosts() {
  return (
    <Section id="posts" title="Posts about this project">
      <ul className="flex flex-wrap gap-x-6 gap-y-1">
        {POSTS.map(({ site, href }) => (
          <li key={site}>
            <a
              href={href}
              className="inline-flex min-h-10 items-center text-accent underline underline-offset-4"
            >
              Read it on {site}
            </a>
          </li>
        ))}
      </ul>
    </Section>
  );
}
