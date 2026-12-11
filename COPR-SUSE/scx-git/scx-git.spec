%define _disable_source_fetch 0
%define _lto_cflags %{nil}
%define libbpf_min_ver 1.4
# clang: >= 18, and >= 22 for the cid-form schedulers, which this build
# includes. scx_cargo refuses to build them with an older one.
%define llvm_min_ver 22
%global _default_patch_fuzz 2
%global commitdate 20261211
%global commit 9bf450e7af7a24994a9fcf966c92522263c64f6a
%global revision 2
%global shortcommit %(c=%{commit}; echo ${c:0:7})
# Available profiles: “release”, “release-tiny”, “release-fast“, "release-dist"
# See: https://github.com/sched-ext/scx/blob/main/Cargo.toml
%global mode release-dist

Name:           scx-git
Version:        1.1.5.%{commitdate}.%{revision}.git.%{shortcommit}
Release:        1
Summary:        Sched_ext CPU schedulers
License:        GPL-2.0-only
URL:            https://github.com/sched-ext/scx
Source0:        %{URL}/archive/%{commit}/scx-%{commit}.tar.gz

# Not in openSUSE; built in this COPR project (needed for Rust BPF schedulers)
BuildRequires:  bpf-linker
BuildRequires:  bpftool >= 7.5.0
BuildRequires:  clang >= %{llvm_min_ver}
BuildRequires:  libbpf-devel >= %{libbpf_min_ver}
BuildRequires:  lld
BuildRequires:  llvm >= %{llvm_min_ver}
BuildRequires:  pkgconfig
# The workspace's rust-version (MSRV).
BuildRequires:  rust+cargo >= 1.91
BuildRequires:  rust-src
BuildRequires:  zstd
BuildRequires:  pkgconfig(libbpf) >= %{libbpf_min_ver}
BuildRequires:  pkgconfig(systemd)
BuildRequires:  systemd-rpm-macros
BuildRequires: pkg-config
Recommends: polkit
%{?systemd_ordering}
# Exactly one scx variant can be installed.
Conflicts: scx
Conflicts: scx-dev-git
Provides: scx = %{version}-%{release}
# Upgrade path: the matching scx-tools variant, up to scx-loader 1.1.3, is
# replaced by this package. scx-tools 1.2.0 and later install alongside it.
Obsoletes: scx-tools-git < 1.1.4

%description
sched_ext is a Linux kernel feature which enables implementing kernel thread schedulers in BPF and dynamically loading them. This package contains various scheduler implementations and support utilities.

%prep
%autosetup -p1 -n scx-%{commit}

%build
export CARGO_HOME=%{_builddir}/.cargo
# Rust BPF schedulers: bpfel-unknown-none has no linker in its target spec,
# so openSUSE's rustc falls back to its default linker (clang). Force
# bpf-linker; scx_rustsched_build's inner cargo inherits these.
export CARGO_TARGET_BPFEL_UNKNOWN_NONE_LINKER=bpf-linker
export CARGO_TARGET_BPFEB_UNKNOWN_NONE_LINKER=bpf-linker
cargo fetch --locked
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

%pre
%service_add_pre scx.service

%post
%service_add_post scx.service

%preun
%service_del_preun scx.service

%postun
%service_del_postun scx.service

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
