"""Exercise mirror selection and failure behavior without root or network."""

import os
from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "packaging/linux/tests/prepare_qemu_host.sh"

MOCK_SUDO = r"""#!/usr/bin/env bash
set -eu
source_list=""
for arg in "$@"; do
  case "$arg" in
    Dir::Etc::sourcelist=*) source_list="${arg#*=}" ;;
  esac
done
[[ -n "$source_list" ]]
mirror=$(awk 'NR==1 {print $3}' "$source_list")
printf '%s | %s\n' "$mirror" "$*" >> "$TRACE"
if [[ "$*" == *" --download-only "* ]]; then
  if [[ "$MODE" == all-fail || ( "$MODE" == fallback && "$mirror" == *archive.ubuntu.com/ubuntu && "$mirror" != *azure.* ) ]]; then
    exit 1
  fi
fi
if [[ "$*" == *" --no-download "* && "$MODE" == install-fail ]]; then
  exit 1
fi
exit 0
"""


def _run(tmp_path, mode, profile="qa"):
    bash = shutil.which("bash")
    if bash is None or os.name == "nt":
        pytest.skip("host preparation is a Linux Bash workflow")
    fake = tmp_path / "sudo"
    fake.write_text(MOCK_SUDO, encoding="utf-8")
    fake.chmod(0o755)
    trace = tmp_path / "trace"
    env = dict(os.environ, PATH=str(tmp_path) + os.pathsep + os.environ["PATH"],
               TRACE=str(trace), MODE=mode, TMPDIR=str(tmp_path))
    result = subprocess.run([bash, str(SCRIPT), profile], env=env, capture_output=True,
                            text=True, timeout=20)
    return result, trace.read_text(encoding="utf-8").splitlines() if trace.exists() else []


def test_primary_success_uses_only_local_install(tmp_path):
    result, rows = _run(tmp_path, "success")
    assert result.returncode == 0, result.stderr
    assert len(rows) == 3
    assert all(row.startswith("https://archive.ubuntu.com/ubuntu |") for row in rows)
    assert "120s apt-get" in rows[0] and rows[0].endswith(" update")
    assert "360s apt-get" in rows[1] and "--download-only" in rows[1]
    assert "--no-download" in rows[2]
    assert all("APT::Update::Error-Mode=any" in row for row in rows)
    assert all("python3-venv" not in row for row in rows)


def test_download_failure_switches_mirror_and_preserves_normal_packages(tmp_path):
    result, rows = _run(tmp_path, "fallback", "normal")
    assert result.returncode == 0, result.stderr
    assert len(rows) == 5
    assert all(row.startswith("https://azure.archive.ubuntu.com/ubuntu |") for row in rows[2:])
    assert "python3-venv" in rows[3] and "python3-venv" in rows[4]
    assert sum("--no-download" in row for row in rows) == 1


def test_all_downloads_failed_never_installs(tmp_path):
    result, rows = _run(tmp_path, "all-fail")
    assert result.returncode != 0
    assert len(rows) == 4
    assert all("--no-download" not in row for row in rows)


def test_install_failure_does_not_retry_dpkg(tmp_path):
    result, rows = _run(tmp_path, "install-fail")
    assert result.returncode != 0
    assert len(rows) == 3
    assert "--no-download" in rows[-1]


def test_unknown_profile_never_calls_apt(tmp_path):
    result, rows = _run(tmp_path, "unknown", "unknown")
    assert result.returncode != 0
    assert rows == []
