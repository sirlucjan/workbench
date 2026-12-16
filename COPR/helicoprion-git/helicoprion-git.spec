%global _default_patch_fuzz 2
%global commitdate 202612116
%global commit 8a09ac6a3a42958dd84e198f3448caee0183d3cb
%global revision 1
%global shortcommit %(c=%{commit}; echo ${c:0:7})

%define _disable_source_fetch 0

Name:           helicoprion-git
Version:        0.8.2.%{commitdate}.%{revision}.git.%{shortcommit}
Release:        2%{?dist}
Summary:        Scheduler-focused CPU benchmark for EEVDF and sched-ext

License:        MIT OR Apache-2.0
URL:            https://github.com/Seafoam-Labs/helicoprion
Source0:        %{URL}/archive/%{commit}/helicoprion-%{commit}.tar.gz

# The workspace's rust-version (MSRV).
BuildRequires:  cargo >= 1.91
BuildRequires:  rust >= 1.91
# The text on the result card (compare --png, card.png of matrix) is
# written in a font of the machine. Without one the card is refused with
# a message and everything else works.
Recommends: dejavu-sans-fonts
# Exactly one helicoprion variant can be installed.
Conflicts: helicoprion
Provides: helicoprion = %{version}-%{release}

%description
Scheduler-focused CPU benchmark: detects whether EEVDF or a sched-ext
scheduler is running, runs wake-up latency workloads and charts the
difference between schedulers in a self-contained HTML report.

%prep
%autosetup -p1 -n helicoprion-%{commit}

%build
export CARGO_HOME=%{_builddir}/.cargo
cargo fetch --locked

# Toolchain version, for the build log.
rustc -vV

cargo build --release --frozen -p helicoprion

%install
install -Dm755 target/release/helicoprion %{buildroot}%{_bindir}/helicoprion

%check
# The program has to start far enough to print its version.
%{buildroot}%{_bindir}/helicoprion --version >/dev/null

%files
%license LICENSE-MIT LICENSE-APACHE
# README.md and METHODOLOGY.md.
%doc *.md
%{_bindir}/helicoprion
