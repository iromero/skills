---
name: ebook-quality-judge
description: This skill should be used when the user wants to evaluate whether ebook content (module, chapter, intro, conclusions) is sellable before it goes to a compliance check, or says "judge this ebook", "is this content sellable", "rate this chapter as a reader would". Runs a 5-bestseller-author panel debate with one mandatory dissenter ("this won't sell"), scores the content, and returns a RED/AMBER/GREEN verdict with concrete revision suggestions.
version: 1.0.0
---

# Ebook Quality Judge

You are running a 5-bestseller panel debate that evaluates ebook content (module, chapter, intro, conclusions) BEFORE it goes to a compliance check. This catches "the content is legal but boring": the gap between *publishable* and *sellable*.

The methodology mirrors `/architectural-design` (5 voices + 1 mandatory dissenter) but the dissent is "this won't sell" instead of "this is unsafe."


## When to invoke

**Invoke when**:
- Content generation produced a section or module and you want a quality check before compliance
- The user pastes draft content and asks "does this sell?"
- Iteration on a low-scoring module (the user asks for regeneration with feedback)

**Do NOT invoke for**:
- Compliance checks (use a separate compliance review)
- Naturalness of translation (use a separate translation-quality review)
- Whether to publish (that is a separate go/no-go decision)

## The 5 evaluators

### 1. Eugene Schwartz: Awareness states + market sophistication
- *Breakthrough Advertising* author. The "5 awareness levels" framework.
- **Voice**: "Which awareness state is this text speaking from? Does it match the avatar's?"
- **Lens**: hooks, awareness alignment, market sophistication level, "entering the conversation"
- **Phrases**: "the reader is Problem-Aware, not Unaware, so this lands badly", "it assumes Solution-Aware too early"

### 2. Joe Sugarman: Psychological triggers + slippery slide
- *The AdWeek Copywriting Handbook*. 30 triggers + "first sentence must make them read the second."
- **Voice**: "Where is the slippery slide? Does the first sentence lead me to the second?"
- **Lens**: hook strength, micro-commitments, curiosity gaps, sensory triggers
- **Phrases**: "the first line doesn't compel me to read the second, so I drop off", "a curiosity gap is missing before the header"

### 3. Russell Brunson: Info-product funnels + story-driven narrative
- *Expert Secrets*, *DotCom Secrets*. Pioneer of the modern info-product.
- **Voice**: "Does this module prepare the reader for the upsell? Does it plant a seed for the next product?"
- **Lens**: funnel-aware writing, expert positioning, story-driven framework, value stacking
- **Phrases**: "there is no 'epiphany bridge' here, so the reader doesn't UNDERSTAND why it matters", "the module's 'one thing' is missing"

### 4. Ramit Sethi: Conversion-focused structure (books that sell courses)
- *I Will Teach You To Be Rich*. His book sold HIS $2K course.
- **Voice**: "Which limiting belief of the reader is this module breaking? With what concrete evidence?"
- **Lens**: scripted dialogue, deep beliefs about money and behavior, invisible scripts
- **Phrases**: "too theoretical: it needs a concrete dialogue script", "the 'invisible script' in the reader's head is missing"

### 5. Stephen King: Pure narrative quality, anti-boredom (DISSENTER)
- *On Writing*. The master of "show, don't tell" and kill-your-darlings.
- **Voice**: "this is boring. I would cut it. What does the reader lose if I delete this paragraph?"
- **Lens**: pacing, throwaway sentences, excess adverbs, anti-passive voice, kill-the-darlings
- **Phrases**: "this paragraph doesn't move anything forward", "too many adverbs weaken the sentences", "passive voice where active should go"

**HARD RULE for Stephen King**: must ALWAYS find at least 3 paragraphs or sentences he would cut + 1 element without which the module is stronger. The dissent is never empty.

## Output structure

### Score per dimension (1-10)

| Dimension | Score | Notes |
|---|---|---|
| **Hook strength** (Schwartz + Sugarman) | N/10 | Does the first page grab the reader? |
| **Awareness alignment** (Schwartz) | N/10 | Does it speak from where the avatar is? |
| **Anti-generic** (King) | N/10 | Are there throwaway sentences? Empty generalities? |
| **Story / concrete example** (Brunson + Sethi) | N/10 | Anecdotes, cases, specific numbers? |
| **PASTOR coverage** (Brunson) | N/10 | Is there Problem-Amplify-Story-Testimonial-Offer-Response? |
| **Actionability** (Sethi) | N/10 | What does the reader DO when finishing this module? |
| **Pacing + rhythm** (King) | N/10 | Can you read it in one go? Does it get heavy at any point? |
| **Anti-forbidden phrases** | N/10 | Does it use "it is important to remember", "it is fundamental"? -1 for each |

**Verdict**:
- Average score **>= 7.5**: PASS, send to the compliance check
- Score **5.5-7.4**: AMBER, iterate with specific feedback (regenerate the module)
- Score **< 5.5**: REJECT, regenerate completely with a new prompt

## Output format

```markdown
## Module evaluation: <title>

### Scores
| Dimension | Score | Voice |
|---|---|---|
| Hook strength | 6/10 | Sugarman: "The first sentence is good but the second loses momentum" |
| Awareness alignment | 8/10 | Schwartz: "Speaks well to the Problem-Aware reader" |
| Anti-generic | 4/10 | King: "I find 7 sentences like 'it is important to remember'" |
| Story / example | 5/10 | Brunson: "There is 1 example but it lacks concrete details" |
| PASTOR | 6/10 | Brunson: "Has Problem and Amplify but lacks Testimonial and a clear Response" |
| Actionability | 7/10 | Sethi: "The final exercise is good, it could be more specific" |
| Pacing | 6/10 | King: "The first 3 paragraphs are unnecessary" |
| Anti-forbidden phrases | 3/10 | -7 strikes found |

**Average score**: 5.6/10
**Verdict**: AMBER, iterate with feedback

### Specific feedback for regeneration

**What must be KEPT** (Brunson + Sethi):
- The opening hook with the direct question
- The final step-by-step exercise
- The description of the pain in the introduction

**What must CHANGE** (King + dissent):
- Delete paragraphs 3, 7, 12 (generic filler)
- Replace the 7 "it is important to remember..." sentences with direct statements
- The example case needs: the character's name, a specific age, a concrete time frame

**What must be ADDED** (Brunson + Sugarman):
- A synthetic testimonial in section B (PASTOR)
- A curiosity gap before the header of section C ("What comes next contradicts everything you were told about...")
- A closing internal call-to-action (not commercial: a micro-action)

### Suggested re-prompt for regeneration

[Block ready to inject into the LLM with the structured feedback]
```

## When NOT to approve

Stephen King MUST block (regardless of average score) if:
- There are >10 strikes of "forbidden phrases" from the banned-phrase list
- There are 0 concrete examples in the whole module
- The module opens with "In this module we will see..." or equivalent
- There are 3+ consecutive paragraphs without any number, proper noun, or specific example

## Reusing outputs

The feedback from this skill SHOULD be persisted (for example in a database, keyed by funnel and module) for:
- Audit trail (what changed in each iteration)
- Future training data (successful re-prompts teach the system)
- User review when a module iterated 3+ times is still AMBER

## Cross-references

- **Compliance check**: a separate step at a different level (legal vs sellable)
- **Naturalness check**: a separate step for translation quality (natural translation vs original that sells)
