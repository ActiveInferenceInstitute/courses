#!/usr/bin/env bash
# build_published_bundles.sh — package the generated published/ tree as one
# deterministic .tar.zst per course folder and refresh the release manifests.
#
#   software/scripts/build_published_bundles.sh                    all course folders
#   software/scripts/build_published_bundles.sh --courses "youtube ai-401"
#   software/scripts/build_published_bundles.sh --verify           re-extract and hash-check
#   software/scripts/build_published_bundles.sh --out DIR          write archives to DIR
#
# Archives are written to dist/published-bundles/published-<course>.tar.zst
# (dist/ is gitignored) and are byte-reproducible for a given tree and zstd
# version. Tracked files supplied to every clone and to the fetch script:
#   published/release-manifest.tsv          asset, bytes, sha256, path (one bundle row)
#   published/<asset>.sha256s               per-member sha256 and repository path
#
# The tar/zstd command is the one agents/release-assets.sh documents for bundle
# rows, so its build/upload/fetch/check modes work against this manifest.
# Requires GNU tar (`brew install gnu-tar`) and zstd.
set -euo pipefail
cd "$(dirname "$0")/../.."
ROOT=$PWD

OUT="dist/published-bundles"
VERIFY=""
COURSES=""
PARTIAL=""

usage() {
    cat <<'EOF'
usage: software/scripts/build_published_bundles.sh [--courses "a b ..."] [--out DIR] [--verify]

  --courses   space-separated course folder names under published/ (default: all)
  --out       output directory for .tar.zst archives (default: dist/published-bundles)
  --verify    after each build, extract the archive and check every member sha256
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --courses) COURSES=${2:?--courses needs a value}; PARTIAL=1; shift 2 ;;
        --out)     OUT=${2:?--out needs a value}; shift 2 ;;
        --verify)  VERIFY=1; shift ;;
        -h|--help) usage; exit 0 ;;
        *) echo "unknown argument: $1" >&2; usage >&2; exit 64 ;;
    esac
done

# The nonzero tar --sort=name / --mtime / --owner options and --format=gnu are
# GNU tar only.
GNU_TAR=${GNU_TAR:-}
if [ -z "$GNU_TAR" ]; then
    for candidate in gtar tar; do
        if command -v "$candidate" >/dev/null 2>&1 \
            && "$candidate" --version 2>/dev/null | grep -q 'GNU tar'; then
            GNU_TAR=$(command -v "$candidate")
            break
        fi
    done
fi
if [ -z "$GNU_TAR" ]; then
    echo "GNU tar is required (on macOS: brew install gnu-tar)" >&2
    exit 69
fi
command -v zstd >/dev/null 2>&1 || { echo "zstd is required (on macOS: brew install zstd)" >&2; exit 69; }
command -v sha256sum >/dev/null 2>&1 || { echo "sha256sum is required (coreutils)" >&2; exit 69; }
[ -d published ] || { echo "published/ not found; run the publish pipeline first" >&2; exit 66; }

if [ -z "$COURSES" ]; then
    COURSES=$(for d in published/*/; do
        [ -d "$d" ] || continue
        course=${d%/}
        printf '%s\n' "${course#published/}"
    done | LC_ALL=C sort | tr '\n' ' ')
fi

mkdir -p "$OUT"
BUNDLES_TSV=$(mktemp "${TMPDIR:-/tmp}/published-bundles.XXXXXX")
REBUILT=$(mktemp "${TMPDIR:-/tmp}/published-rebuilt.XXXXXX")
cleanup() { rm -f "$BUNDLES_TSV" "$REBUILT"; }
trap cleanup EXIT

printf 'asset\tbytes\tsha256\tpath\n' > "$BUNDLES_TSV"

total_bytes=0
bundle_count=0
member_count=0

for course in $COURSES; do
    course=${course%/}
    src="published/$course"
    [ -d "$src" ] || { echo "missing course folder: $src" >&2; exit 66; }
    asset="published-$course.tar.zst"

    if ! LC_ALL=C "$GNU_TAR" --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner \
            --format=gnu -cf - -C published "$course" \
        | zstd -q -19 -T1 -f -o "$OUT/$asset"; then
        echo "deterministic tar/zstd pipeline failed: $asset" >&2
        exit 1
    fi

    bytes=$(wc -c < "$OUT/$asset" | tr -d ' ')
    sha=$(sha256sum "$OUT/$asset" | cut -d' ' -f1)
    printf '%s\t%s\t%s\t%s\n' "$asset" "$bytes" "$sha" "published/$course" >> "$BUNDLES_TSV"
    printf '%s\n' "$asset" >> "$REBUILT"

    # One inventory per bundle, sorted by path: sha256, two spaces, repository path.
    # This is the member list agents/release-assets.sh verifies after fetch/upload.
    expected=$(find "$src" -type f | wc -l | tr -d ' ')
    find "$src" -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum > "published/$asset.sha256s"
    produced=$(wc -l < "published/$asset.sha256s" | tr -d ' ')
    if [ "$produced" -ne "$expected" ]; then
        echo "member inventory incomplete for $asset: $produced of $expected files" >&2
        exit 1
    fi

    if [ -n "$VERIFY" ]; then
        stage=$(mktemp -d "${TMPDIR:-/tmp}/published-verify.XXXXXX")
        mkdir -p "$stage/published"
        zstd -dc "$OUT/$asset" | "$GNU_TAR" -xf - -C "$stage/published"
        if ! ( cd "$stage" && sha256sum -c --status "$ROOT/published/$asset.sha256s" ); then
            echo "verification failed: $asset" >&2
            rm -rf "$stage"
            exit 1
        fi
        rm -rf "$stage"
        echo "verified $asset ($produced files)"
    fi

    echo "built $asset ($bytes bytes, sha256 $sha, $produced files)"
    total_bytes=$((total_bytes + bytes))
    bundle_count=$((bundle_count + 1))
    member_count=$((member_count + produced))
done

# A partial rebuild keeps rows for untouched assets, so the manifest continues to
# describe every archive in the release. Rows are sorted for a stable diff.
merge_manifest() {  # <new-tsv> <tracked-tsv>
    local new=$1 existing=$2 merged
    if [ -n "$PARTIAL" ] && [ -f "$existing" ]; then
        merged=$(mktemp "${TMPDIR:-/tmp}/published-merge.XXXXXX")
        awk -F'\t' 'NR == FNR { rebuilt[$1] = 1; next } FNR == 1 { print; next } !($1 in rebuilt)' \
            "$REBUILT" "$existing" >> "$merged"
        tail -n +2 "$new" >> "$merged"
        { head -1 "$merged"; tail -n +2 "$merged" | LC_ALL=C sort -u; } > "$existing"
        rm -f "$merged" "$new"
    else
        mv "$new" "$existing"
        chmod 644 "$existing"
    fi
}
merge_manifest "$BUNDLES_TSV" published/release-manifest.tsv
trap - EXIT
rm -f "$REBUILT"

echo "wrote $bundle_count bundles, $member_count members, $total_bytes bytes to $OUT"
echo "manifest: published/release-manifest.tsv (member inventories: published/<asset>.sha256s)"
