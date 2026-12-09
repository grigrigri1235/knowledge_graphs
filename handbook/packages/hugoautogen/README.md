# Generated Hugo npm workspace

Hugo collects npm dependencies declared by imported theme modules into this
workspace. For Docsy, these include Bootstrap and Font Awesome.

`package.json` lists the dependencies; `hugo_packagemeta.json` records their
source modules and a checksum. Both files are generated; do not edit them manually.
Dart Sass is configured separately in the repository's root `package.json`.

For everyday editing, use `make view` or `make build`. Both run `npm ci` to install
the committed dependencies. You do not need to regenerate this workspace.

## Refreshing dependencies (maintainers)

After updating the Docsy or `docsy-gitlab` module version in `go.mod`, run these
commands from the repository root:

```shell
hugo mod tidy
hugo mod npm pack
npm install
```

Review and commit changes to `go.mod`, `go.sum`, the root `package.json` and
`package-lock.json`, and the generated files in this directory. Commit this README
alongside them; it is maintained documentation, not generated output.

See the [theme dependency instructions](https://gitlab.com/gitlab-com/content-sites/docsy-gitlab/-/blob/main/content/docs/development/running-locally.md#updating-theme-dependencies-maintainers).

## Upstream references

- [Hugo: Node.js dependencies](https://gohugo.io/hugo-modules/nodejs-dependencies/) explains the generated workspace and dependency checks.
- [Docsy upgrade guide](https://www.docsy.dev/blog/2026/0.16.0/#-bootstrap-and-font-awesome-via-npm) covers the npm dependency migration for Hugo-module sites.
- [Official Docsy example workspace](https://github.com/google/docsy-example/tree/main/packages/hugoautogen) shows the same structure in use.

The root `package.json` overrides Markdownlint CLI's `smol-toml` dependency to
1.7.1 for [CVE-2026-85730](https://github.com/advisories/GHSA-7w5x-hrqm-74c2).
Remove this override when Markdownlint CLI itself selects a patched version.
