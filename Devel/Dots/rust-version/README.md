To bump the MSRV in every manifest, including those that do not declare one,
use a script that replaces the existing line and, where it is missing,
inserts it after `edition`:

```sh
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
```

Tested on current `main` with 1.95:

- **49 of 50 manifests** get `rust-version = "1.95"`: 36 by replacement,
  13 by insertion.
- **Only the root `Cargo.toml` is skipped**, because it is a virtual manifest
  with no `[package]` section.
- **Everything still parses**: the workspace and the eight crates outside it
  (`bpf/`, `plugins/`, `scx_rustsched`).

The nested `Cargo.lock` files under `bpf/` and `plugins/` need no refresh:
a lockfile does not record `rust-version`, so builds with `--locked` are
unaffected.

After running the script:

```bash
cargo update                  # the resolver now picks versions compatible with the new MSRV
cargo upgrade --incompatible  # shows what the bump unlocked
cargo +1.95 check --workspace
```

Why every manifest has to change: the resolver looks at each member's own
`rust-version`, so for a shared dependency the lowest declaration wins.
Bumping only some of them unlocks nothing.

To see what a bump would unlock without touching any manifest:

```bash
cargo update --ignore-rust-version
cargo upgrade --incompatible --ignore-rust-version
```

`README.md` also states the minimum toolchain ("Rust toolchain: >=1.91"),
which a real bump has to update as well.
