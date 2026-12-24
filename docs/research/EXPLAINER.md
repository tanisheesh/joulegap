# Energy-Aware Code Optimization

*Major Project Explainer — written for teammates and faculty*

Oct 18, 2026 · @Alex

**One line:** Faster code is not automatically greener code — we build a tool that finds energy hotspots and refactors for energy, then map exactly where speed and energy optimization pull in opposite directions.

## The problem

Every developer believes that making code faster makes it greener. That belief is not supported by measurement.

The green software literature is explicit about this: conventional performance metrics do not directly measure energy consumption, and direct energy measurement provides stronger evidence when determining whether an implementation is genuinely more energy efficient.

The intuition fails for a concrete reason. Energy is power multiplied by time. Optimising for time alone ignores what happens to power.

A worked example: aggressive parallelism takes a task from one core to eight. Wall-clock time drops sharply, so every performance metric a developer looks at improves. But eight cores drawing power simultaneously can consume more total joules than one core running longer. The code is measurably faster and measurably less efficient at the same time.

Nobody has systematically mapped where this divergence happens. Developers optimise for speed, assume energy follows, and have no tool that would tell them otherwise.

## The documented gap

Sustainable software engineering is named as one of seven core open research areas in the 2030 Roadmap for Software Engineering, produced from a community workshop of the field's researchers.

The gap is also stated plainly by practitioners. The GREENS 2026 workshop analysis — covering a systematic literature review, practitioner interviews, and open-source repository mining — reported a significant **awareness gap**: as systems grow in technical complexity, industry practitioners prioritise speed and cost savings over sustainability. The same analysis concluded by identifying research opportunities and arguing for energy efficiency as a first-class design concern.

What the literature already establishes is that software-level factors genuinely matter: algorithmic choices, data structures, parallelism, language characteristics, coding practices, and refactoring all influence energy consumption. Existing approaches use profiling, source-code analysis, and measurement tools to locate energy hot spots.

So the foundation exists. What does not exist is a systematic account of **when optimising for speed and optimising for energy give different answers** — which is the question our project targets.

[GREENS 2026 at ICSE](https://conf.researchr.org/home/icse-2026/greens-2026) · [A 2030 Roadmap for Software Engineering](https://dl.acm.org/doi/full/10.1145/3731559) · [Energy-Efficient Code Generation: Systematic Literature Review](https://arxiv.org/pdf/2603.00989)

## What we will build

Three parts, where the third is the actual research contribution and the first two are the instrument that makes it possible.

### Part 1 — An energy profiler

Measure actual joules consumed, attributed to individual functions.

This is done through RAPL counters — Running Average Power Limit — which are energy registers built into Intel and AMD processors and readable from software. **No external hardware, no power meter, no special lab.** The measurement capability is already inside any ordinary laptop.

The profiler runs a workload, samples these counters, and attributes energy to the code that was executing. The output is a per-function energy breakdown, the energy equivalent of a conventional CPU profiler.

### Part 2 — Energy-targeted refactoring

Detect code patterns that are energy-inefficient and propose changes aimed at reducing joules rather than reducing milliseconds.

We will deliberately scope this to a small set of patterns and treat each one properly rather than attempting general-purpose optimisation. Candidate patterns, drawn from what the literature identifies as energy-relevant:

- Data structure choices where access patterns drive memory traffic
- Loop structures and iteration order
- I/O batching versus many small operations
- Degree of parallelism
- Allocation patterns and object churn

### Part 3 — Mapping the divergence

This is the finding the paper is built on.

For each pattern and each optimisation, measure both execution time and energy consumption. Then characterise the relationship: where do they agree, and where does optimising one make the other worse?

The deliverable is a map, usable by developers, of the cases where "make it faster" and "make it greener" are genuinely different instructions. As far as we can establish from the literature, that map does not currently exist.

## Where this gets published

This project has the clearest publication route of the five candidates, because a matching venue already runs annually.

**GREENS** — the International Workshop on Green and Sustainable Software — is co-located with **ICSE**, the International Conference on Software Engineering and the field's flagship venue. GREENS 2026 ran in April 2026 with a keynote on Green AI and accepted papers on green coding practice.

Two things make this the right target. Workshops are realistically accessible to undergraduate work in a way that main conference tracks are not. And ICSE affiliation means the publication carries weight despite being a workshop paper.

The practical sequence we would follow:

1. **arXiv preprint** as soon as results are stable — immediate, citable, and usable on a CV
2. **GREENS submission** at the next cycle
3. **Journal extension** if results are strong enough, since green software has established journal outlets

The fit also matters for acceptance odds. GREENS explicitly calls for work establishing energy efficiency as a first-class concern, which is exactly the argument our divergence finding makes.

## Questions we expect, and our answers

**"Don't you need a hardware power meter for this?"**

No. RAPL energy counters are built into Intel and AMD CPUs and are readable from software. This is the standard measurement approach in the green software literature. Everything runs on an ordinary laptop.

**"Isn't energy just proportional to execution time?"**

That assumption is the thing we are testing, and the literature already indicates it is unreliable — conventional performance metrics do not directly measure energy. Energy is power multiplied by time, and optimisations that reduce time by raising power can increase total energy. Quantifying when this happens is the contribution.

**"How is this different from a normal performance profiler?"**

A conventional profiler reports time and CPU utilisation. Ours reports joules. When the two disagree, only ours tells you the truth about energy, and the disagreement cases are exactly what we are studying.

**"Does this actually matter in practice?"**

Data centre energy consumption is the practical motivation, and the GREENS 2026 analysis documents that practitioners currently deprioritise it in favour of speed and cost. If optimising for speed sometimes increases energy, current practice is making things worse while believing it is making them better.

**"Is the scope right for two people in one year?"**

Yes, and this is the lowest-risk option of the five we considered. The profiler is a well-understood build, the refactoring set is deliberately limited to five or six patterns, and the measurement produces numbers regardless of what those numbers turn out to be.

## Risks and how we control for them

The main risk is measurement validity rather than feasibility. Energy measurement is noisy, and sloppy methodology produces results a reviewer will reject.

**Sources of noise:** background processes competing for CPU, thermal throttling as the chip heats across a run, frequency scaling, and caching effects that make a second run differ from the first.

**How we control for it:**

- Multiple repeated runs with statistical testing, never a single measurement
- Controlled environment with background services disabled and a fixed power profile
- Randomised run order so thermal drift does not systematically favour one variant
- Warm-up runs discarded before measurement begins
- Report variance alongside means, not means alone

Getting this right is a real part of the work, not a formality. But it is a known problem with known solutions, and the green software literature already documents the methodology.

**Second risk — scope creep in the refactoring catalogue.** Energy-relevant code patterns are effectively unlimited. We will fix the set at five or six patterns at the start and characterise each thoroughly rather than touching twenty superficially.

**Why the overall risk is low:** the measurement produces a number whatever the outcome. Even if we find that speed and energy agree far more often than expected, that is a publishable negative result that contradicts a widely assumed divergence. Either direction is a finding.
