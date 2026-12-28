import { Section } from "@/components/ui/section";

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
