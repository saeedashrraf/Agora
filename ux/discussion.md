# Screens and where things live: discussion

The rounds of questions between the person and the agent on 2026-12-13 that led to [README.md](README.md). The person's answers are kept in their own words. Where an answer was a choice, the choice is given.

## Round 1

| Question | Answer |
|---|---|
| Which branch do we work from? | `main` |
| What do we work on first? | Bugs and polish |
| Can I push to GitHub? | Yes, to the working branch |

## Round 2

| Question | Answer |
|---|---|
| Where do the bugs come from? | Real-model runs. "They are user experience related, idk if bugs is the appropriate word" |
| How do I check a fix? | Screenshots at computer and phone width; a real model on the person's computer. "You run it in browser, take a screenshot of every page and try to fix based on this and the glossary" |
| How often do I push to main? | After the person approves each batch |
| What counts as polish? | Names (glossary), layout and look, speed, agent replies that are too long, and "user experience perfecting" |

## Round 3

| Question | Answer |
|---|---|
| Where do I run Agora? | Both: the stand-in in the agent's workspace, and a real model on the person's computer |
| Which projects do I look at? | The person's existing ones in `~/.agora` |
| Where is the repo on your computer? | `C:\Users\Saeed\OneDrive\Documents\GitHub\claude\Agora\` |
| How do you want the findings? | "Fix before and after, I like small amounts of text and visuals" |

## Round 4

| Question | Answer |
|---|---|
| Which screens bother you most? | All of them. "I think we have so many things and so many screens and we can organize them better without losing the functionality. Also there are things and features where you have multiple places for the same thing in different ways and that's not good; ideally they should all redirect to the same place" |
| Agent replies too long: what fixes it? | "We need to come up with a format for the output that is healthy and readable and easy to follow" |
| Which apps should Agora feel like? | Slack or WhatsApp for chats, Figma for the canvas, "maybe also GitHub and Jira" |
| What is one batch? | One problem across all screens |

## Say-back

The agent said back: fix the user experience on `main`, one problem per batch across all screens, one place per feature, a readable reply format, tested with a real model on the person's computer. The person said yes.

## The first step

The agent proposed two first problems: a map of the screens and their duplicates, or the reply format. The person answered: "Let's build this into a folder of the website to have it concretely and then generate a map with references in a readme file, then I will tell you what we will do."

## Standing instruction

Every text the agent writes, in its replies and in Agora, follows the glossary (`app/agora/glossary.md`).

A change is fitted into an existing story or requirement first; a new one is added only when nothing fits. Every change to a story or a requirement is shown to the person as before and after, and written in only once approved. The glossary is followed, not changed.
