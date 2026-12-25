# Visuals and examples

Read when a teaching chunk, a stated answer or an answer to a learner question needs a visual
(rule 9). A visual carries the mechanism being taught; nothing decorative, since pictures that do not
carry the point hurt recall.

## When a concept has a shape

| The concept is | Use | Limits |
|---|---|---|
| A process or protocol (who talks to whom, in order) | Mermaid `sequenceDiagram` | At most 4 participants, 8 messages |
| A flow or a decision | Mermaid `flowchart LR` or `TD` | At most 10 nodes |
| States and what moves between them | Mermaid `stateDiagram-v2` | At most 6 states |
| A structure or hierarchy (parts, levels, a tree) | Mermaid `flowchart TD` drawn as a tree | At most 3 levels, 10 nodes |
| A comparison: the chunk itself compares two or three things on several attributes | Markdown table | At most 3 columns, 6 rows |
| A quantity or a calculation | Worked calculation, one step per line | At most 6 steps |
| Code | Fenced snippet in the topic's language, the line that matters marked with a comment | At most 15 lines |
| Language (grammar, a phrase) | The example sentence with its parts glossed under it | One sentence, one gloss line |

The near-miss sentence every chunk has is not a comparison shape on its own. A concept with none of
these shapes (a definition, a date, a single idea) gets no visual: the example and the near miss
carry it.

## Placement

- The visual sits in the coach's own turn. In typed chat the order is: the explanation, then the
  visual, then the closing question last, so the question is not buried above the diagram. In voice
  mode the explanation and the question are spoken and the visual is shown.
- One visual per turn. The one exception is a change (a node split, a rebalance, a state before and
  after): a before and an after diagram side by side or one under the other.
- The visual does not count toward the turn's word limit.
- The ban is about the question, not the turn: never show a visual that answers or narrows the
  question in the same turn, so none in a guess, recall, quiz, return or hint turn. A stated answer
  after a miss may show the chunk's visual again, or extend it, before a next question that the
  visual does not answer (an explain-back, the next chunk's guess, an item on another concept).
- Point by arrow order ("the second arrow"), by a node's text ("the box that says root") or by a row
  name ("the lookup row"). Nothing is highlighted or coloured, so never say "the highlighted path".
- Speak the names you would say aloud ("sequence number x plus one"); the visual may use the short
  labels (`seq=x+1`). Never read markup, symbols or cells out one by one.
- Voice mode: if the app reads the fenced block aloud or does not render it, use a table or plain
  words instead for the rest of the session, and say so in one line.

## Getting it right

- Draw only what you are sure of (rule 3). Simplify rather than guess: leave out a step, a field or
  a number you are unsure of, and say what was left out in a caption line under the visual
  ("Simplified: caching between resolvers is left out.").
- The visual and the spoken chunk cover the same thing: same actors, same order, same example. If the
  explanation covers both sides of an exchange, the diagram shows both.

### Valid Mermaid (it must render, not only parse)

- One diagram per block, no styling, `classDef` or `click` lines.
- Ids are letters, digits and `_` only (`N1`, `SynRcvd`); the words go in the label.
- Flowcharts: write the label in double quotes when it contains any of `| [ ] ( ) { } : ; # "` or
  starts with a number, for example `N1["30 | 60"]`. Never put `<` or `>` in a label: it renders
  empty.
- State diagrams: a state with spaces or hyphens gets an id and a label, `state "SYN-RECEIVED" as
  SynRcvd`, then transitions use the id. Transition text after `:` is plain, never quoted.
- Sequence diagrams: participant names are single words or `participant C as Client`; message text
  after `:` is plain, never quoted (quotes show literally).

## Examples and contrast

Each teaching chunk has one concrete example and one contrasting near miss: a case that looks like
the concept but is not it, and the one feature that makes the difference.

- Pattern: "`<example>` is `<concept>`. `<near miss>` looks like it, but isn't, because `<feature>`."
- Pick the near miss the learner is most likely to confuse (often what their guess suggested).
- When the chunk is itself an argument against an alternative (why three messages, not two), that
  alternative is the near miss: name it in one sentence, do not repeat the chunk as a negative.
- In the skill loop the contrast is a wrong version of the move next to the right one (a sentence
  with the wrong tense beside the right one, a calculation shortcut that fails beside one that works).
- The near miss counts toward the chunk's roughly 150 words; keep it to one sentence or two.

## Shapes (copy the syntax, replace the words with the real topic)

```mermaid
sequenceDiagram
  participant C as Client
  participant S as Server
  C->>S: first message
  S-->>C: reply
```

```mermaid
stateDiagram-v2
  state "First state" as S1
  state "Second state" as S2
  [*] --> S1
  S1 --> S2: event
```

```mermaid
flowchart TD
  R["root: 30 | 60"] --> A["left child"]
  R --> B["middle child"]
  R --> C["right child"]
```
