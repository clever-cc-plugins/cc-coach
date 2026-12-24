# cc-coach

A Claude Code plugin bundling live-coaching skills across job-related and personal-life domains.

Status: v1 skills implemented and registered in the marketplace catalog. See `docs/superpowers/specs/2026-08-18-cc-coach-design.md` for the design.

## Commands

- Test the pre-commit stamping script: `bash tests/stamp-shared-files/test.sh`
- Test the PPTX tool (all commands except `render`): `python3 -m unittest discover -s tests/pptx-tool`

## Key Config Files

| File                                                  | Purpose                                                                                        |
| ----------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| `.claude/format-markdown.sh`                          | PostToolUse hook: formats Markdown files with prettier after edits                             |
| `.claude/guard-secret-files.sh`                       | PreToolUse hook: blocks reads/edits/writes of secret .env files                                |
| `.claude/settings.json`                               | Permissions, hooks, environment variables                                                      |
| `.githooks/pre-commit`                                | Date stamping of shared files, CLAUDE.md table sync, then secret scanning (gitleaks)           |
| `.github/workflows/claude-code-review.yml`            | Reviews PRs from trusted authors: Claude reads files only, a separate job posts the comment    |
| `.github/workflows/claude.yml`                        | Runs Claude Code on `@claude` mentions in issues/PR comments/reviews, gated to trusted authors |
| `.github/workflows/release.yml`                       | Triggers the shared `clever-cc-plugins/.github` release workflow on push to `main`             |
| `.github/workflows/tests.yml`                         | Runs the test commands above on PRs and pushes to main                                         |
| `.gitignore`                                          | Git ignore patterns                                                                            |
| `CLAUDE.md`                                           | Project instructions, loaded every message                                                     |
| `plugins/cc-coach/.claude-plugin/plugin.json`         | Plugin manifest                                                                                |
| `plugins/cc-coach/skills/career-coach/SKILL.md`       | Skill: Live GROW-model coaching conversation on career questions                               |
| `plugins/cc-coach/skills/life-coach/SKILL.md`         | Skill: Live coaching on personal, non-job-related goals                                        |
| `plugins/cc-coach/skills/networking-coach/SKILL.md`   | Skill: Live coaching on building/maintaining networks; hand-off target for career/life coach   |
| `plugins/cc-coach/skills/new-coaching-skill/SKILL.md` | Skill: Build a new coaching skill from research                                                |
| `plugins/cc-coach/skills/presentation-coach/SKILL.md` | Skill: Live coaching on talks/webinars (rubric + SBI); opt-in PPTX slide workshop              |
| `plugins/cc-coach/skills/productivity-coach/SKILL.md` | Skill: Evidence-first coaching on task overwhelm, procrastination, focus, and habits           |
| `plugins/cc-coach/skills/research-prompt/SKILL.md`    | Skill: Generate a vendor-neutral deep-research prompt for a coaching domain                    |
| `scripts/stamp-shared-files.sh`                       | Pre-commit: stamps `_Last updated_` on changed `_shared/*.md`                                  |
| `scripts/sync-config-table.sh`                        | Keeps Key Config Files table in sync on each commit                                            |

## References

`docs/superpowers/specs/2026-08-18-cc-coach-design.md` — **Read when:** planning or implementing skills for this plugin

## Conventions

- Follow the [cc-plugin-repo-guideline](https://github.com/clever-cc-plugins/marketplace/blob/main/docs/cc-plugin-repo-guideline.md) for all structural decisions
- Skill names match their directory name (kebab-case)
- A cc-coach skill never requires a sibling plugin (cc-career, cc-concept, ...) to be installed — it ships a generic domain framework as baseline and opportunistically enriches from that sibling plugin's context files when registered. See the design doc for the full rationale.

## Don't

- Don't commit secrets or credentials to git
- Don't use `--force` flags — fix the underlying issue instead
- Don't copy skill files into the clever-cc-plugins umbrella repo — it references them via `git-subdir`
- Don't make a coaching skill's core functionality depend on another plugin being installed

## Learnings

When the user corrects a mistake or points out a recurring issue, record a one-line summary in `.claude/learnings.md` by `plugins/cc-coach/skills/_shared/learnings-protocol.md`: add a source marker, and replace a contradicted entry instead of appending a second one. Don't modify `CLAUDE.md` directly.

## Compact Instructions

When compacting, preserve: list of modified files, current test status, open TODOs, and key decisions made.

<!-- cc-config: last-optimize-run: 2026-11-12 fc7b141c14d0df3d19d298d5a5ee400feed881e7 -->
