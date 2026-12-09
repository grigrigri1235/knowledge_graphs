# Agent skill discovery

This directory exposes installed shared handbook skills to compatible AI tools.
See [the shared skills README](../skills/README.md) for usage guidance
and synchronization requirements.

When a shared skill is added, create `.agents/skills/<name>` as a symlink to
`../../skills/<name>`. Keep the actual skill in `skills/`; do not create a separate
copy here. See the shared skill catalog for installed workflows.
