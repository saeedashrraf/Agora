# Agora: screens and where things live

Status: drawn by the agent on 2026-12-13 from the app on `main` (commit `66a3ac2`), run with the stand-in. The person has not confirmed it. How we got here is in [discussion.md](discussion.md).

![Every screen, at computer width](screens/all.webp)

## Purpose

- **The problem, in the person's words:** "we have so many things and so many screens and we can organize them better without losing the functionality … there are things and features where you have multiple places for the same thing in different ways … ideally they should all redirect to the same place."
- **The rule we draw from it:** one place per thing. This extends glossary rule 4, "One term per thing, the same everywhere". The extension is the agent's reading.
- **In this folder:** a screenshot of every screen at computer and phone width, a map of how they connect, and a list of every feature found in more than one place.

## Map

Numbers are screens, listed [below](#screens). Open `map.drawio.svg` in draw.io to edit it; GitHub shows it as a picture.

![Map of the screens](map.drawio.svg)

Red boxes can be reached from more than one place, in more than one way. They are listed under [Duplicates](#duplicates).

## Duplicates

Each row is one thing found in more than one place. "Ways" counts the different forms it takes.

| # | Thing | Places | Ways | Screens | Code | Stories |
|---|---|---|---|---|---|---|
| 1 | **Visuals and Past** | ••• menu on every level; More card on Project, Step and Task; a Visuals link beside the council tabs | 3 | 08, 18, 20, 27 to 31, 36 to 47 | `_bar.html` 28-29, `_project_live.html` 29, `_step_live.html` 127, `_task_live.html` 129, `_council_live.html` 7 | D31 names the ••• menu only |
| 2 | **Files** | Files card on Project, Step and Task; Files page through •••; Repo page through ••• and through the More card on Project; "Repo" link under every Files card; Setup > Files in a council; Files tab in Members' instructions | 6 | 08, 10, 11, 20, 22, 29, 32, 38, 42 | `_bar.html` 25-27, `_ui.html` 51, `files.html`, `repo.html` | D3, D8, D9, D10, C23 |
| 3 | **Project files listed twice** | Files page (11) and Repo page (10) list the same files: one row button is Open, the other is Download | 2 | 10, 11 | `files.html`, `repo.html` | D10 |
| 4 | **Deleted** | Deleted projects page from All projects •••; Past > Deleted on every level | 2 | 05, 14, 24, 34, 49, 58 | `deleted.html`, `past.html`, `all_projects.html` 10 | D29, D30 |
| 5 | **Going back** | Restore points page from a row •••; Past > History; Restore and Fork on each message; Fork page from the project •••; "Fork instead" on Restore points; the path list in the project ••• | 5 | 13, 16, 26, 45, 51 to 55 | `restore.html`, `fork.html`, `past.html`, `_bar.html` 32-34 | C14, D29, D40, U18 |
| 6 | **Model, effort and spend limit** | New project; Settings of a project, step, task and council; the Model card on an agent; the Model tab in Members' instructions; prices per model in Settings for all projects. An agent has no Settings page, so its settings take another form | 5 | 02, 04, 15, 25, 35, 44, 50, 51 to 55 | `settings.html`, `_model_fields.html`, `_agent_card.html`, `_council_live.html` | U1, D16, D34, D54 |
| 7 | **Understanding** | Step 1 says "Read it" and opens the Listener's chat, where the work happens. The task pages Say the idea back and Read the material show "0 of 0 subtasks" | 3 | 18, 19, 27, 51, 52 | `_step_live.html` 11-13, `_task_live.html` | U3 to U13 |
| 8 | **The plan** | Plan card on the step; the Plan page; the Make the plan task page, which is empty; the Planner's chat, where the plan is made, with its own "Open the plan" link | 4 | 20, 21, 28, 53 | `_step_live.html` 21, 59, `plan.html` | D14, D48 |
| 9 | **Councils of a task** | Listed on the step's Councils card and again on the task's Councils card; also in the tree | 3 | 20, 29 | `_step_live.html`, `_task_live.html`, `_tree.html` | C1, D11 |
| 10 | **Calling a council** | "Call a council" on a step and on a task; "Ask a council" in the next-step options; "call one in this task" in a subtask's Change window; "Call again" on Result | 5 | 20, 29, 46 | `_step_live.html`, `_task_live.html`, `_council_live.html` | C1, C20, C21 |
| 11 | **A council member** | A row on the canvas; an ID card under the canvas with Instructions; the list in Members' instructions; the Members panel in Discussion; the tree. Opening a member as an agent moves to the council | 5 | 36, 41, 45, 56 | `_council_live.html`, `agent.html` | C23, D19 |
| 12 | **Questions members asked** | Its own page, linked from Settings for all projects and from Discussion; each member's questions in Members' instructions | 3 | 04, 06, 41, 45 | `questions.html`, `all_settings.html` 27, `_council_live.html` 223, 337 | C28 |
| 13 | **Diagrams** | Visuals page on every level (Agora suggests, Ask for a diagram); "Ask for a diagram" under every chat; the council's Visuals draws its setup again beside the canvas | 3 | 12, 23, 33, 48, 51 to 55, 57 | `visuals.html` 76, `_compose_box.html` 20 | D24, D46, D52 |
| 14 | **Going up** | Up button; the path; the tree; the "A"; All projects in the tree | 5 | every level | `_bar.html` 3-8, `_tree.html` | D40 |
| 15 | **Pause and Stop** | Top bar; a copy that floats as the page scrolls; Run in each row's ••• | 3 | every level | `_bar.html` 19, `agora.js` 138, `_run.html` | D7, D18, D21 |
| 16 | **Import** | "Import a project" on All projects; a link in New project. Both open the same page | 2 | 01, 02, 03 | `all_projects.html` 5, `new_project.html` 20 | D2 |

## Names

Glossary rule 4 asks for one term per thing. The same states show under different names:

| Thing | Names seen | Screens |
|---|---|---|
| Finished | done, Done, finished, Finished, Ended, Accepted | 18, 20, 29, 45 |
| Not started | not started, Not started, Setup, Idle | 20, 47 |
| Waits on you | a red count, Asks you, Has a question, "1 waits on you" | 08, 20, 52, 55 |
| Settings | Settings for all projects, Settings | 04, 15 |
| Deleted | Deleted projects, Deleted | 05, 14 |

## Screens

Computer width is 1440 pixels and phone width is 390, both shown at full page length. Long pages show the dark tree and the background ending at the first screen height. This seems to come from the capture, but it hasn't been checked in a browser.

| # | Screen | Address | Computer | Phone |
|---|---|---|---|---|
| 01 | All projects | `/` | [01](screens/computer/01-all-projects.webp) | [01](screens/phone/01-all-projects.webp) |
| 02 | New project | `/projects/new` | [02](screens/computer/02-new-project.webp) | [02](screens/phone/02-new-project.webp) |
| 03 | Import | `/import` | [03](screens/computer/03-import.webp) | [03](screens/phone/03-import.webp) |
| 04 | Settings for all projects | `/settings` | [04](screens/computer/04-settings-all.webp) | [04](screens/phone/04-settings-all.webp) |
| 05 | Deleted projects | `/deleted` | [05](screens/computer/05-deleted.webp) | [05](screens/phone/05-deleted.webp) |
| 06 | Questions members asked | `/questions` | [06](screens/computer/06-questions.webp) | [06](screens/phone/06-questions.webp) |
| 07 | Type the code | `/device` | [07](screens/computer/07-device.webp) | [07](screens/phone/07-device.webp) |
| 08 | Project | `/projects/1` | [08](screens/computer/08-project.webp) | [08](screens/phone/08-project.webp) |
| 09 | Project, just started | `/projects/2` | [09](screens/computer/09-project-new.webp) | [09](screens/phone/09-project-new.webp) |
| 10 | Repo | `/projects/1/repo` | [10](screens/computer/10-project-repo.webp) | [10](screens/phone/10-project-repo.webp) |
| 11 | Project files | `/files/project/1` | [11](screens/computer/11-project-files.webp) | [11](screens/phone/11-project-files.webp) |
| 12 | Project visuals | `/visuals/project/1` | [12](screens/computer/12-project-visuals.webp) | [12](screens/phone/12-project-visuals.webp) |
| 13 | Project past | `/past/project/1` | [13](screens/computer/13-project-past.webp) | [13](screens/phone/13-project-past.webp) |
| 14 | Project past, deleted | `/past/project/1?show=deleted` | [14](screens/computer/14-project-past-deleted.webp) | [14](screens/phone/14-project-past-deleted.webp) |
| 15 | Project settings | `/settings/project/1` | [15](screens/computer/15-project-settings.webp) | [15](screens/phone/15-project-settings.webp) |
| 16 | Fork | `/projects/1/fork` | [16](screens/computer/16-project-fork.webp) | [16](screens/phone/16-project-fork.webp) |
| 17 | A file | `/projects/1/open/README.md` | [17](screens/computer/17-file-open.webp) | [17](screens/phone/17-file-open.webp) |
| 18 | Step 1, finished | `/projects/1/steps/1` | [18](screens/computer/18-step-understanding.webp) | [18](screens/phone/18-step-understanding.webp) |
| 19 | Step 1, waits on you | `/projects/2/steps/1` | [19](screens/computer/19-step-understanding-new.webp) | [19](screens/phone/19-step-understanding-new.webp) |
| 20 | Step 2 | `/projects/1/steps/2` | [20](screens/computer/20-step-build.webp) | [20](screens/phone/20-step-build.webp) |
| 21 | Step 2 plan | `/projects/1/steps/2/plan` | [21](screens/computer/21-step-plan.webp) | [21](screens/phone/21-step-plan.webp) |
| 22 | Step files | `/files/step/2` | [22](screens/computer/22-step-files.webp) | [22](screens/phone/22-step-files.webp) |
| 23 | Step visuals | `/visuals/step/2` | [23](screens/computer/23-step-visuals.webp) | [23](screens/phone/23-step-visuals.webp) |
| 24 | Step past | `/past/step/2` | [24](screens/computer/24-step-past.webp) | [24](screens/phone/24-step-past.webp) |
| 25 | Step settings | `/settings/step/2` | [25](screens/computer/25-step-settings.webp) | [25](screens/phone/25-step-settings.webp) |
| 26 | Restore points | `/restore/step/2` | [26](screens/computer/26-restore-step.webp) | [26](screens/phone/26-restore-step.webp) |
| 27 | Task: Say the idea back | `/tasks/2` | [27](screens/computer/27-task-understand.webp) | [27](screens/phone/27-task-understand.webp) |
| 28 | Task: Make the plan | `/tasks/3` | [28](screens/computer/28-task-plan.webp) | [28](screens/phone/28-task-plan.webp) |
| 29 | Task: work | `/tasks/4` | [29](screens/computer/29-task-work.webp) | [29](screens/phone/29-task-work.webp) |
| 30 | Task: Join the parts | `/tasks/6` | [30](screens/computer/30-task-join.webp) | [30](screens/phone/30-task-join.webp) |
| 31 | Task: Check the whole | `/tasks/7` | [31](screens/computer/31-task-whole.webp) | [31](screens/phone/31-task-whole.webp) |
| 32 | Task files | `/files/task/4` | [32](screens/computer/32-task-files.webp) | [32](screens/phone/32-task-files.webp) |
| 33 | Task visuals | `/visuals/task/4` | [33](screens/computer/33-task-visuals.webp) | [33](screens/phone/33-task-visuals.webp) |
| 34 | Task past | `/past/task/4` | [34](screens/computer/34-task-past.webp) | [34](screens/phone/34-task-past.webp) |
| 35 | Task settings | `/settings/task/4` | [35](screens/computer/35-task-settings.webp) | [35](screens/phone/35-task-settings.webp) |
| 36 | Council: Setup, Members | `/councils/1?view=setup&sub=members` | [36](screens/computer/36-council-setup-members.webp) | [36](screens/phone/36-council-setup-members.webp) |
| 37 | Council: Setup, Way of discussion | `/councils/1?view=setup&sub=way` | [37](screens/computer/37-council-setup-way.webp) | [37](screens/phone/37-council-setup-way.webp) |
| 38 | Council: Setup, Files | `/councils/1?view=setup&sub=files` | [38](screens/computer/38-council-setup-files.webp) | [38](screens/phone/38-council-setup-files.webp) |
| 39 | Council: Setup, Shared prompt | `/councils/1?view=setup&sub=shared` | [39](screens/computer/39-council-setup-shared.webp) | [39](screens/phone/39-council-setup-shared.webp) |
| 40 | Council: Setup, Saved setups | `/councils/1?view=setup&sub=saved` | [40](screens/computer/40-council-setup-saved.webp) | [40](screens/phone/40-council-setup-saved.webp) |
| 41 | Members' instructions | `/councils/1?view=members&seat=8&tab=tell` | [41](screens/computer/41-members-instructions.webp) | [41](screens/phone/41-members-instructions.webp) |
| 42 | Members' instructions: Files | `…&tab=files` | [42](screens/computer/42-members-files.webp) | [42](screens/phone/42-members-files.webp) |
| 43 | Members' instructions: Full prompt | `…&tab=all` | [43](screens/computer/43-members-full-prompt.webp) | [43](screens/phone/43-members-full-prompt.webp) |
| 44 | Members' instructions: Model | `…&tab=model` | [44](screens/computer/44-members-model.webp) | [44](screens/phone/44-members-model.webp) |
| 45 | Council: Discussion | `/councils/1?view=discussion` | [45](screens/computer/45-council-discussion.webp) | [45](screens/phone/45-council-discussion.webp) |
| 46 | Council: Result | `/councils/1?view=outcome` | [46](screens/computer/46-council-result.webp) | [46](screens/phone/46-council-result.webp) |
| 47 | Council, not started | `/councils/2` | [47](screens/computer/47-council-new-setup.webp) | [47](screens/phone/47-council-new-setup.webp) |
| 48 | Council visuals | `/visuals/council/1` | [48](screens/computer/48-council-visuals.webp) | [48](screens/phone/48-council-visuals.webp) |
| 49 | Council past | `/past/council/1` | [49](screens/computer/49-council-past.webp) | [49](screens/phone/49-council-past.webp) |
| 50 | Council settings | `/settings/council/1` | [50](screens/computer/50-council-settings.webp) | [50](screens/phone/50-council-settings.webp) |
| 51 | Agent: Listener | `/agents/1` | [51](screens/computer/51-agent-listener.webp) | [51](screens/phone/51-agent-listener.webp) |
| 52 | Agent: Listener, asks you | `/agents/12` | [52](screens/computer/52-agent-listener-asks.webp) | [52](screens/phone/52-agent-listener-asks.webp) |
| 53 | Agent: Planner | `/agents/2` | [53](screens/computer/53-agent-planner.webp) | [53](screens/phone/53-agent-planner.webp) |
| 54 | Agent: Worker | `/agents/3` | [54](screens/computer/54-agent-worker.webp) | [54](screens/phone/54-agent-worker.webp) |
| 55 | Agent: Whole checker | `/agents/7` | [55](screens/computer/55-agent-whole-checker.webp) | [55](screens/phone/55-agent-whole-checker.webp) |
| 56 | Agent: a council member | `/agents/8` | [56](screens/computer/56-agent-member.webp) | [56](screens/phone/56-agent-member.webp) |
| 57 | Agent visuals | `/visuals/agent/1` | [57](screens/computer/57-agent-visuals.webp) | [57](screens/phone/57-agent-visuals.webp) |
| 58 | Agent past | `/past/agent/1` | [58](screens/computer/58-agent-past.webp) | [58](screens/phone/58-agent-past.webp) |
| 59 | Herald | `/agents/-1` | [59](screens/computer/59-herald.webp) | [59](screens/phone/59-herald.webp) |
| 60 | Herald: Full prompt | `/agents/-1?view=prompt` | [60](screens/computer/60-herald-full-prompt.webp) | [60](screens/phone/60-herald-full-prompt.webp) |
| 61 | Step with a Handover card | `/projects/1/steps/2` | [61](screens/computer/61-step-handover.webp) | [61](screens/phone/61-step-handover.webp) |
| 62 | Step 2 plan, with order and who works on it | `/projects/1/steps/2/plan` | [62](screens/computer/62-step-plan-ordered.webp) | [62](screens/phone/62-step-plan-ordered.webp) |
| 63 | Step 2, tasks that wait for others | `/projects/1/steps/2` | [63](screens/computer/63-step-ordered.webp) | [63](screens/phone/63-step-ordered.webp) |
| 64 | Task: a subtask that waits for another | `/tasks/4` | [64](screens/computer/64-task-ordered.webp) | [64](screens/phone/64-task-ordered.webp) |
| 65 | Agent: Full prompt | `/agents/1?view=prompt` | [65](screens/computer/65-agent-full-prompt.webp) | [65](screens/phone/65-agent-full-prompt.webp) |
| 66 | Task: a council works on it | `/tasks/5` | [66](screens/computer/66-task-council.webp) | [66](screens/phone/66-task-council.webp) |
| 67 | Member: Profile, with Ask Agora | `/councils/2?view=members&seat=10&tab=profile` | [67](screens/computer/67-member-profile.webp) | [67](screens/phone/67-member-profile.webp) |
| 68 | Member: Permissions | `…&tab=permissions` | [68](screens/computer/68-member-permissions.webp) | [68](screens/phone/68-member-permissions.webp) |
| 69 | Council: Setup, Members, with Permissions | `/councils/2?view=setup&sub=members` | [69](screens/computer/69-council-setup-permissions.webp) | [69](screens/phone/69-council-setup-permissions.webp) |
| 70 | Project settings, with Council members | `/settings/project/1` | [70](screens/computer/70-project-settings-members.webp) | [70](screens/phone/70-project-settings-members.webp) |
| 71 | Project foundation | `/projects/1/foundation` | [71](screens/computer/71-foundation.webp) | [71](screens/phone/71-foundation.webp) |
| 72 | Step 1, with the Project foundation card | `/projects/1/steps/1` | [72](screens/computer/72-step-understanding-foundation.webp) | [72](screens/phone/72-step-understanding-foundation.webp) |

Screens 59 to 72 were added on 2026-12-13 and 14, after the Herald, the Full prompt, the plan changes the members' profile and permissions, and the project foundation. Screens 01 to 58, the overview picture, the map and the Duplicates list are from before those changes.

## Gaps

- **A real model and your projects.** These screens come from the stand-in, so the replies are canned and short. Long replies only show with a real model.
- **Diagrams.** Mermaid loads from the web, and the web wasn't reachable here, so diagrams show as text.
- **Windows and small windows.** Delete, restore, paste and the ••• menus were not opened for screenshots.
- **Two views that don't exist:** Files for a council (••• goes to Setup > Files instead) and Settings for an agent (it has a Model card instead). Both are part of rows 2 and 6 above.
