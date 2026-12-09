#!/bin/sh

# Record named CI sections in the job log and as tab-separated metrics.
# Source this file, call ci_metrics_init once, then wrap commands with
# ci_run LABEL COMMAND [ARG...], e.g. ci_run sync_data ./scripts/sync-data.sh.
# Labels use lowercase ASCII letters, digits, and underscores. Commands run in
# a subshell; shell state changes do not persist. Command failures take priority
# over metrics-write failures. CI_METRICS_FILE overrides the TSV destination.

CI_METRICS_FILE=${CI_METRICS_FILE:-ci-metrics.tsv}

ci_metrics_init() {
  printf 'job\tsection\tstarted_at\tfinished_at\tduration_seconds\texit_code\n' > "$CI_METRICS_FILE"
}

ci_run() (
  if [ "$#" -lt 2 ]; then
    echo 'Usage: ci_run label command [args...]' >&2
    return 2
  fi
  case "$1" in
    ''|*[!a-z0-9_]*) echo 'ci_run: invalid label (use a-z, 0-9, _)' >&2; return 2 ;;
  esac
  _ci_section_label=$1
  shift

  _ci_section_started_at=$(date +%s)
  printf '\033[0Ksection_start:%s:%s[collapsed=true]\r\033[0K%s\n' \
    "$_ci_section_started_at" "$_ci_section_label" "$_ci_section_label"

  _ci_section_exit_code=0
  "$@" || _ci_section_exit_code=$?

  _ci_section_finished_at=$(date +%s)
  _ci_section_duration=$((_ci_section_finished_at - _ci_section_started_at))
  printf '%s\t%s\t%s\t%s\t%s\t%s\n' \
    "$(printf '%s' "${CI_JOB_NAME:-local}" | tr '\t\r\n' '   ')" "$_ci_section_label" "$_ci_section_started_at" \
    "$_ci_section_finished_at" "$_ci_section_duration" "$_ci_section_exit_code" >> "$CI_METRICS_FILE" || {
      echo 'ci_run: could not write section metrics' >&2
      [ "$_ci_section_exit_code" -ne 0 ] || _ci_section_exit_code=1
    }
  printf '\033[0Ksection_end:%s:%s\r\033[0K\n' "$_ci_section_finished_at" "$_ci_section_label"
  printf '%s completed in %ss with exit code %s\n' \
    "$_ci_section_label" "$_ci_section_duration" "$_ci_section_exit_code"

  return "$_ci_section_exit_code"
)
