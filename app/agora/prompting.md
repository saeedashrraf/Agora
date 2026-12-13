# Prompting: how Agora writes to agents

Every prompt Agora writes follows these rules. The budgets below are checked by a test,
and the Full prompt tab shows each part's words against its budget.
Agents get the reply shape, so what they send back is short first and easy to read.

## Rules

1. Open with who the agent is and what it must do, in one or two sentences.
2. One instruction per sentence: 15 words on average, at most 25.
3. Say what to do. Say what not to do only where a mistake is likely.
4. Name things by the glossary, one term per thing.
5. Instructions first, then material, each part under its own label.
6. Say once what the reply must look like; give a form when Agora reads the reply.
7. No filler, no repeats, no praise, no capitals for emphasis.

## Budgets

| Part | At most | Holds |
|---|---|---|
| Instructions | 360 words | all Agora itself tells an agent: its task, the form, names and reply shape |
| Turn | 50 words | what Agora tells a member at the start of its turn |
| Rules | 220 words | how the rounds run, votes, questions and the kinds of turn |
| Way | 180 words | the way of discussion, written by code from its table |
| Own instructions | 150 words | a member's own instructions |
| Background | 120 words | who a member is and why it sits |
| Shared prompt | 120 words | what every member gets on top of its own instructions |
| Question | 60 words | the council's question |
| Others | 80 words | who else is present |
| Permissions | 60 words | what a member can and cannot do |

Material is not counted: the idea, files, marked questions and the conversation so far.
It is what the agent works on, and it is sent as it is.

## Reply shape

1. Lead with the answer or the main point, in one line of at most 25 words.
2. Then at most seven points, one line each.
3. Details last, only if they help; a table for things compared.
4. A diagram only when the person asks for one: a mermaid block of at most 15 boxes.

## Words

| Use | Not |
|---|---|
| summarizer | moderator |
| result | outcome |
| way of discussion | way of discussing |
| left undecided | open question |
