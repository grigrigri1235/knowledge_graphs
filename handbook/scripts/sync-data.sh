#!/bin/sh

set -eu

PUBLIC_DATA_DIR="data/public"
WWW_GITLAB_COM_REF=${WWW_GITLAB_COM_REF:-"master"}

# Only show debug info if DEBUG_DOWNSTREAM_SYNC is true
if [[ -n "${DEBUG_DOWNSTREAM_SYNC:-}" ]]; then
  echo "=== SYNC DATA DEBUG INFO ==="
  echo "WWW_GITLAB_COM_REF: ${WWW_GITLAB_COM_REF}"
  echo "CI_COMMIT_SHA: ${CI_COMMIT_SHA:-'not set'}"
  echo "CI_PIPELINE_SOURCE: ${CI_PIPELINE_SOURCE:-'not set'}"
  echo "BUILD_AND_TEST_ONLY: ${BUILD_AND_TEST_ONLY:-'not set'}"
  echo "DEBUG_DOWNSTREAM_SYNC: ${DEBUG_DOWNSTREAM_SYNC}"
  echo "Expected: specific commit SHA (not 'master')"
  echo "============================="
fi

download() {
  url=$1
  outfile=$2
  max_attempts=5

  echo "fetching ${outfile} from ${url}..."

  attempt=1
  while [ $attempt -le $max_attempts ]; do
    if [ -n "${HANDBOOK_SYNC_TOKEN:-}" ] && echo "${url}" | grep -q "^https://gitlab\.com/"; then
      # Authenticated branch: do NOT follow redirects. curl strips the
      # Authorization header on cross-host redirects but not custom headers
      # like PRIVATE-TOKEN, so following a redirect here could leak the token
      # to another host. The gitlab.com raw URLs this branch fetches do not
      # redirect, so no redirect-following is needed.
      curl --silent --show-error --fail \
        --header "PRIVATE-TOKEN: ${HANDBOOK_SYNC_TOKEN}" \
        --output "${outfile}" "${url}" && return 0 || true
    else
      # Unauthenticated branch: follow redirects. Files fetched without a
      # token can sit behind a redirect (for example the about.gitlab.com
      # custom domain 301-redirects to the GitLab Pages host). No sensitive
      # headers are sent here, so following the redirect is safe.
      curl --silent --show-error --fail --location \
        --output "${outfile}" "${url}" && return 0 || true
    fi

    echo "Attempt ${attempt}/${max_attempts} failed. Retrying in $((attempt * 10))s..."
    sleep $((attempt * 10))
    attempt=$((attempt + 1))
  done

  echo "ERROR: Failed to download ${url} after ${max_attempts} attempts." >&2
  return 1
}

mkdir -p "$PUBLIC_DATA_DIR"

# Download the data files for the handbook repos
data_files="\
categories.yml \
currency_conversions.yml \
data_warehouse_sources.yml \
entity_mapper.yml \
features.yml \
jobs_to_be_done.yml \
projects.yml \
releases.yml \
sections.yml \
service_maturity.yml \
services.yml \
stages.yml \
tech_stack.yml \
"

echo "=== DOWNLOADING FILES FROM COMMIT: ${WWW_GITLAB_COM_REF} ==="

for file in $data_files; do
  outfile=$(basename "$file")
  url="https://gitlab.com/gitlab-com/www-gitlab-com/-/raw/${WWW_GITLAB_COM_REF}/data/${file}"

  download "$url" "$PUBLIC_DATA_DIR/$outfile"

  # Only show detailed verification if DEBUG_DOWNSTREAM_SYNC is true
  if [[ -n "${DEBUG_DOWNSTREAM_SYNC:-}" ]]; then
    echo "=== FILE SOURCE VERIFICATION: $outfile ==="
    echo "Downloaded from URL: $url"
    echo "Content hash: $(sha256sum "$PUBLIC_DATA_DIR/$outfile" | cut -d' ' -f1)"
    echo "=============================================="
  fi
done

# Download the team.yml file direct from the public handbook website.
# The combined team.yml is generated, so it's not checked in the repo.
# More details in https://gitlab.com/gitlab-com/www-gitlab-com/-/blob/master/doc/team_database.md?ref_type=heads
#
# We fetch the GitLab Pages URL directly rather than the about.gitlab.com custom
# domain. The custom domain 301-redirects to this URL; fetching the Pages URL
# directly avoids the extra redirect hop. The unauthenticated download branch
# also follows redirects, so the about.gitlab.com URL would work too, but the
# direct URL is preferred for reliability.
#
# If this download fails, the file at
# https://gitlab-com.gitlab.io/www-gitlab-com/company/team/team.yml
# may be temporarily unavailable. Please escalate in Slack in #handbook and check
# #handbook-escalation for errors. See also the handbook monitoring docs:
# https://handbook.gitlab.com/docs/development/architecture/#handbook-monitoring
if ! download "https://gitlab-com.gitlab.io/www-gitlab-com/company/team/team.yml" "$PUBLIC_DATA_DIR/team.yml"; then
  echo "=========================================================" >&2
  echo "ERROR: team.yml download failed after all retry attempts." >&2
  echo "" >&2
  echo "The file at https://gitlab-com.gitlab.io/www-gitlab-com/company/team/team.yml" >&2
  echo "may be temporarily unavailable." >&2
  echo "" >&2
  echo "To debug and escalate:" >&2
  echo "  1. Check #handbook and #handbook-escalation on Slack." >&2
  echo "  2. Review handbook monitoring: https://handbook.gitlab.com/docs/development/architecture/#handbook-monitoring" >&2
  echo "  3. Verify the URL manually: curl -I https://gitlab-com.gitlab.io/www-gitlab-com/company/team/team.yml" >&2
  echo "=========================================================" >&2
  exit 1
fi

echo "=== SYNC COMPLETE ==="
