#!/usr/bin/env bash
# fetch_release_assets.sh — restore the YouTube caption and transcript caches
# (software/transcription/{captions,transcripts}/, gitignored on main) from their
# GitHub releases, checking each file's SHA-256 against the tracked manifest.
#   software/scripts/fetch_release_assets.sh                  both trees (about 535 MB)
#   software/scripts/fetch_release_assets.sh transcripts      only the plain-text transcripts (51 MB)
#   software/scripts/fetch_release_assets.sh captions <regex>  only paths matching a grep -E pattern
set -euo pipefail
cd "$(dirname "$0")/../.."
releases=https://github.com/ActiveInferenceInstitute/courses/releases/download
fetch() {  # <tree> <tag> [pattern]
  local manifest="software/transcription/$1-release-manifest.tsv" base="$releases/$2"
  tail -n +2 "$manifest" | grep -E -- "${3:-.}" | while IFS=$'\t' read -r asset _bytes sha path; do
    if [ -f "$path" ] && echo "$sha  $path" | sha256sum -c --status; then continue; fi
    mkdir -p "$(dirname "$path")"
    curl -fsSL --retry 3 -o "$path.part" "$base/$asset"
    echo "$sha  $path.part" | sha256sum -c --status || { echo "checksum mismatch: $asset" >&2; rm -f "$path.part"; exit 1; }
    mv "$path.part" "$path"; echo "fetched $path"
  done
}
case "${1:-all}" in
  captions)    fetch captions transcription-captions-v1 "${2:-}" ;;
  transcripts) fetch transcripts transcription-transcripts-v1 "${2:-}" ;;
  all)         fetch captions transcription-captions-v1; fetch transcripts transcription-transcripts-v1 ;;
  *) echo "usage: $0 [captions|transcripts|all] [pattern]" >&2; exit 64 ;;
esac
