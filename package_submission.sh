#!/usr/bin/env bash
# Builds the Moodle submission zip: project folder + report + slides.
# usage: ./package_submission.sh GroupName
set -euo pipefail
GROUP="${1:-FeedbackAnalyzer}"
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT_DIR="$(dirname "$HERE")"
STAGE="$(mktemp -d)"
NAME="${GROUP}_COMP3071_A3"
mkdir -p "$STAGE/$NAME"

rsync -a "$HERE/" "$STAGE/$NAME/FeedbackAnalyzer/" \
  --exclude .venv --exclude __pycache__ --exclude .pytest_cache --exclude 'results/transformer_cache.npz' \
  --exclude 'docs/*.js' --exclude 'docs/~$*'
cp "$HERE/docs/Feedback_Analyzer_Report.docx" "$STAGE/$NAME/"
cp "$HERE/docs/Feedback_Analyzer_Presentation.pptx" "$STAGE/$NAME/"
[ -f "$HERE/docs/Feedback_Analyzer_Report.pdf" ] && cp "$HERE/docs/Feedback_Analyzer_Report.pdf" "$STAGE/$NAME/"

rm -f "$OUT_DIR/$NAME.zip"
(cd "$STAGE" && zip -qr "$OUT_DIR/$NAME.zip" "$NAME")
rm -rf "$STAGE"
echo "created $OUT_DIR/$NAME.zip"
