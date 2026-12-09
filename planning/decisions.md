# Agora: decisions before the build

Each entry is one decision by the person, with the options that were put forward and what follows from it. The newest is last.

## 1. Agents keep working when the browser is closed

Decided by the person on 2026-12-09.

- **Follows:** Agora cannot live only in a browser tab. A program runs in the background and does the work; a browser only shows it.

## 2. Agora runs on the person's own computer

Decided by the person on 2026-12-09, "for now".

- **Options put forward:** the person's own computer; a server in the cloud; a page inside the Claude app.
- **Why the others lost:** a server keeps the data away from the person's computer and costs money. A page inside the Claude app stops when it is closed or the phone sleeps, because the page itself sends each question to the model.
- **Follows:** projects, conversations, and provider keys are stored on that computer. Work stops when the computer sleeps or is switched off. Provider keys are needed; the page inside Claude that needs no key waits.

## 3. The phone is a window onto it

Decided by the person on 2026-12-09.

- The person uses Agora from a phone as well as from the computer. The phone shows the same screens; the work stays on the computer.
- **First version:** reachable on the home network only.
- **After the first version:** reachable away from home. How is not decided. The agent recommended a private network between the person's own devices, because it needs no sign-in.
- **Follows:** the screens must rearrange for a phone's width. The prototype is drawn for a computer's width.

## 4. One default user, and a code for each new device

Decided by the person on 2026-12-09, "for now".

- There is no sign-in. Agora has one default user, who owns every project.
- A new device types a code once, shown on the person's computer, before it can open Agora.
- **Follows:** sharing a project, and what an editor and a viewer see (D3, D4, D37), wait until there is more than one user.

## 5. A Python program, and plain pages with a little JavaScript

Decided on 2026-12-09. The person chose Python for the program. For the screens the person said either way was fine, since they know Python and neither React nor JavaScript, and left the choice to the agent.

- **Options put forward for the whole:**
  1. One language for everything: TypeScript for the program and the screens. The agent recommended this first.
  2. A Python program with separate screens. **Chosen by the person.**
  3. A desktop app from the start.
- **Options put forward for the screens, once Python was chosen:**
  1. Plain pages with a little JavaScript: the Python program sends each screen as HTML and sends changed pieces again. **Chosen by the agent, as the person asked.**
  2. JavaScript with React: the screens are a separate app that receives only data.
  3. TypeScript with React, the most common pairing with Python.
  4. Python-only screen kits. A poor fit for the custom look and the council canvas.
- **Why plain pages:** the person knows Python, so most of the code stays readable to them. The 39 prototype screens are already plain HTML and CSS and carry over. There is one place where the truth is kept, the program, so the two sides cannot drift apart.
- **What it costs:** the council canvas, the chats, and live counts still need some JavaScript, written by hand. Very rich screens later would be easier in React.
- **Can it be changed later:** yes. Moving to React rewrites the screens and leaves most of the program as it is.

## 6. How it is built inside

Decided by the person on 2026-12-09, accepting the agent's proposal.

- **Data:** one SQLite file on the computer for projects, steps, tasks, agents, and messages. One ordinary folder with git for each project's files.
- **Program:** FastAPI receives requests and keeps the agents running. Jinja fills the pages with data. pytest runs the checks.
- **Screens:** HTMX swaps a changed piece of a page, and the program pushes changes over one open connection.

## 7. The first model comes through the person's Claude plan

Decided by the person on 2026-12-09.

- **Options put forward:** a stand-in agent that needs no key; an API key; the person's Claude plan through the Claude Agent SDK. **The third was chosen,** and the person did not want the stand-in first.
- **Why:** no API key is needed, and API use is billed apart from a Claude subscription.
- **Checked on 2026-12-09** against Anthropic's help article "Use the Claude Agent SDK with your Claude plan" (dated 2026-10-30): when signed in with a Claude plan, Agent SDK use draws from the plan's usage limits. An earlier announced change to this was paused, with no new date given.
- **Not answered by that article:** whether Anthropic's terms set conditions on using a plan from one's own program. The article links to the terms and does not sum them up.
- **Follows:** work in Agora uses up the same limits as the person's other Claude use, so several agents at once will reach them sooner. The model provider is built as a part that can be swapped, so an API key or another provider can take its place. This route covers Claude only; OpenAI and Gemini need their own keys later.

## 8. The first slice

Decided by the person on 2026-12-09.

- Start Agora on the computer and open it from the computer or the phone on the home network.
- New project: type an idea, choose a model and a limit.
- One agent reads the idea and says it back, with its assumptions marked. The person replies and it says it back again.
- The work goes on with the browser closed.
- Confirm the understanding, and its two files are in the project's folder.
- **Left out on purpose:** councils, the plan, subtasks, menus, restore and fork, Deleted, visuals, spend limits that stop work, and the device code.
- **Where the code goes:** the same repo, in a new folder beside planning.

## Not decided yet

- How Agora is reached from outside the home.
- The six open questions in the requirements document.
