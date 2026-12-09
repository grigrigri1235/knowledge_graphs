# Handbook agent skills

This directory contains shared handbook skills copied from Docsy GitLab.
Docsy GitLab v0.4.4 introduced the
[skill usage and development guidance](https://handbook.gitlab.com/docs/development/maintenance/#agent-skills)
through the theme. Updating the theme does not copy skills into this checkout.

Docsy GitLab is the canonical source for shared skills. When adding a skill, copy
its folder here byte for byte and keep it synchronized across Docsy GitLab and both
handbooks, like AGENTS.md and the Duo review instructions. Add matching discovery
symlinks under `.agents/skills/` and `.claude/skills/`. Make shared skill changes in
Docsy GitLab, then synchronize its `skills/` files into both handbooks. The tool
discovery directories link to those files rather than containing separate copies.

GitLab Duo CLI and Agent Platform use `skills/`. Compatible tools, including
OpenCode, can use `.agents/skills/`; Claude Code uses `.claude/skills/`.

## Available skills

- [handbook-path-rename](handbook-path-rename/SKILL.md): move handbook pages or sections
  with redirects, navigation, image paths, ownership updates, and validation.
