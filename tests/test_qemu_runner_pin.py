"""Regression guard for the controlled Ubuntu 24.04 VM runner trial."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_both_vm_qualifiers_pin_supported_lts_and_preserve_failure_gates():
    for filename, profile, build_name, boot_name in (
        ("linux-image.yml", "qa", "Build an unsigned development image",
         "Qualify the exact ISO"),
        ("os-release-candidate.yml", "normal", "Build the exact source",
         "Validate SBOM and qualify this unmodified ISO"),
    ):
        script = (ROOT / ".github" / "workflows" / filename).read_text(encoding="utf-8")
        assert "    runs-on: ubuntu-24.04\n" in script
        assert "runs-on: ubuntu-latest" not in script
        assert "qemu-system-x86_64 --version" in script
        assert "          sha256sum /usr/share/OVMF/OVMF_CODE_4M.fd /usr/share/OVMF/OVMF_VARS_4M.fd\n" in script
        preflight = script.index("      - name: Prepare bounded QEMU and OVMF host dependencies")
        build = script.index("      - name: " + build_name)
        boot = script.index("      - name: " + boot_name)
        assert preflight < build < boot
        setup = script[preflight:build]
        assert "        timeout-minutes: 22\n" in setup
        assert f"run: bash packaging/linux/tests/prepare_qemu_host.sh {profile}" in setup
        assert "continue-on-error" not in setup
        assert "sudo apt-get" not in script
        assert "    timeout-minutes: 60\n" in script
        assert "--iso dist/" in script
        assert "--recovery" in script
        assert "if: always()" in script
        if profile == "qa":
            assert "--signed-update" in script
        else:
            assert "--fixture-free --recovery --thinktank-held-probe" in script
            assert "python3 -m venv" in script


def test_top_level_release_gate_remains_unconditional():
    script = (
        ROOT / ".github" / "workflows" / "release-qualification.yml"
    ).read_text(encoding="utf-8")
    assert "release-gate:" in script
    assert "if: ${{ always() }}" in script
    assert "python3 scripts/os_ci_gate.py check" in script
