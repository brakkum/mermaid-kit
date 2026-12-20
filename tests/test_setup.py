"""`mermaid-kit setup`: Node from nvm, else node on PATH, then the pinned mermaid CLI."""
import json
from pathlib import Path

import pytest

from mermaid_kit import Flowchart, mmdc
from mermaid_kit.__main__ import main
from mermaid_kit.node import SetupError, bundled, required_node, setup

REPO = Path(__file__).parents[1]


def test_bundled_files_pin_node_26_and_mermaid_cli_12_2_0():
    pkg = json.loads((bundled() / "package.json").read_text())
    assert pkg["dependencies"] == {"@mermaid-js/mermaid-cli": "12.2.0"}
    assert required_node() == 26
    assert (REPO / ".nvmrc").read_text().strip() == "26"
    assert (bundled() / "package-lock.json").exists()
    assert "allow-scripts=puppeteer" in (bundled() / ".npmrc").read_text()


def test_setup_uses_nvm(toolchain, isolated_home):
    toolchain.use_nvm()
    command = setup(say=lambda _: None)
    assert command == [str(toolchain.node), str(isolated_home / "node_modules" / ".bin" / "mmdc")]
    record = json.loads((isolated_home / "install.json").read_text())
    assert record["node"] == str(toolchain.node)
    assert record["mermaid_cli"] == "12.2.0"


def test_render_uses_the_setup_install_without_mmdc_on_path(toolchain, tmp_path):
    toolchain.use_nvm()
    setup(say=lambda _: None)
    assert mmdc()[0] == str(toolchain.node)  # runs mmdc with the recorded node
    d = Flowchart()
    d.node("a").to(d.node("b"))
    assert d.save(tmp_path / "d.svg").read_bytes().startswith(b"<svg")


def test_setup_without_nvm_uses_node_on_path(toolchain):
    toolchain.node_on_path("v26.14.0")
    assert setup(say=lambda _: None)[0] == str(toolchain.node)


def test_setup_rejects_outdated_node(toolchain):
    toolchain.node_on_path("v20.11.1")
    with pytest.raises(SetupError, match=r"Node 26 is required.*v20\.11\.1.*nvm"):
        setup(say=lambda _: None)


def test_setup_rejects_node_that_does_not_run(toolchain):
    toolchain.node_on_path("not a version")
    with pytest.raises(SetupError, match="Node 26 is required"):
        setup(say=lambda _: None)


def test_setup_without_nvm_or_node_says_what_to_install(toolchain):
    with pytest.raises(SetupError, match=r"no Node found.*https://github.com/nvm-sh/nvm.*Node 26"):
        setup(say=lambda _: None)


def test_setup_reports_nvm_failure(toolchain):
    toolchain.use_nvm(fail=True)
    with pytest.raises(SetupError, match="nvm could not install Node 26.*version not found"):
        setup(say=lambda _: None)


def test_setup_reports_npm_failure(toolchain, monkeypatch):
    toolchain.use_nvm()
    monkeypatch.setenv("FAKE_NPM_FAIL", "1")
    with pytest.raises(SetupError, match="npm ci failed.*network unreachable"):
        setup(say=lambda _: None)


def test_cli_setup_exit_codes(toolchain, capsys):
    assert main(["setup"]) == 1
    assert "no Node found" in capsys.readouterr().err
    toolchain.use_nvm()
    assert main(["setup"]) == 0
    assert "mermaid CLI 12.2.0 ready" in capsys.readouterr().out


def test_mmdc_prefers_env_then_setup_then_path(toolchain, tmp_path, monkeypatch):
    on_path = tmp_path / "pathbin" / "mmdc"
    on_path.parent.mkdir()
    on_path.write_text("#!/bin/sh\n")
    on_path.chmod(0o755)
    monkeypatch.setenv("PATH", f"{on_path.parent}:/usr/bin:/bin")
    assert mmdc() == [str(on_path)]  # nothing installed yet
    toolchain.use_nvm()
    setup(say=lambda _: None)
    assert mmdc()[0] == str(toolchain.node)  # the pinned install wins over PATH
    monkeypatch.setenv("MMDC", "/opt/x/mmdc")
    assert mmdc() == ["/opt/x/mmdc"]  # an explicit MMDC wins over both
