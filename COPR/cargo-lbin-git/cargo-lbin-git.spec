%global _default_patch_fuzz 2
%global commitdate 20261216
%global commit 8a30bafd21c3d9a47885c0b13d41e1202c95bc38
%global revision 1
%global shortcommit %(c=%{commit}; echo ${c:0:7})

%define _disable_source_fetch 0

Name:           cargo-lbin-git
Version:        0.20.0.%{commitdate}.%{revision}.git.%{shortcommit}
Release:        2%{?dist}
Summary:        Cargo-powered application manager for crates.io command-line binaries

License:        MIT OR Apache-2.0
URL:            https://github.com/sirlucjan/cargo-lbin
Source0:        %{URL}/archive/%{commit}/cargo-lbin-%{commit}.tar.gz

# The package's rust-version (MSRV).
BuildRequires:  cargo >= 1.91
BuildRequires:  rust >= 1.91
# Every build it manages is run by the cargo of the machine.
Requires:  cargo >= 1.91
Requires:  rust >= 1.91
# Exactly one cargo-lbin variant can be installed.
Conflicts: cargo-lbin
Provides: cargo-lbin = %{version}-%{release}

%description
Cargo-powered application manager for crates.io command-line binaries

%prep
%autosetup -p1 -n cargo-lbin-%{commit}

%build
export CARGO_HOME=%{_builddir}/.cargo
cargo fetch --locked

# Toolchain version, for the build log.
rustc -vV

cargo build --release --frozen

%install
install -Dm755 target/release/cargo-lbin %{buildroot}%{_bindir}/cargo-lbin

%check
# The program has to start far enough to print its version.
%{buildroot}%{_bindir}/cargo-lbin --version >/dev/null

%files
%license LICENSE-MIT LICENSE-APACHE
%doc README.md
%{_bindir}/cargo-lbin
