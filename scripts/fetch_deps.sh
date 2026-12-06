#!/usr/bin/env bash
# Download the third-party code used by the parameter scripts into deps/.
#
#   bash fetch_deps.sh           download what is missing
#   bash fetch_deps.sh --force   download everything again
#
# deps/lwe-estimator   The lattice estimator of Albrecht, Player and Scott, in the
#                      2022 version used for the paper (bitbucket.org/malb/lwe-estimator,
#                      commit c50ab18d53ae). Required by leopard_params.py.
# deps/lbzkp           The parameter scripts of [LNP22] (github.com/khanhcrypto/LBZKP,
#                      commit f46c2bd). extras/lnp22_proof_size.py is adapted from its
#                      proving_mlwe_sample.sage. Only needed as a reference.
#
# Each download is pinned to a commit, and the file that the scripts rely on is
# checked against the SHA-256 of the copy used for the paper.

set -euo pipefail

cd "$(dirname "$0")"
DEPS_DIR=deps
FORCE=0
if [[ "${1:-}" == "--force" ]]; then
  FORCE=1
elif [[ $# -gt 0 ]]; then
  echo "usage: $0 [--force]" >&2
  exit 2
fi

TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | cut -d ' ' -f 1
  else
    shasum -a 256 "$1" | cut -d ' ' -f 1
  fi
}

# fetch NAME URL FILE SHA256
#   Unpack the tarball at URL into deps/NAME and check the SHA-256 of FILE in it.
fetch() {
  local name=$1 url=$2 file=$3 expected=$4
  local target="$DEPS_DIR/$name"

  if [[ $FORCE -eq 0 && -f "$target/$file" ]]; then
    if [[ "$(sha256 "$target/$file")" == "$expected" ]]; then
      echo "$name: already present"
      return
    fi
    echo "$name: $target/$file differs from the pinned version, downloading again"
  fi

  echo "$name: downloading $url"
  local work="$TMP_DIR/$name"
  mkdir -p "$work/src"
  curl --fail --silent --show-error --location "$url" --output "$work/archive.tar.gz"
  tar -xzf "$work/archive.tar.gz" -C "$work/src" --strip-components 1

  local actual
  actual=$(sha256 "$work/src/$file")
  if [[ "$actual" != "$expected" ]]; then
    echo "$name: checksum mismatch for $file" >&2
    echo "  expected $expected" >&2
    echo "  got      $actual" >&2
    exit 1
  fi

  mkdir -p "$DEPS_DIR"
  rm -rf "$target"
  mv "$work/src" "$target"
  echo "$name: OK"
}

fetch lwe-estimator \
  https://bitbucket.org/malb/lwe-estimator/get/c50ab18d53ae05321f61f701eb809b1bc675c816.tar.gz \
  estimator.py \
  fcb4846093f1a2117ac8703b757b47c1121227cfa223199da2b10045044d6568

fetch lbzkp \
  https://github.com/khanhcrypto/LBZKP/archive/f46c2bdff729a858a24898e8c4b7540812a58a8b.tar.gz \
  proving_mlwe_sample.sage \
  3e2f792ba920fd58bbd79cec4e9e2e5f71f45fc9c564c863610962d14648a706
