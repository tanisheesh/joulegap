import type { Metadata } from "next";
import { EnergyStrips } from "@/components/features/energy-strips";
import { PowerExplorer } from "@/components/features/power-explorer";
import { DemoVideo, ProjectPosts } from "@/components/features/project-posts";
import { WaitingTable } from "@/components/features/waiting-table";
import { ButtonLink } from "@/components/ui/button-link";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Section } from "@/components/ui/section";
import { TerminalBlock } from "@/components/ui/terminal-block";
import { COMPARE_COMMAND, INSTALL_COMMANDS, TOOL_COMMANDS } from "@/data/content";
import { EXAMPLE_OUTPUT, FACTS } from "@/lib/results";
import { REPO_URL, TAGLINE, docUrl } from "@/lib/site";
import { homeJsonLd } from "@/lib/structured-data";

export const metadata: Metadata = { alternates: { canonical: "/" } };

const TEXT_LINK = "text-accent underline underline-offset-4";
const QUIET = "mt-3 leading-7 text-quiet";

export default function HomePage() {
  return (
    <main id="main" className="mx-auto w-full max-w-site flex-1 px-5">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(homeJsonLd).replace(/</g, "\\u003c") }}
      />

      <PowerExplorer>
        <h1 className="text-[2.6rem] leading-none font-semibold tracking-[-0.035em] sm:text-6xl">
          {TAGLINE}
        </h1>
        <p className="mt-6 text-lg leading-8">
          Usually. On one laptop, {FACTS.total} code changes were each run {FACTS.runs} times with a
          real energy meter. In {FACTS.agree} of them, time and energy moved the same way. In{" "}
          {FACTS.diverge}, the new version was faster and still used more energy.
        </p>
        <div className="mt-7 flex flex-wrap gap-3">
          <ButtonLink href="#install">Measure your own code</ButtonLink>
          <ButtonLink href="/paper" variant="secondary">
            Read the paper
          </ButtonLink>
        </div>
      </PowerExplorer>

      <Section
        id="patterns"
        title="Which changes save time but not energy?"
        intro={
          <>
            Of six kinds of change, only spinning. Outside it, power hardly moved: it stayed between{" "}
            {FACTS.powerLow} and {FACTS.powerHigh} times the old value. One busy core already drew
            almost as much as twelve threads, so finishing sooner was what counted.
          </>
        }
      >
        <EnergyStrips />
      </Section>

      <Section
        id="waiting"
        title="Why does spinning cost more?"
        intro={
          <>
            A program can wait by sleeping, or by checking the clock in a loop. The loop reacts
            sooner, but keeps a core busy the whole time. For waits of 1 ms or more it cost up to{" "}
            {FACTS.waitingMaxEnergy} times the energy.
          </>
        }
      >
        <ScrollArea label="Sleeping against spinning" className="max-w-2xl">
          <WaitingTable />
        </ScrollArea>
        <p className={`${QUIET} max-w-2xl`}>
          At 0.1 ms, waking up takes so long compared with the wait that the loop saved energy too.
        </p>
      </Section>

      <section className="grid gap-x-16 gap-y-10 border-t border-line py-14 sm:py-20 md:grid-cols-2">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">Do more workers help?</h2>
          <p className={QUIET}>
            Not always. Outside spinning, {FACTS.slower} changes made the program slower. All{" "}
            {FACTS.slowerMoreEnergy} of them also used more energy. {FACTS.slowerSmall} of them ran
            the smallest task size.
          </p>
        </div>
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">Is a timer enough?</h2>
          <p className={QUIET}>
            Mostly. Assuming that energy follows time gave the right direction in{" "}
            {FACTS.ruleCorrect} of {FACTS.decided} cases. A small model that also counts busy cores
            got {FACTS.modelCorrect}. Its whole advantage came from spinning.
          </p>
        </div>
      </section>

      <Section
        id="install"
        title="How do I measure my own code?"
        intro={
          <>
            joulegap runs two commands in random order, reads the processor&apos;s own energy
            counter, and tells you whether the difference is real. You need{" "}
            <a href="https://docs.astral.sh/uv/" className={TEXT_LINK}>
              uv
            </a>
            . On Windows it needs no administrator rights or extra driver.
          </>
        }
      >
        <div className="grid gap-x-12 gap-y-8 lg:grid-cols-[2fr_3fr]">
          <div className="min-w-0">
            <TerminalBlock label="Install" commands={INSTALL_COMMANDS} />
            <dl className="mt-6">
              {TOOL_COMMANDS.map(({ name, effect }) => (
                <div key={name} className="grid gap-x-4 py-2 sm:grid-cols-[6rem_1fr]">
                  <dt className="font-mono text-sm leading-7 font-medium">{name}</dt>
                  <dd className="leading-7 text-quiet">{effect}</dd>
                </div>
              ))}
            </dl>
            <p className={QUIET}>
              The{" "}
              <a href={docUrl("docs/USAGE.md")} className={TEXT_LINK}>
                usage guide
              </a>{" "}
              lists every option.
            </p>
          </div>
          <div className="min-w-0">
            <TerminalBlock
              label="A prime counter with one worker against six"
              commands={[COMPARE_COMMAND]}
              output={EXAMPLE_OUTPUT}
            />
          </div>
        </div>
      </Section>

      <Section id="limits" title="What does this not show?">
        <ul className="grid gap-x-16 gap-y-6 leading-7 text-quiet md:grid-cols-2">
          <li>
            <strong className="block font-semibold text-ink">One laptop</strong>
            Every result comes from an AMD Ryzen 5 5625U with a low power limit. A desktop or a
            server may behave differently.
          </li>
          <li>
            <strong className="block font-semibold text-ink">The processor only</strong>
            Screen and disk are not counted, and memory probably is not. The counter was not checked
            against a wall-power meter.
          </li>
          <li>
            <strong className="block font-semibold text-ink">An open question</strong>
            With boost off, some changes moved closer together and others further apart. The study
            cannot say what a power limit does overall.
          </li>
          <li>
            <strong className="block font-semibold text-ink">One study</strong>
            Nobody has repeated it on another machine yet. The{" "}
            <a href={docUrl("docs/PROTOCOL.md")} className={TEXT_LINK}>
              protocol
            </a>{" "}
            and the{" "}
            <a href={`${REPO_URL}/tree/main/results/main`} className={TEXT_LINK}>
              raw runs
            </a>{" "}
            are public, so you can check them.
          </li>
        </ul>
      </Section>

      <DemoVideo />

      <ProjectPosts />
    </main>
  );
}
