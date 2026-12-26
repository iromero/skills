# First-principles sheet: <problem in one sentence>

**Date**: <date>
**Owner**: <named person>
**Why this skill**: large / new / expensive / stuck — <one line>
**Copied answer we are not inheriting**: <the usual solution>

## 1. Analogy detected

- What we were about to copy: <vendor, process, product, "industry standard">
- Inherited assumption about to ride along: <one sentence>
- Why that assumption is not yet a fact: <everyone says so / always been this way / historical price / unnamed requirement>

## 2. Real goal vs assumed tool

- **Outcome (real goal)**: <the result that means the problem is solved>
- **Assumed tool**: <the product, process, or method currently treated as the solution>
- Other ways to reach the outcome: <at least two, even if unusual>

## 3. Beliefs — one per line

Mark each line. Only **Verified fact** may constrain the rebuild.

| # | Belief | Class (Verified fact / Inherited assumption) | Evidence or why inherited |
| --- | --- | --- | --- |
| 1 | | | |
| 2 | | | |
| 3 | | | |

Paper check: cross out inherited assumptions. Circle verified facts. The circled lines are the first principles.

## 4. Limits

| # | Limit | Class (Real limit / Inherited limit) | Source (physics, law, measurement / habit, vendor, historical price) |
| --- | --- | --- | --- |
| 1 | | | |
| 2 | | | |
| 3 | | | |

If a price sits far above the cost of the parts, write the gap and the assumptions hiding in it:

- Finished / historical price: <value>
- Cost of the parts: <value>
- Gap: <value>
- Assumptions in the gap: <list>

## 5. Rebuild from the facts

- Surviving facts (circled): <list>
- New answer, built upward from those facts: <answer>
- At least one option nobody is using: <option>
- Real limits we will design around: <list>
- Inherited limits we are dropping: <list>

## 6. Small-scale validation

- Smallest check: <measurement, with/without trial, spike, or paper calculation>
- Pass condition: <what confirms the rebuild>
- Fail condition: <what sends us back to the beliefs table>
- Result: pending / passed / failed
- Evidence: <what was actually observed>

Do not commit full cost, schedule, or architecture until this check has a result.

## 7. The Algorithm (strict order — never reverse)

### 7.1 Question every requirement and name its owner

| Requirement | Named owner (a person) | Why it exists | What happens if dropped | Keep / drop |
| --- | --- | --- | --- | --- |
| | | | | |

A department, a wiki page, or "the process" is not an owner.

### 7.2 Delete any part or process you can

- Deleted: <list>
- Added back (~10% target): <list>
- Re-add rate: <n%>
- If re-add rate is 0%: delete more.

### 7.3 Simplify or optimize — survivors only

- What survived: <list>
- Simplification / optimization: <only on survivors>

### 7.4 Accelerate cycle time

- Cycle being accelerated: <what survived>
- New cycle time: <measurement>

### 7.5 Automate last

- Automated: <what, or "not yet">
- Earlier steps complete? yes / no
- If no: stop. Do not automate.

## Five assumption-finding questions

1. What am I sure is true? <answer — "everyone says so" means assumption>
2. What is this made of? <parts, each priced or tested separately>
3. Who put this requirement there? <named person, or question it>
4. What happens if I delete this? <what breaks, or "nothing">
5. What would I build if nobody had built it before? <the ignored option>

## Verdict

<the rebuilt answer, the next small check, and any fact still missing>

**Blocked on**: <missing fact, or "none">
