#!/usr/bin/env bash
# Print, as a JSON array of {"number", "merge_sha"}, the pull requests merged into the
# default branch that one registration run must register.
#
#   INPUT_PR set:  that PR, which must be merged into the default branch (else exit 1).
#   EVENT_NAME=schedule: every merged PR labelled DEFERRED_LABEL, i.e. refused by
#                  arXiv's monthly endorsement limit and waiting for a retry.
#   otherwise:     every PR merged by the commits of the push BEFORE..PUSHED_SHA
#                  (one push can carry several merges); [] for a push of direct commits.
#
# Env: GITHUB_REPOSITORY, INPUT_PR, EVENT_NAME, DEFERRED_LABEL, BEFORE, PUSHED_SHA.
# Needs gh and jq.
set -euo pipefail

repo="$GITHUB_REPOSITORY"
default_branch="$(gh api "repos/${repo}" --jq .default_branch)"

if [ -n "${INPUT_PR:-}" ]; then
  pr_json="$(gh api "repos/${repo}/pulls/${INPUT_PR}")"
  if [ "$(jq -r '.merged' <<< "$pr_json")" != "true" ] || \
     [ "$(jq -r '.base.ref' <<< "$pr_json")" != "$default_branch" ]; then
    echo "PR #${INPUT_PR} is not a merged PR into the default branch." >&2
    exit 1
  fi
  jq -c '[{number, merge_sha: .merge_commit_sha}]' <<< "$pr_json"
  exit 0
fi

if [ "${EVENT_NAME:-}" = schedule ]; then
  gh api --paginate "repos/${repo}/issues?state=closed&labels=${DEFERRED_LABEL}&per_page=100" \
    --jq '.[] | select(.pull_request.merged_at != null) | .number' |
  while read -r number; do
    gh api "repos/${repo}/pulls/${number}" \
      --jq "select(.base.ref == \"${default_branch}\") | {number, merge_sha: .merge_commit_sha}"
  done | jq -cs .
  exit 0
fi

if [ -z "${BEFORE:-}" ] || [ "$BEFORE" = 0000000000000000000000000000000000000000 ]; then
  shas="$PUSHED_SHA"
else
  shas="$(gh api "repos/${repo}/compare/${BEFORE}...${PUSHED_SHA}" --jq '.commits[].sha')"
fi

prs="[]"
for sha in $shas; do
  found="$(gh api "repos/${repo}/commits/${sha}/pulls" \
    --jq "[.[] | select(.merged_at != null and .base.ref == \"${default_branch}\")
           | {number, merge_sha: .merge_commit_sha}]")"
  prs="$(jq -c --argjson more "$found" '. + $more | unique_by(.number)' <<< "$prs")"
done
printf '%s\n' "$prs"
