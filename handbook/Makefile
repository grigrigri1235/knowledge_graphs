# Docsy 0.17.0+ requires Dart Sass; expose the npm-pinned compiler and PostCSS to Hugo.
# https://www.docsy.dev/blog/2026/0.17.0/
export PATH := $(CURDIR)/node_modules/.bin:$(PATH)
# Docker needs the original Git metadata path when this checkout is a worktree.
export HANDBOOK_GIT_COMMON_DIR := $(shell git rev-parse --path-format=absolute --git-common-dir)
HUGO_VERSION := $(shell sed -n 's/^hugo-extended //p' .tool-versions)
HUGO_IMAGE ?= ghcr.io/gohugoio/hugo:v$(HUGO_VERSION)
HUGO_PORT ?= 1313
DOCKER_ARGS ?=
DOCKER_MOUNT_ARGS ?=
HUGO_ARGS ?=

.PHONY: prep clean sync-data build view docker-prep docker-build docker-view
.PHONY: compose-prep compose-build compose-view compose-down
prep:
	@npm ci

clean:
	@rm -rf public

sync-data:
	@scripts/sync-data.sh

build: prep clean sync-data
	@hugo $(HUGO_ARGS)

view: prep clean sync-data
	@hugo server --navigateToChanged $(HUGO_ARGS)

# Direct Docker remains available without the Compose plugin.
# Anonymous volumes keep container dependencies separate from host packages.
DOCKER_RUN = docker run --rm --init --user root --entrypoint sh $(DOCKER_ARGS) \
	--mount "type=bind,source=$(CURDIR),destination=$(CURDIR)$(DOCKER_MOUNT_ARGS)" \
	--mount "type=bind,source=$(HANDBOOK_GIT_COMMON_DIR),destination=$(HANDBOOK_GIT_COMMON_DIR),readonly" \
	--mount "type=volume,destination=$(CURDIR)/node_modules" \
	--mount "type=volume,destination=/cache" \
	--env HUGO_CACHEDIR=/cache/hugo --env GOPATH=/cache/go --env npm_config_cache=/cache/npm \
	--env HUGOxPARAMSxGITLAB_API_KEY --env HANDBOOK_SYNC_TOKEN --env WWW_GITLAB_COM_REF \
	--workdir "$(CURDIR)"

docker-prep:
	@$(DOCKER_RUN) $(HUGO_IMAGE) scripts/docker-entrypoint.sh true

docker-build:
	@$(DOCKER_RUN) $(HUGO_IMAGE) scripts/docker-entrypoint.sh make build HUGO_ARGS="--enableGitInfo $(HUGO_ARGS)"

docker-view:
	@$(DOCKER_RUN) --publish 127.0.0.1:$(HUGO_PORT):$(HUGO_PORT) $(HUGO_IMAGE) scripts/docker-entrypoint.sh make view HUGO_ARGS="--bind 0.0.0.0 --port $(HUGO_PORT) --poll 1s $(HUGO_ARGS)"

# Compose is an additional workflow, with persistent dependency/cache volumes.
compose-prep:
	@docker compose run --rm hugo true

compose-build:
	@docker compose run --rm hugo make build HUGO_ARGS="--enableGitInfo $(HUGO_ARGS)"

compose-view:
	@docker compose up

compose-down:
	@docker compose down

.PHONY: lint
lint:
	@MODIFIED_MD_FILES=$$(git diff --name-only HEAD | grep '\.md$$'); \
	if [ -n "$$MODIFIED_MD_FILES" ]; then \
		echo "Running markdown linters on:"; \
		printf "  - %s\n" $$MODIFIED_MD_FILES; \
		echo "\n******** markdownlint ********"; \
		$(MAKE) markdownlint --no-print-directory; MARKDOWN_EXIT_CODE="$$?"; \
		echo "\n********     vale     ********"; \
		$(MAKE) vale --no-print-directory; VALE_EXIT_CODE="$$?"; \
		echo "\n******************************"; \
		echo "\nFor more information, see: https://handbook.gitlab.com/docs/development/#linting-content"; \
		let "EXIT_CODE = $${MARKDOWN_EXIT_CODE} + $${VALE_EXIT_CODE}"; \
		exit $${EXIT_CODE}; \
	else \
		echo "No markdown files to lint"; \
	fi

.PHONY: markdownlint
markdownlint:
	@STARTING_COMMIT="" scripts/markdownlint.sh HEAD

.PHONY: vale
vale:
	@STARTING_COMMIT="" scripts/vale.sh HEAD
