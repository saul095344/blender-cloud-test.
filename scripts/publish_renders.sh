#!/usr/bin/env bash
# Push preview.png, meta.json and render_log.txt (small files only) to the 'renders' branch.
# Runs even if the render failed, so the log is always readable. Never pushes .blend or video.
set -euo pipefail
SCENE="${SCENE:?}"
MAX_BYTES=$((5 * 1024 * 1024))
DEST="renders/${SCENE}"
WORK="$(mktemp -d)"
REMOTE="${RENDERS_REMOTE:-https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}}"

if git ls-remote --exit-code --heads "$REMOTE" renders >/dev/null 2>&1; then
  git clone --quiet --depth 1 --branch renders "$REMOTE" "$WORK/r"
else
  mkdir "$WORK/r"; git -C "$WORK/r" init --quiet -b renders
  git -C "$WORK/r" remote add origin "$REMOTE"
fi
mkdir -p "$WORK/r/$DEST"
rm -f "$WORK/r/$DEST/preview.png" "$WORK/r/$DEST/meta.json" "$WORK/r/$DEST/log.txt"   # never leave a stale preview from an older run
status="failed"
if [ -s "out/${SCENE}.png" ]; then
  sz=$(stat -c %s "out/${SCENE}.png")
  if [ "$sz" -le "$MAX_BYTES" ]; then cp "out/${SCENE}.png" "$WORK/r/$DEST/preview.png"; status="ok"
  else echo "preview.png is $sz bytes (> limit), not committing"; fi
fi
[ -s "out/${SCENE}_meta.json" ] && cp "out/${SCENE}_meta.json" "$WORK/r/$DEST/meta.json"
[ -s out/render_log.txt ] && tail -n 400 out/render_log.txt > "$WORK/r/$DEST/log.txt"
cat > "$WORK/r/$DEST/run.json" <<J
{"scene": "${SCENE}", "status": "${status}", "run_id": "${GITHUB_RUN_ID}", "sha": "${GITHUB_SHA}", "run_url": "${GITHUB_SERVER_URL}/${GITHUB_REPOSITORY}/actions/runs/${GITHUB_RUN_ID}"}
J
cd "$WORK/r"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -A
git commit --quiet -m "render ${SCENE}: ${status} (run ${GITHUB_RUN_ID})" || { echo "nothing to commit"; exit 0; }
git push --quiet origin HEAD:renders
echo "Published ${DEST} (${status})"
