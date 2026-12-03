#!/usr/bin/env bash
# Hosted Ubuntu 24.04 preparation only. No guest tests are bypassed.
set -euo pipefail

packages=(qemu-system-x86 ovmf python3-pil)
case "$#" in
  1) ;;
  *) echo "usage: prepare_qemu_host.sh qa|normal" >&2; exit 2 ;;
esac
case "$1" in
  qa) ;;
  normal) packages+=(python3-venv) ;;
  *) echo "unsupported qualification profile" >&2; exit 2 ;;
esac

# Use a private source list for the required Ubuntu packages, not the runner's
# rotating mirror list or unrelated third-party repositories. Keep APT's normal
# signature and package integrity validation; use the distribution keyring.
work=$(mktemp -d)
chmod 755 "$work"
sources="$work/ubuntu.list"
apt_options=(
  -o "Dir::Etc::sourcelist=$sources"
  -o "Dir::Etc::sourceparts=-"
  -o Acquire::http::Timeout=20
  -o Acquire::https::Timeout=20
  -o Acquire::Retries=1
  -o Acquire::Languages=none
  -o APT::Update::Error-Mode=any
)
# Separate download from installation so retry deadlines do not interrupt dpkg.
# Only the download phase may switch mirrors. Never install a partial set.
for mirror in https://archive.ubuntu.com/ubuntu https://azure.archive.ubuntu.com/ubuntu; do
  printf '%s\n' \
    "deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] $mirror noble main restricted universe multiverse" \
    "deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] $mirror noble-updates main restricted universe multiverse" \
    "deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] $mirror noble-backports main restricted universe multiverse" \
    "deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://security.ubuntu.com/ubuntu noble-security main restricted universe multiverse" \
    > "$sources"
  chmod 644 "$sources"
  echo "Preparing QEMU host packages from $mirror"
  if sudo timeout --kill-after=10s 120s apt-get "${apt_options[@]}" update \
      && sudo timeout --kill-after=10s 360s apt-get "${apt_options[@]}" \
        -y --download-only install "${packages[@]}"; then
    # Local package installation is still bounded by the workflow step and job.
    # Do not fall back or silently download if the install phase fails.
    sudo env DEBIAN_FRONTEND=noninteractive apt-get "${apt_options[@]}" \
      -y --no-download install "${packages[@]}"
    exit 0
  fi
  echo "::warning::QEMU host package download failed for $mirror"
done
echo "::error::Both bounded Ubuntu package download attempts failed"
exit 1
