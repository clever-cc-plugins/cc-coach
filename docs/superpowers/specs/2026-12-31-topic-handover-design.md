# cc-coach: per-topic handover — Design

Status: approved. Source: [issue 14](https://github.com/clever-cc-plugins/cc-coach/issues/14).

## Intent

A coaching topic often spans several sessions. A new session should be able to continue where the last one stopped. Learnings carry preferences forward, not the state of a topic.

## Approaches

- **A living file per topic (chosen).** One place holds the current state. Needs a rule for telling topics apart.
- **Handover files in addition to dated summaries.** Nothing existing changes, but the wrap-up offers two near-identical files.
- **Dated summaries with fixed sections, newest one read at start.** Smallest change, but "newest" is not "same topic", and state is scattered across files.

## Design

- One file per topic, `context/coaching-<topic>.md`, shared by all coaches, so a topic survives a switch of coach. It replaces the dated session summaries.
- Sections: goal, current state, decisions with reasons, rejected options, open questions, next step. A `Status: open|closed` line and the last-updated date sit on top. No transcript.
- At the start the coach looks for open handovers, names the match and asks whether to continue. It reads the file fully only after a yes.
- At wrap-up the file is written or updated only if the user agrees. The user confirms the name of a new topic. A topic closes when the user says it is done.
- The first offer says the file holds personal content and lands in Git history if committed, and offers to add it to `.gitignore`.
- Registration in `## Context files` is offered separately, off by default, with a note that other skills may then read the file. Life topics included.
- Presentation coach keeps its slide and objection notes in the same file.

## Non-goals

- No migration of existing `*-session-*.md` files.
- No transcript, no automatic writing.

## Affected

`_shared/skill-contract.md` (steps 1 and 5), the five coach skills, the `new-coaching-skill` template, README. Project copies of the contract get the change only when `/new-coaching-skill` offers a refresh.
