#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "$0")"
tag=${1-$(git describe --tags --exact-match --match 'v[0-9]*' HEAD 2>/dev/null || true)}

if [[ $# -gt 1 || ! $tag =~ ^v[1-9][0-9]{3}\.([1-9]|1[0-2])\.(0|[1-9][0-9]*)$ ]]; then
    echo "Expected a release tag such as v2026.12.1 or v2027.1.0" >&2
    exit 1
fi
commit=$(git rev-parse --verify "refs/tags/$tag^{commit}")
if [[ $commit != "$(git rev-parse HEAD)" ]]; then
    echo "The tag $tag must point to the checked-out commit." >&2
    exit 1
fi

component=custom_components/djtpms
umask 022
build_dir=$(mktemp -d "$PWD/.djtpms.XXXXXX")
trap 'rm -rf -- "$build_dir"' EXIT

# Stamp only the exported copy. The working tree may contain local edits.
git archive "$commit" "$component" | tar -x -C "$build_dir"
(
    cd "$build_dir/$component"
    jq -e --arg version "${tag#v}" 'select(.domain == "djtpms") | .version = $version' \
        manifest.json > manifest.tmp
    touch -r manifest.json manifest.tmp
    mv manifest.tmp manifest.json
    TZ=UTC LC_ALL=C zip -q -X -MM "$build_dir/djtpms.zip" ./*.py manifest.json strings.json translations/*.json
)
unzip -tq "$build_dir/djtpms.zip"
mv -- "$build_dir/djtpms.zip" djtpms.zip
