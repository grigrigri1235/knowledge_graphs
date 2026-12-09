#!/bin/ash

# Usage: scripts/hugo-build-with-metrics.sh [Hugo arguments...]
# Requires Alpine ash, GNU time, and Hugo. HUGO_*_FILE variables below override
# artifact paths. HUGO_PROFILE accepts true/false (default false), including in
# scheduled pipelines. Metrics failures fail the job; build failures take priority.
set -e -o pipefail
export LC_ALL=C
hugo_exit_code=0
trap 'status=$?; if [ "$status" -ne 0 ]; then echo "Hugo metrics collection failed" >&2; fi; if [ "$hugo_exit_code" -ne 0 ]; then exit "$hugo_exit_code"; fi' EXIT
case "${HUGO_PROFILE:-false}" in
  true|false) ;;
  *) echo 'HUGO_PROFILE must be true or false' >&2; exit 2 ;;
esac

# Enable profiling on the regular build without changing its caller arguments.
if [ "${HUGO_PROFILE:-false}" = "true" ]; then
  set -- "$@" --templateMetrics --templateMetricsHints --printMemoryUsage
fi

HUGO_OUTPUT_FILE=${HUGO_OUTPUT_FILE:-hugo-output.log}
HUGO_METRICS_FILE=${HUGO_METRICS_FILE:-hugo-metrics.tsv}
HUGO_RESOURCE_FILE=${HUGO_RESOURCE_FILE:-hugo-resource-metrics.tsv}
HUGO_OPENMETRICS_FILE=${HUGO_OPENMETRICS_FILE:-metrics.txt}

# GNU time captures resource usage; tee preserves live output. pipefail ensures
# a failed build or log write is not hidden by the other pipeline command.
if /usr/bin/time -q -f 'hugo_max_rss\t%M\tkilobytes\nhugo_user_time\t%U\tseconds\nhugo_system_time\t%S\tseconds' \
  -o "$HUGO_RESOURCE_FILE" hugo "$@" 2>&1 | tee "$HUGO_OUTPUT_FILE"; then
  hugo_exit_code=0
else
  hugo_exit_code=$?
fi

printf 'metric\tvalue\tunit\n' > "$HUGO_METRICS_FILE"
awk '
  $1 == "Pages" { print "pages\t" $NF "\tcount" }
  $1 == "Paginator" && $2 == "pages" { print "paginator_pages\t" $NF "\tcount" }
  $1 == "Non-page" && $2 == "files" { print "non_page_files\t" $NF "\tcount" }
  $1 == "Static" && $2 == "files" { print "static_files\t" $NF "\tcount" }
  $1 == "Processed" && $2 == "images" { print "processed_images\t" $NF "\tcount" }
  $1 == "Aliases" { print "aliases\t" $NF "\tcount" }
  $1 == "Cleaned" { print "cleaned\t" $NF "\tcount" }
  $1 == "Total" && $2 == "in" { print "hugo_total\t" $(NF - 1) "\tmilliseconds" }
' "$HUGO_OUTPUT_FILE" >> "$HUGO_METRICS_FILE"

awk '
  /WARN / { warnings++ }
  /Code owner .*not found/ { fallbacks++ }
  END { printf "warnings\t%d\tcount\ncode_owner_fallbacks\t%d\tcount\n", warnings, fallbacks }
' "$HUGO_OUTPUT_FILE" >> "$HUGO_METRICS_FILE"
cat "$HUGO_RESOURCE_FILE" >> "$HUGO_METRICS_FILE"

# GitLab compares this OpenMetrics report with the target-branch pipeline and
# displays changes in the merge request metrics widget. Format and CI setup:
# https://docs.gitlab.com/ci/testing/metrics_reports/#configure-metrics-reports
awk -F '\t' '
  NR == 1 { next }
  NF != 3 || $1 !~ /^[a-z_]+$/ || $2 !~ /^[0-9]+([.][0-9]+)?$/ { invalid=1; next }
  $1 == "hugo_total" {
    printf "hugo_build_duration_seconds %.3f\n", $2 / 1000
    next
  }
  $1 == "hugo_max_rss" {
    printf "hugo_build_max_rss_bytes %.0f\n", $2 * 1024
    next
  }
  {
    name = $1
    sub(/^hugo_/, "", name)
    printf "hugo_build_%s %s\n", name, $2
  }
  END { if (invalid) exit 1; print "# EOF" }
' "$HUGO_METRICS_FILE" > "$HUGO_OPENMETRICS_FILE"

exit 0
