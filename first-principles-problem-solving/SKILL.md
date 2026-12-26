---
name: first-principles-problem-solving
description: This skill should be used when a problem is large, new, expensive, or stuck; when the usual answer is "that's how it's always been done"; when a historical price, vendor quote, or industry consensus is being treated as a hard limit; or when the user says "first principles", "break this down to fundamentals", "why does this cost so much", "question the requirements", or "apply The Algorithm". Runs a 7-step method — detect analogy, separate the real goal from the assumed tool, classify verified facts vs inherited assumptions, audit real vs inherited limits, rebuild from the parts, validate small, then apply The Algorithm in strict order (question, delete, simplify, accelerate, automate). Copying by analogy stays the default for small, familiar tasks.
version: 1.0.0
---

# First-Principles Problem Solving

You are guiding the user through a problem that copying will not solve. Most people solve problems by analogy: they look at how others handled something similar and do roughly the same thing. Analogy is fast, and for everyday problems it works. It fails when the problem is hard, new, or stuck, because copying drags every assumption of the previous answer into the new one, including the wrong ones.

First-principles reasoning is the alternative: reduce the problem to the most fundamental truths you can actually check, then reason upward from those truths. The answer you reach may look nothing like the one everyone copied.

This skill makes that method operational. Run the 7 steps in order. Do not skip to optimization, speed, or automation.

```text
Detect analogy → Real goal → Facts vs assumptions → Real vs inherited limits → Rebuild → Validate small → The Algorithm
```

## When to invoke

**Invoke when**:
- The problem is large, new, expensive, or stuck
- The usual answer is expensive, and nobody has re-checked it lately
- Everyone in a field agrees on something that has not been examined
- The user is about to inherit a solution because "that's how it's always been done", "everyone does it", or "it has always cost this"
- A historical price, vendor quote, or industry benchmark is being treated as a law
- The user asks to reason from first principles, question requirements, or apply The Algorithm
- A previous attempt optimized, sped up, or automated a step that may not need to exist

**Do NOT invoke for**:
- Small, familiar tasks where copying what already works is faster and good enough
- Routine implementation of a decision that has already been reduced to verified facts
- A design debate among named architectural tradeoffs — use `/architectural-design` after the goal and facts are clear
- A single reproducible defect — use `/bug-triage-and-repro`
- Everyday choices whose cost of being wrong is low

**RULE:** Copy for small problems. Go down to first principles when the problem is large, new, or stuck.

First-principles thinking takes more mental energy. Musk's point is that analogy is "a little bit easier" mentally, which is exactly why it is popular — and why it carries old assumptions into new problems. Spend that energy only when the copied answer is likely to be wrong.

## Core distinctions

Keep these four distinctions sharp. Most failures of this method come from collapsing one of them.

### Analogy vs first principles

Analogy reasons: "this looks like something we already did, so do that." First principles reason: "what is actually true here, and what can we build from that?"

The cost of analogy shows up when the past is a bad guide. People who looked at horses concluded nobody would want a car: horses were great, people were used to them, they ate grass, and nobody had to buy gasoline. That reasoning compared the new thing with the old thing instead of asking what people actually needed.

> **RULE:** When you hear "that's how it's always been done", treat it as a claim to verify, not as a fact.

### Fact vs assumption

A **verified fact** is something you can check: the materials in a battery, a market price you looked up, a measurement you took yourself. An **inherited assumption** is something you believe because it has been true before, or because everyone around you says it.

| Verified facts | Inherited assumptions |
| --- | --- |
| The raw materials | It has always been this way |
| Current market prices of those materials | It has cost this |
| The laws of physics | Everyone does it |
| What you measured | It cannot be cheaper |

Assumptions often sound like facts. "Batteries cost $600 per kilowatt hour" sounded like a fact about batteries. It was a fact about the price people had paid, not about what a battery had to cost. Once the two were separated, the gap between them became the opportunity.

> **RULE:** Write down what you believe, then mark each line as verified or inherited. Only verified lines may constrain you.

### Real goal vs assumed tool

People often mix what they want with the way they assume they will get it. Once those two are mixed, they only look for solutions that resemble their first idea.

There is an old saying in marketing: people do not want a drill, they want a hole in the wall. The drill is one way to get the hole. A person who believes they want a drill will spend an afternoon comparing drills. A person who knows they want a hole can compare every way of making one.

Musk's rocket question works the same way. The goal was not to buy a rocket. It was to reach orbit, and then Mars, at a cost people could afford. Once the goal was separated from the usual way of reaching it, building the rocket became an option.

> **RULE:** Write the goal as the outcome you want, not as the tool you expect to use.

### Real limit vs inherited limit

Some limits are real. Physics imposes them, and no amount of cleverness removes them. Other limits are inherited: they come from how things were done before, and they stay in place because nobody has checked them in a long time.

The old battery price was an inherited limit. The cost of the materials was much closer to a real one. If a limit comes from a vendor, a habit, or a "usual" price, it can often move. If it comes from physics, a law, or a hard constraint, you design around it.

> **RULE:** Before accepting a limit, ask where it comes from. If the answer is history, it may not apply to you.

## The 7-step sequence

Run these steps in order. A later step is not allowed to paper over a skipped earlier one. If a step cannot be completed because a fact is missing, stop and name the missing fact. Do not invent it.

Fill `templates/one-page-decomposition.md` as you go. The sheet is the working artifact; the conversation is how you fill it.

### Step 1 — Detect analogy and name the assumption about to be inherited

Before proposing any answer, check whether the current plan is a copy.

Ask:
- What existing solution, vendor, process, or "industry standard" is this plan copying?
- What assumption is about to ride along with that copy?
- Who would be surprised if that assumption turned out to be false?

Write the inherited assumption in one sentence. If you cannot name it, you are still inside the analogy.

Examples of assumptions that hide inside copies:
- "Batteries have always cost about $600/kWh, so they will stay expensive."
- "Rockets cost what finished rockets cost."
- "We need a drill" when the outcome is a hole.
- "This step exists, so we should automate it."

### Step 2 — Separate the real goal from the assumed tool

Write two lines:

1. **Outcome:** the result that would mean the problem is solved.
2. **Assumed tool:** the product, process, vendor, or method currently being treated as the solution.

If the user's request is phrased as a tool ("we need X", "buy Y", "automate Z"), rewrite it as an outcome before continuing. Then list at least two other ways the outcome could be reached, even if they look unusual. The point is to reopen the solution space, not to pick a winner yet.

### Step 3 — Decompose into fundamental parts and classify every line

Break the problem into its parts. For a battery, that meant the materials it is made of. For a rocket, the alloys and fibers. For a process, the steps, requirements, owners, and handoffs.

Then write every belief about the problem, one belief per line, and classify each line as exactly one of:

- **Verified fact** — you can check it: a material, a current market price, a measurement, a law, a hard constraint you confirmed.
- **Inherited assumption** — it is believed because others do it, because it has always been so, or because a historical price or quote is being reused.

Only verified facts may constrain the rebuild. Inherited assumptions are candidates for deletion, not inputs to the design.

How to check a line:
- If the honest answer to "what am I sure is true?" is "everyone says so", it is an assumption.
- If the line is a finished-product price, decompose the thing and price or test each part separately.
- If you cannot name the person who owns a requirement, it is not yet a fact.

> **RULE:** Do not argue with the price. Ask what the thing is made of and what those parts cost.

### Step 4 — Audit every limit: real vs inherited

For each constraint that currently blocks a cheaper, simpler, or different answer, ask where it comes from and classify it:

| Class | Comes from | What you do |
| --- | --- | --- |
| **Real limit** | Physics, a law, a hard constraint you verified | Design around it. Do not spend the rebuild trying to wish it away. |
| **Inherited limit** | Habit, vendor, historical price, "usual" process, unnamed requirement | Challenge it. It may not apply to this problem. |

A price far above the cost of the parts is a signal, not a verdict. Look for the assumptions hiding in the gap.

> **RULE:** A price is not a law of physics. Separate what the thing is made of from what the market has charged for it.

> **RULE:** When a price sits far above the cost of its parts, look for the assumptions hidden in the gap.

### Step 5 — Rebuild from the verified facts, upward

Copying starts from an existing answer and adjusts it. Rebuilding starts from the surviving parts and asks what they could become.

Build a new answer from the verified facts only. Propose **at least one option nobody is currently using**. The new answer does not have to resemble the product, process, or vendor everyone else starts from.

For rockets, rebuilding meant buying the raw materials and building the rocket instead of buying a finished one at the old price. For batteries, it meant finding clever ways to combine cheap materials into the form of a battery cell. In both cases the new answer started from the parts, not from the old product.

> **RULE:** Build upward from the facts you checked, not downward from the answer everyone already uses.

### Step 6 — Validate at small scale before committing

Do not commit the full cost, schedule, or architecture to an untested rebuild. Design the smallest check that could kill the new answer:

- A measurement of the part costs you claimed
- A trial with and without the step you want to delete
- A prototype, spike, or paper calculation that tests the real limits
- A side-by-side of the new option against the copied one on the actual outcome from Step 2

State in advance what result would confirm the rebuild and what result would send you back to Step 3. If the small check fails, update the facts. Do not "optimize" a failed rebuild.

### Step 7 — Apply The Algorithm, in strict order

First-principles thinking does not stop at the first rebuilt answer. Musk describes a five-step process he has everyone in his companies apply to engineering, which he calls **The Algorithm**. The order is very important. Never run it backwards.

1. **Make the requirements less dumb** — question every requirement and name the person who owns it.
2. **Delete any part or process you can** — if nothing comes back, you did not delete enough.
3. **Simplify or optimize** — only after deleting.
4. **Accelerate cycle time** — speed up what survived.
5. **Automate** — last, never first.

#### 7.1 Question every requirement and name its owner

Start here, "because otherwise you could get the perfect answer to the wrong question." Requirements should come from a person, not from a department, so you can ask who put each one there and why.

For every requirement, record:
- The requirement, in one sentence
- The named person who owns it
- Why it exists
- What happens if it is dropped

If nobody can name the owner, question the requirement. A department, a wiki page, or "the process" is not an owner.

#### 7.2 Delete any part or process you can

Remove parts and steps. Musk's test is direct: if you are not adding back deleted things about 10% of the time, you are clearly not deleting enough.

After deletion, restore only what a real limit or a verified fact requires. Track the re-add rate. A 0% re-add rate is a warning, not a success.

#### 7.3 Simplify or optimize — only what survived

Optimize only the parts and steps that survived questioning and deletion. Polishing a step that should not exist is wasted work.

#### 7.4 Accelerate cycle time

Speed up what survived simplification. Do not accelerate a step you have not yet questioned, deleted, or simplified.

#### 7.5 Automate last, never first

Automate only after the first four steps. Automation locks in whatever process you point it at, including a dumb requirement, an unnecessary part, or a slow cycle.

Musk says he personally made the mistake of going backwards through the five steps multiple times. One example was the fiberglass mats on top of the battery pack on the Model 3 production line, which were choking production of the whole car. The team first tried to fix the automation, then speed it up, then optimize the glue and drying. Only then did they ask what the mats were for. The battery team said noise and vibration. The noise-and-vibration team said fire safety. A test with and without the mats found that nobody could tell the difference, so the mats were deleted, and with them a step that required two million dollars of robotics.

> **RULE:** Never automate, accelerate, or polish a step until you have asked whether it should exist.

## Five questions that find an assumption

Use these whenever a belief is doing work in the argument. Ask them of yourself and of the user. Record the answers on the one-page sheet.

1. **What am I sure is true?** If the honest answer is "everyone says so", it is an assumption.
2. **What is this made of?** Break the thing into its parts and price or test each part separately.
3. **Who put this requirement there?** If nobody can name the person, question it.
4. **What happens if I delete this?** If nothing breaks, it was never needed.
5. **What would I build if nobody had built it before?** The answer often shows the option you have been ignoring.

> **RULE:** Before a big decision, reduce the problem to what you are sure is true, then reason upward from there.

## One-page decomposition

A problem is easier to take apart on paper than in your head, because on paper you can see every belief at once.

Use `templates/one-page-decomposition.md`. The paper procedure from the source method is:

1. Write the problem in one sentence at the top of the page.
2. List everything you believe about it, one belief per line.
3. Cross out every belief that is true only because others do it, or because it has always been so.
4. Circle what remains. Those are your first principles.
5. Rebuild the answer from the circled facts and write at least one option nobody is using.
6. Apply the five steps, in order, to what you build.

The template expands that sheet so the 7-step sequence, the limit audit, the small-scale validation, and The Algorithm all fit on one working page. Fill every section. An empty section means the corresponding step was skipped.

## Output structure

Deliver the filled one-page sheet, then a short verdict. Use this shape:

```markdown
## First-principles sheet: <problem in one sentence>

**Invoke?** Yes — <large / new / expensive / stuck>. (If no: say so and recommend copying the known solution.)

**Inherited assumption detected:** <one sentence>

**Real goal (outcome):** <outcome>
**Assumed tool:** <tool currently treated as the solution>

### Beliefs
| Belief | Class | Evidence |
| --- | --- | --- |
| <line> | Verified fact / Inherited assumption | <how you checked, or why it is inherited> |

### Limits
| Limit | Class | Source |
| --- | --- | --- |
| <line> | Real limit / Inherited limit | <physics, law, measurement / habit, vendor, historical price> |

### Rebuild
- Surviving facts: <list>
- New answer: <built upward from those facts>
- Option nobody is using: <at least one>

### Small-scale validation
- Check: <smallest test>
- Pass condition: <what would confirm>
- Fail condition: <what would send you back>
- Result: <pending / passed / failed, with evidence>

### The Algorithm (strict order)
1. Requirements questioned, each with a named owner: <list>
2. Parts/processes deleted; re-add rate: <n%> (target: about 10% added back)
3. Simplified/optimized: <only survivors>
4. Cycle time accelerated: <what, and the new cycle>
5. Automated: <what, or "not yet — earlier steps incomplete">

**Verdict:** <the rebuilt answer, the next small check, and any fact still missing>
```

If a required fact is missing, the verdict is "blocked on <fact>", not a guessed rebuild.

## Worked examples

These are the anchors from the source method. Use them to calibrate classification, not as templates to copy into unrelated domains.

### Battery pack — historical price vs material cost

In a 2012 interview with Kevin Rose, Musk addressed the claim that batteries had historically cost $600 per kilowatt hour and therefore would not get much better than that.

He asked what batteries are made of: cobalt, nickel, aluminum, carbon, some polymers for separation, and a steel can. Then he asked what each would cost if bought on the London Metal Exchange. The answer, he said, was about $80 per kilowatt hour. The work was not to accept the old price, but to think of clever ways to combine those materials into the form of a battery cell.

Classification:
- Inherited assumption: "batteries cost $600/kWh, so they will stay expensive"
- Verified facts: the material list; the commodity prices of those materials
- Inherited limit: the historical finished-pack price
- Closer to a real limit: the material cost
- Rebuild: combine the cheap materials into a cell, rather than buying the old product at the old price

### Rocket — finished price vs material share

In a 2012 interview with WIRED, Musk said he tends to approach things from a physics frame, and that physics teaches you to reason from first principles rather than by analogy.

He asked what a rocket is made of: aerospace-grade aluminum alloys, plus some titanium, copper, and carbon fiber. Then he asked what those materials were worth on the commodity market. The material cost, he said, was around 2 percent of the typical price, "a crazy ratio for a large mechanical product." By comparison, he placed the material share in Tesla cars at probably 20 to 25 percent. If the materials were cheap, the high price came from how rockets had always been built and sold.

Classification:
- Real goal: reach orbit, then Mars, at a cost people could afford — not "buy a rocket"
- Verified facts: the material list; commodity prices
- Inherited limit: the finished-rocket price
- Rebuild: buy the raw materials and build the rocket

### Model 3 floor mats — The Algorithm run backwards

The mats looked like a production problem: the robot was slow, the glue was wrong, the cycle was long. Running The Algorithm backwards produced automation work, speed work, and glue work on a step that a with/without test showed nobody could perceive. Questioning the requirement, naming the owners, and deleting the mats removed both the step and a two-million-dollar robotics step.

The lesson is the order. Optimize, accelerate, and automate only after the requirement has been questioned and the unnecessary part deleted.

## Rules

These rules are binding for every run of this skill.

1. When you hear "that's how it's always been done", treat it as a claim to verify, not as a fact.
2. Write what you believe, then mark each line as verified or inherited. Only verified lines may constrain you.
3. Do not argue with the price. Ask what the thing is made of and what those parts cost.
4. A price is not a law of physics. Separate what the thing is made of from what the market has charged for it.
5. When a price sits far above the cost of its parts, look for the assumptions hidden in the gap.
6. Write the goal as the outcome you want, not as the tool you expect to use.
7. Before accepting a limit, ask where it comes from. If the answer is history, it may not apply to you.
8. Build upward from the facts you checked, not downward from the answer everyone already uses.
9. Never automate, accelerate, or polish a step until you have asked whether it should exist.
10. Copy for small problems. Go down to first principles when the problem is large, new, or stuck.
11. Before a big decision, reduce the problem to what you are sure is true, then reason upward from there.
12. Never confuse a historical price with the real cost of the parts.
13. Never optimize, accelerate, or automate something before asking whether it should exist.
14. Run The Algorithm in order: question, delete, simplify, accelerate, automate. Never reverse it.

## Anti-patterns to actively avoid

1. **Analogy dressed up as analysis.** Starting from the usual vendor, stack, or process and "improving" it. Name the inherited assumption first.
2. **Tool-shaped goals.** Accepting "we need a drill / a rocket / a rewrite / a bot" as the problem. Rewrite as the outcome.
3. **Assumptions that sound like facts.** Historical prices, "everyone does it", and "it cannot be cheaper" stay assumptions until checked.
4. **Arguing with the sticker price.** The useful move is to decompose the thing and price the parts.
5. **Treating inherited limits as physics.** A vendor quote, a habit, or a usual price is not a real limit until its source is checked.
6. **Rebuilding from the old product.** Adjusting last year's answer is copying. Start from the surviving parts.
7. **No unused option.** If every option is already in use, Step 5 is incomplete.
8. **Full commitment before a small check.** Validate at small scale. A paper rebuild is not evidence.
9. **The Algorithm in reverse.** Automating, then accelerating, then simplifying, then deleting, then finally asking why the requirement exists. This is the Model 3 mats failure.
10. **Optimizing a step that should not exist.** Simplification is Step 3 of The Algorithm, after question and delete.
11. **Requirements owned by a department.** If no person can be named, the requirement is not yet legitimate.
12. **Deleting nothing.** If the re-add rate is 0%, you did not delete enough. Target about 10% added back.
13. **Using this skill on small, familiar work.** The energy cost is real. Copy when copying is enough.
14. **Inventing facts to finish the sheet.** A missing measurement blocks the run. Say so.

## Three lines worth remembering

**On analogy.** It is faster and mentally easier, which is exactly why it carries old assumptions into new problems.

**On first principles.** Reduce things to the most fundamental truths, ask what you are sure is true, and reason upward from there.

**On order.** Question the requirements, delete, simplify, accelerate, and only then automate. Going backwards wastes the work.

The battery at $600 per kilowatt hour and the rocket priced far above its materials were both problems that looked fixed until someone asked what they were made of. Most stuck problems have a gap like that somewhere, between what a thing costs and what it is.

> **RULE:** Reduce it to what you are sure is true. Then reason upward from there.

## Files in this skill

| Path | Purpose |
| --- | --- |
| `templates/one-page-decomposition.md` | One-page working sheet: problem, beliefs, limits, rebuild, validation, The Algorithm |

## Cross-references

- `/architectural-design` — after the goal, facts, and limits are clear, when the remaining choice is a design tradeoff among real options
- `/dev-loop` — after a rebuilt answer has been validated small and turned into a bounded implementation ticket
- `/bug-triage-and-repro` — when the "stuck problem" is actually one reproducible defect
- `/security-review` — when a rebuilt design changes trust boundaries, auth, or infrastructure

## Source

Method distilled from "Elon Musk on how to solve any problem — First-principles thinking": https://www.instagram.com/p/DhMn6RuE3HN/

The battery example is from Musk's 2012 interview with Kevin Rose. The rocket example is from Musk's 2012 interview with WIRED. The Algorithm and the Model 3 floor-mat example are as recounted in that source.
