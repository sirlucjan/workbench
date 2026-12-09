%global _default_patch_fuzz 2
%global commitdate 20261209
%global commit 5a4822fbe69db694578d66fc533696b061c3bb9e
%global revision 2
%global shortcommit %(c=%{commit}; echo ${c:0:7})

%define _disable_source_fetch 0
# Available profiles: “release”, “release-tiny”, “release-fast“, "release-dist"
# See: https://github.com/sched-ext/scx/blob/main/Cargo.toml
%global mode release-dist

Name:           scx-scheds-dev-git
Version:        1.1.5.%{commitdate}.%{revision}.git.%{shortcommit}
Release:        1%{?dist}
Summary:        Sched_ext Schedulers and Tools

License:        GPL-2.0-only
URL:            https://github.com/sched-ext/scx
Source0:        %{URL}/archive/%{commit}/scx-%{commit}.tar.gz

BuildRequires:  gcc
BuildRequires:  git
BuildRequires:  python
# The workspace's rust-version (MSRV).
BuildRequires:  cargo >= 1.91
BuildRequires:  rust >= 1.91
BuildRequires:  rust-src
# clang: >= 18, and >= 22 for the cid-form schedulers, which this build
# includes. scx_cargo refuses to build them with an older one.
BuildRequires:  clang >= 22
BuildRequires:  llvm >= 22
BuildRequires:  lld >= 22
BuildRequires:  elfutils-libelf
BuildRequires:  elfutils-libelf-devel
BuildRequires:  zlib
BuildRequires:  systemd
BuildRequires:  systemd-rpm-macros
BuildRequires:  bpftool
# Not in Fedora; built in this COPR project (needed for Rust BPF schedulers)
BuildRequires:  bpf-linker
Requires:  elfutils-libelf
Requires:  zlib
Recommends: polkit
%{?systemd_ordering}
# Exactly one scx-scheds variant can be installed.
Conflicts: scx-scheds
Conflicts: scx-scheds-git
Provides: scx-scheds = %{version}-%{release}
# The schedulers these once separate packages shipped are in this one.
Provides: scx_layered = %{version}-%{release}
Obsoletes: scx_layered < %{version}-%{release}
Provides: scx_rustland = %{version}-%{release}
Obsoletes: scx_rustland < %{version}-%{release}
Provides: scx_rusty = %{version}-%{release}
Obsoletes: scx_rusty < %{version}-%{release}
# Upgrade path: the matching scx-tools variant, up to scx-loader 1.1.3, is
# replaced by this package. scx-tools 1.2.0 and later install alongside it.
Obsoletes: scx-tools-dev-git < 1.1.4

%description
sched_ext is a Linux kernel feature which enables implementing kernel thread schedulers in BPF and dynamically loading them. This repository contains various scheduler implementations and support utilities.

%prep
%autosetup -p1 -n scx-%{commit}

%build
export CARGO_HOME=%{_builddir}/.cargo
# Rust BPF schedulers: bpfel-unknown-none has no linker in its target spec,
# so rustc may fall back to its default linker. Force bpf-linker;
# scx_rustsched_build's inner cargo inherits these.
export CARGO_TARGET_BPFEL_UNKNOWN_NONE_LINKER=bpf-linker
export CARGO_TARGET_BPFEB_UNKNOWN_NONE_LINKER=bpf-linker
cargo fetch --locked

# Toolchain versions, for the build log.
rustc -vV
bpf-linker --version

cargo build \
     --profile=%{mode} \
     --frozen \
     --workspace \
     --exclude scx_characterize \
     --exclude vmlinux_docify \
     --exclude scx_arena_selftests \
     --exclude scx_arena_libarena_selftests

# Without the Rust BPF toolchain (rust-src, bpf-linker, llvm-objcopy,
# llvm-nm) scx_rustsched_build only warns and leaves the BPF objects empty:
# the build succeeds and the Rust BPF schedulers cannot start. Fail here.
if ! find target/%{mode}/build -name 'scheduler-*.bpf.o' | grep -q .; then
    echo "no Rust BPF scheduler objects were built" >&2
    exit 1
fi
empty=$(find target/%{mode}/build -name '*.bpf.o' -type f -empty)
if [ -n "$empty" ]; then
    echo "empty BPF objects, is the Rust BPF toolchain complete?" >&2
    echo "$empty" >&2
    exit 1
fi

%install

# Install all built executables (skip .so and .d files)
find target/%{mode} \
    -maxdepth 1 -type f -executable ! -name '*.so' ! -name 'xtask' \
    -exec install -Dm755 -t %{buildroot}%{_bindir} {} +

# Runtime data via xtask: scx.service, /etc/default/scx,
# /usr/share/scx/catalog.json, the scxcli polkit policy.
# --source-dir keeps cargo out of %%install.
./target/%{mode}/xtask install \
    --source-dir . \
    --destdir %{buildroot} \
    --unitdir %{_unitdir} \
    --polkitdir %{_datadir}/polkit-1/actions

%check
# Every program has to start far enough to print its version. --help is no
# use here: several schedulers print it and exit non-zero.
for program in %{buildroot}%{_bindir}/*; do
    "$program" --version >/dev/null
done

%post
%systemd_post scx.service

%preun
%systemd_preun scx.service

%postun
%systemd_postun_with_restart scx.service

%files
%license LICENSE
%doc README.md

# Binaries
%{_bindir}/*

# systemd service and configuration
%{_unitdir}/scx.service
%config(noreplace) %{_sysconfdir}/default/scx

# Scheduler catalog and the scxcli polkit policy
%dir %{_datadir}/scx
%{_datadir}/scx/catalog.json
%{_datadir}/polkit-1/actions/org.sched_ext.scxcli.policy
