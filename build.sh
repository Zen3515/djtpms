#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "$0")"
commit=$(git rev-parse HEAD)
component=custom_components/djtpms
version=$(git show "$commit:$component/manifest.json" | jq -er '.version')
tag=${1:-v$version}

if [[ ! $tag =~ ^v[0-9]{4}\.(0?[1-9]|1[0-2])\.[0-9]+$ || $tag != "v$version" ]]; then
    echo "Expected a vYYYY.M.P tag matching manifest version $version, got $tag" >&2
    exit 1
fi
if [[ $(git rev-parse --verify --quiet "refs/tags/$tag^{commit}") != "$commit" ]]; then
    echo "The tag $tag must point to the checked-out commit." >&2
    exit 1
fi

build_dir=$(mktemp -d "$PWD/.djtpms.XXXXXX")
trap 'rm -rf -- "$build_dir"' EXIT

# Read the tagged tree directly so local edits cannot enter a release.
git archive --format=zip --output="$build_dir/djtpms.zip" "$commit:$component" -- \
    '*.py' manifest.json strings.json 'translations/*.json'
unzip -tq "$build_dir/djtpms.zip"
mv -- "$build_dir/djtpms.zip" djtpms.zip
