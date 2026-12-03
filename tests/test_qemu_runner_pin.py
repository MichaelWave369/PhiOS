"""Regression guard for the controlled Ubuntu 24.04 VM runner trial."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_both_vm_qualifiers_pin_supported_lts_and_preserve_failure_gates():
    for filename in ("linux-image.yml", "os-release-candidate.yml"):
        script = (ROOT / ".github" / "workflows" / filename).read_text(
            encoding="utf-8"
        )
        assert "    runs-on: ubuntu-24.04\n" in script
        assert "runs-on: ubuntu-latest" not in script
        assert "qemu-system-x86_64 --version" in script
        assert "sha256sum /usr/share/OVMF/OVMF_CODE_4M.fd" in script
        if filename == "linux-image.yml":
            assert "retry_apt 180s install -y qemu-system-x86 ovmf python3-pil" in script
            assert 'sudo timeout --kill-after=10s "$budget" apt-get' in script
            assert "for attempt in 1 2; do" in script
            assert "-o Acquire::http::Timeout=20" in script
            assert "-o Acquire::https::Timeout=20" in script
            assert "-o Acquire::Retries=1" in script
            assert "retry_apt 120s -o APT::Update::Error-Mode=any update" in script
            preflight = script.index("      - name: Prepare bounded QEMU and OVMF host dependencies")
            build = script.index("      - name: Build an unsigned development image")
            boot = script.index("      - name: Qualify the exact ISO")
            assert preflight < build < boot
            setup = script[preflight:build]
            assert "        timeout-minutes: 12\n" in setup
            assert "set -euo pipefail" in setup
            assert "return 1" in setup
            assert "continue-on-error" not in setup
            assert "retry_apt 180s install -y qemu-system-x86 ovmf python3-pil" in setup
        else:
            assert "sudo apt-get install -y qemu-system-x86 ovmf" in script
        assert "          sha256sum /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_VARS_4M.fd\n" in script
        assert "sha256sum /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_VARS_4M.fd python3-venv" not in script
        if filename == "os-release-candidate.yml":
            assert "sudo apt-get install -y qemu-system-x86 ovmf python3-pil python3-venv" in script
        assert "    timeout-minutes: 60\n" in script
        assert "--iso dist/" in script
        assert "--recovery" in script
        assert "      - name: " in script
        assert "if: always()" in script


def test_top_level_release_gate_remains_unconditional():
    script = (
        ROOT / ".github" / "workflows" / "release-qualification.yml"
    ).read_text(encoding="utf-8")
    assert "release-gate:" in script
    assert "if: ${{ always() }}" in script
    assert "python3 scripts/os_ci_gate.py check" in script
