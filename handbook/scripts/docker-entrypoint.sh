#!/bin/sh
set -eu

# Use the same Hugo image as CI, with the tools needed by the local Makefile.
apk add --no-cache make curl wget
# Trust only the checkout explicitly mounted by the contributor.
git config --global --add safe.directory "$PWD"
# Docsy 0.16.0+ supplies Bootstrap/Font Awesome through the generated npm workspace.
# https://www.docsy.dev/blog/2026/0.16.0/
# Docsy 0.17.0+ also needs Dart Sass; npm installs it and the Makefile exposes its CLI.
# https://www.docsy.dev/blog/2026/0.17.0/
# Preview and build install dependencies through their prep prerequisite.
case "${1:-} ${2:-}" in
  "make view"|"make build") ;;
  *) npm ci ;;
esac
exec "$@"
