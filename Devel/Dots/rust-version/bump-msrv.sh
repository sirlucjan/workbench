#!/bin/sh
# usage: bump-msrv.sh 1.95   (run in the repository root)
new=$1
git ls-files '*Cargo.toml' | while read -r f; do
    grep -q '^\[package\]' "$f" || continue            # virtual manifest, no package
    if grep -q '^rust-version *=' "$f"; then
        sed -i "s/^rust-version *=.*/rust-version = \"$new\"/" "$f"
    else
        sed -i "0,/^edition *=.*/s//&\nrust-version = \"$new\"/" "$f"
    fi
done
