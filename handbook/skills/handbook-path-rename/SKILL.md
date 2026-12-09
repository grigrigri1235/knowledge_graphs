---
name: handbook-path-rename
description: Move or rename GitLab handbook pages or sections, including redirects, navigation, images, ownership paths, and validation. Use for handbook URL changes, not title-only edits.
---

# Rename handbook paths

Complete a handbook path change without leaving broken links, images, or navigation.
Work in the affected handbook checkout and follow its `AGENTS.md` and review instructions.
Docsy maintains this skill; it does not contain the production handbook pages to move.

## Sources and scope

The [development guide source](https://gitlab.com/gitlab-com/content-sites/docsy-gitlab/-/raw/main/content/docs/development/_index.md)
defines redirect retention. The [contributor guide source](https://gitlab.com/gitlab-com/content-sites/handbook/-/raw/main/content/handbook/about/editing-handbook/_index.md)
describes moving pages and placing images. Essential requirements are included below
so ordinary moves do not require additional lookups.

Establish the old and new source paths and rendered URLs before editing. Inspect
front matter such as `url` and `slug`, section `_index.md` files, and page bundles;
a filesystem rename alone does not prove that the URL changed. Keep public and
internal content in their authorized repositories. A rename request does not authorize
publishing internal content, merging, or contacting reviewers.

## Move content and repair references

1. Inventory the affected pages and resources, then move tracked files with `git mv`.
   Preserve content, controlled-document metadata, and meaningful heading anchors.
1. Search the whole repository for the old source path, site-root URL, full URL,
   and image prefix. Use `rg -n -F -- '<old-path>' .` and inspect hidden locations
   such as `.gitlab/` explicitly. Search variants with and without trailing slashes.
1. Update landing pages, `data/toc.yaml` where present, relative Markdown links,
   shortcodes, includes, scripts, automated MR comments, and CODEOWNERS patterns.
   Preserve existing owners. Check links from moved pages as well as links to them;
   changing directory depth can break relative links that do not contain the old path.
1. For images in `static/images/handbook/<old-path>/`, move associated files to
   `static/images/handbook/<new-path>/` and update Markdown, HTML, shortcode, and
   configuration references. Inventory shared usage first: do not move unrelated
   images with a whole directory or delete an image still used elsewhere.
   Keep resources already in page bundles with their pages.

## Add redirects

Use `layouts/index.redirects` in the affected handbook. Do not add Hugo front matter
`aliases`. Preserve existing aliases unless migrating them is part of the task.

Group entries by the move under `# <description> - remove YYYY-MM-DD` and insert the
group in chronological removal-date order. For a move within one handbook, retain
redirects for three calendar months from the change date, clamping to the last day
of the destination month when needed. Cross-handbook redirects use 3–6 months;
external destinations use 3–12 months. Establish the appropriate date within those
ranges with the content owner. Preserve designated permanent legal/compliance redirects.

For example, a move on September 24, 2026 uses:

```text
# Move example page to the new section - remove 2026-12-24
/handbook/old-section/example/ /handbook/new-section/example/ 301
```

Use exact entries for individual pages and partial directory moves. A subtree
wildcard is appropriate only when the entire subtree moves with matching suffixes;
check the section root separately. Inspect existing redirects for conflicting rules,
loops, and chains; point affected old rules directly at the final destination.

HTTP redirects cannot match URL fragments. Preserve important old heading anchors
at a useful destination and update incoming fragment links when headings change.

## Validate and recover

1. Review `git diff --name-status <target>...HEAD`, staged changes, and unstaged changes.
   Confirm every intended move and reference update, including the image inventory.
   Search again for old paths and explain intentional matches such as redirect sources.
1. Read the checkout's current `.gitlab-ci.yml`, `Makefile`, and linter scripts.
   Run all applicable checks: Markdownlint, Vale, `scripts/handbook-lint.sh`, Hugo link
   checks, and any project-specific scripts required by CI. Use their supported file
   or branch arguments; do not assume identical interfaces across the handbooks.
   Include committed MR changes and verify that checks actually processed the files.
1. Build or preview the affected pages and inspect navigation, heading links, and
   images. Check rendered redirect output and test old URLs in an environment that
   applies GitLab Pages redirects; a Hugo server alone does not validate them.
1. If local tools are unavailable, use the authorized MR pipeline. Wait for the latest
   commit's CI/CD results, inspect job logs and reports, and fix relevant failures.
   Repeat affected checks after fixes. A running pipeline or zero files checked is
   not successful validation. Report checks CI does not cover, including rendered
   behavior that could not be exercised.

If a move is interrupted, inspect the current diff and continue from the existing
old-to-new mapping. Preserve unrelated edits; do not rerun broad replacements or
reset the checkout. If validation is blocked by access or infrastructure, identify
the blocker and leave validation pending rather than claiming completion.

In the MR, record old and new URLs, redirect removal dates, navigation and image
changes, validation results, and any missing coverage. Follow the user's requested
review boundary before publication or synchronization to another repository.
