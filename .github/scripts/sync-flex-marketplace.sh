#!/usr/bin/env bash
set -euo pipefail

upstream=https://github.com/flexcompute/plugin-marketplace
git fetch --no-tags "$upstream.git" refs/heads/main
revision=$(git rev-parse FETCH_HEAD)
base=$(git merge-base HEAD "$revision")
echo "Flex main: [$revision]($upstream/commit/$revision)" >> "$GITHUB_STEP_SUMMARY"
if [[ "$base" == "$revision" ]]; then
  echo "Ling main is up to date." >> "$GITHUB_STEP_SUMMARY"
  exit 0
fi

# Keep one review in flight. Never rewrite a branch containing manual resolutions.
prefix=codex/sync-flex-marketplace-
branch="$prefix$revision"
pulls="repos/$GITHUB_REPOSITORY/pulls"
pending=$(gh api --paginate "$pulls?state=open&base=main&per_page=100" \
  --jq '.[] | select(.head.repo.full_name == .base.repo.full_name) | .head.ref')
while IFS= read -r head; do
  if [[ "$head" == "$prefix"* ]]; then
    echo "Waiting for the open sync PR on $head. Rerun after review." >> "$GITHUB_STEP_SUMMARY"
    exit 0
  fi
done <<< "$pending"

closed=$(gh api -X GET "$pulls" -f base=main -f state=closed \
  -f head="$GITHUB_REPOSITORY_OWNER:$branch" --jq '.[0].html_url // empty')
if [[ -n "$closed" ]]; then
  echo "This snapshot already has a closed PR: $closed" >> "$GITHUB_STEP_SUMMARY"
  exit 0
fi

# Build a two-parent commit in the object database. Leave conflicts to GitHub's
# native PR merge instead of selecting one side or committing conflict markers.
if tree=$(git merge-tree --write-tree HEAD "$revision"); then
  tip=$(git -c user.name='github-actions[bot]' \
    -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
    commit-tree "$tree" -p HEAD -p "$revision" -m "Merge Flex marketplace at ${revision:0:12} into Ling")
  note="Git merged the changes cleanly. Check the Ling branding, installers and Photon MCP configuration."
else
  status=$?
  if [[ "$status" != 1 ]]; then exit "$status"; fi
  tip=$revision
  note="**Merge conflicts.** Merge main into this branch and resolve the conflicts manually. Preserve Ling branding, installers and Photon MCP configuration."
fi

# A previous run may have pushed successfully before PR creation failed.
if git show-ref --verify --quiet "refs/remotes/origin/$branch"; then
  if ! git merge-base --is-ancestor "$revision" "origin/$branch"; then
    echo "::error::Unexpected history on $branch. Inspect it before retrying."
    exit 1
  fi
else
  git push origin "$tip:refs/heads/$branch"
fi

cat > "$RUNNER_TEMP/sync-pr.md" <<EOF
Sync [Flex marketplace changes]($upstream/compare/$base...$revision) into Ling main.

$note

Run \`python3 -m unittest test_marketplace\` on the merged result. Use **Create a merge commit** to preserve Flex history for the next sync.
EOF
echo "$note" >> "$GITHUB_STEP_SUMMARY"
echo "branch=$branch" >> "$GITHUB_OUTPUT"
echo "revision=$revision" >> "$GITHUB_OUTPUT"
