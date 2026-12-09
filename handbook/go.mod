module gitlab.com/gitlab-com/content-sites/handbook

go 1.25.7

// Docsy 0.16.0+ moved the theme to this module; Bootstrap and Font Awesome
// now come from the generated npm workspace instead of Hugo modules.
// https://www.docsy.dev/blog/2026/0.16.0/
require (
	github.com/google/docsy/theme v0.17.0
	gitlab.com/gitlab-com/content-sites/docsy-gitlab v0.4.6
)
