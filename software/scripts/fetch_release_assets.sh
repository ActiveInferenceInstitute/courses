#!/usr/bin/env bash
# fetch_release_assets.sh — restore generated trees that are not tracked in Git
# from their GitHub releases, checking every file's SHA-256 against the tracked
# manifests.
#   software/scripts/fetch_release_assets.sh                    all trees (about 1.0 GB)
#   software/scripts/fetch_release_assets.sh transcripts        only the plain-text YouTube transcripts (51 MB)
#   software/scripts/fetch_release_assets.sh captions <regex>   only caption paths matching a grep -E pattern
#   software/scripts/fetch_release_assets.sh published          the published/ course bundles (about 486 MB)
#   software/scripts/fetch_release_assets.sh published <regex>  only course folders matching a pattern
#
# published/ archives come from the release named by PUBLISHED_RELEASE_TAG
# (default: published-2026-12); export a newer tag to fetch a later publish run.
set -euo pipefail
cd "$(dirname "$0")/../.."
ROOT=$PWD
releases=https://github.com/ActiveInferenceInstitute/courses/releases/download
PUBLISHED_RELEASE_TAG=${PUBLISHED_RELEASE_TAG:-published-2026-12}

fetch_files() {  # <tree> <tag> [pattern]
  local manifest="software/transcription/$1-release-manifest.tsv" base="$releases/$2"
  tail -n +2 "$manifest" | grep -E -- "${3:-.}" | while IFS=$'\t' read -r asset _bytes sha path; do
    if [ -f "$path" ] && echo "$sha  $path" | sha256sum -c --status; then continue; fi
    mkdir -p "$(dirname "$path")"
    curl -fsSL --retry 3 -o "$path.part" "$base/$asset"
    echo "$sha  $path.part" | sha256sum -c --status || { echo "checksum mismatch: $asset" >&2; rm -f "$path.part"; exit 1; }
    mv "$path.part" "$path"; echo "fetched $path"
  done
}

fetch_published() {  # [pattern]
  local manifest=published/release-manifest.tsv members=published/release-members.tsv
  local pattern=${1:-.} stage asset bytes sha path actual course
  [ -f "$manifest" ] || { echo "missing $manifest" >&2; exit 66; }
  command -v rsync >/dev/null 2>&1 || { echo "rsync is required" >&2; exit 69; }
  stage=$(mktemp -d "${TMPDIR:-/tmp}/courses-published.XXXXXX")
  trap 'rm -rf "$stage"' EXIT
  while IFS=$'\t' read -r asset bytes sha path; do
    [ -n "$asset" ] || continue
    printf '%s\n' "$asset" | grep -Eq -- "$pattern" || continue
    curl -fsSL --retry 3 -o "$stage/$asset.part" "$releases/$PUBLISHED_RELEASE_TAG/$asset"
    actual=$(wc -c < "$stage/$asset.part" | tr -d ' ')
    if [ "$actual" != "$bytes" ]; then
      echo "size mismatch: $asset is $actual bytes, manifest says $bytes" >&2
      exit 1
    fi
    echo "$sha  $stage/$asset.part" | sha256sum -c --status \
      || { echo "archive checksum mismatch: $asset" >&2; exit 1; }
    mv "$stage/$asset.part" "$stage/$asset"

    mkdir -p "$stage/extract/published"
    zstd -dc "$stage/$asset" | tar -xf - -C "$stage/extract/published"
    awk -F'\t' -v a="$asset" 'NR > 1 && $1 == a { print $4 "  " $2 }' "$members" > "$stage/members.check"
    if ! ( cd "$stage/extract" && sha256sum -c --status "$stage/members.check" ); then
      echo "member checksum mismatch: $asset" >&2
      exit 1
    fi

    course=${path#published/}
    mkdir -p published
    rsync -a --delete "$stage/extract/published/$course/" "published/$course/"
    echo "restored $path ($asset, $bytes bytes)"
    rm -rf "$stage/extract" "$stage/$asset" "$stage/members.check"
  done < <(tail -n +2 "$manifest")
}

case "${1:-all}" in
  captions)    fetch_files captions transcription-captions-v1 "${2:-}" ;;
  transcripts) fetch_files transcripts transcription-transcripts-v1 "${2:-}" ;;
  published)   fetch_published "${2:-}" ;;
  all)
    fetch_files captions transcription-captions-v1
    fetch_files transcripts transcription-transcripts-v1
    fetch_published
    ;;
  *) echo "usage: $0 [captions|transcripts|published|all] [pattern]" >&2; exit 64 ;;
esac
