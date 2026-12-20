"""`mermaid-kit setup`: install the Node toolchain that image output needs.

Node comes from nvm if it is installed (`nvm install <major>`), else from `node` on
PATH if that is the required major version. The pinned mermaid CLI is then
installed with `npm ci` from the package.json and package-lock.json bundled in
npm/, into a per-user directory, and the exact node and mmdc paths are recorded
so renders work even in shells where nvm isn't loaded."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Callable

NVM_URL = "https://github.com/nvm-sh/nvm"
README_LINUX = "https://github.com/brakkum/mermaid-kit#linux"


class SetupError(RuntimeError):
    """Setup can't continue; the message says what to install or fix."""


def bundled() -> Path:
    """The directory holding the pinned package.json, package-lock.json and .npmrc."""
    return Path(__file__).with_name("npm")


def _package() -> dict:
    return json.loads((bundled() / "package.json").read_text())


def required_node() -> int:
    """The Node major version the bundled package.json requires (engines, e.g. "26.x")."""
    return int(re.match(r"\d+", _package()["engines"]["node"]).group())


def required_cli() -> str:
    return _package()["dependencies"]["@mermaid-js/mermaid-cli"]


def home() -> Path:
    """Where setup installs: $MERMAID_KIT_HOME, else $XDG_DATA_HOME/mermaid-kit, else ~/.local/share/mermaid-kit."""
    if os.environ.get("MERMAID_KIT_HOME"):
        return Path(os.environ["MERMAID_KIT_HOME"])
    data = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(data) / "mermaid-kit"


def installed() -> list[str] | None:
    """The [node, mmdc] command recorded by setup, if it is still there."""
    record = home() / "install.json"
    if not record.exists():
        return None
    paths = json.loads(record.read_text())
    command = [paths["node"], paths["mmdc"]]
    return command if all(Path(p).exists() for p in command) else None


def _install_help(major: int) -> str:
    return (f"Install nvm ({NVM_URL}) and rerun `mermaid-kit setup`, which then installs Node {major} itself. "
            f"Or install Node {major} yourself and make sure `node` on PATH is that version.")


def _version(node: str) -> str:
    try:
        done = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=30)
    except OSError as e:
        return f"unusable ({e})"
    if done.returncode == 0:
        return done.stdout.strip()
    reason = (done.stderr.strip().splitlines() or [""])[-1]
    return f"unusable (exit {done.returncode}{': ' + reason if reason else ''})"


def find_node(major: int, say: Callable[[str], None]) -> str:
    """The path of a Node `major` binary: from nvm if available, else node on PATH."""
    nvm_sh = Path(os.environ.get("NVM_DIR") or Path.home() / ".nvm") / "nvm.sh"
    if nvm_sh.exists():
        say(f"nvm found: installing Node {major} if it isn't already")
        script = f'. "$0" >/dev/null 2>&1; nvm install {major} >&2 && nvm which {major}'
        done = subprocess.run(["bash", "-c", script, str(nvm_sh)], capture_output=True, text=True)
        lines = done.stdout.strip().splitlines()
        if done.returncode == 0 and lines and Path(lines[-1]).exists():
            return lines[-1]
        raise SetupError(f"nvm could not install Node {major}: {done.stderr.strip()[-500:]}")
    say("nvm not found: trying node on PATH")
    node = shutil.which("node")
    if not node:
        raise SetupError(f"no Node found: nvm isn't installed and there is no node on PATH. {_install_help(major)}")
    version = _version(node)
    if not re.fullmatch(rf"v{major}\.\d+\.\d+", version):
        raise SetupError(f"Node {major} is required, but {node} is {version}. {_install_help(major)}")
    return node


def _test_render(command: list[str], env: dict[str, str]) -> None:
    """Draw one small diagram. `mmdc --version` doesn't start the browser, so only a
    render shows that Puppeteer's browser was downloaded and has the libraries it needs."""
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp, "test.mmd"), Path(tmp, "test.svg")
        src.write_text("flowchart LR\n  a --> b\n")
        done = subprocess.run([*command, "-q", "-i", str(src), "-o", str(out)],
                              capture_output=True, text=True, env=env, timeout=180)
        if done.returncode or not out.exists():
            lines = [line for line in (done.stderr or done.stdout).strip().splitlines()
                     if not line.lstrip().startswith("at ")]
            raise SetupError(f"the mermaid CLI is installed but can't render: {' '.join(lines)[-800:]} "
                             f"On Linux, see the README ({README_LINUX}).")


def setup(say: Callable[[str], None] = print) -> list[str]:
    """Install the pinned mermaid CLI and return the [node, mmdc] command that runs it."""
    major, cli = required_node(), required_cli()
    node = find_node(major, say)
    version = _version(node)
    if version.startswith("unusable"):
        raise SetupError(f"Node at {node} won't start: {version}. On Linux this is usually a missing "
                         f"system library; see Linux in the README ({README_LINUX}).")
    say(f"using Node {version} at {node}")
    npm = Path(node).with_name("npm")
    if not npm.exists():
        raise SetupError(f"no npm next to {node}. {_install_help(major)}")
    target = home()
    target.mkdir(parents=True, exist_ok=True)
    for name in ("package.json", "package-lock.json", ".npmrc"):
        shutil.copyfile(bundled() / name, target / name)
    say(f"installing mermaid CLI {cli} into {target}")
    env = {**os.environ, "PATH": f"{Path(node).parent}{os.pathsep}{os.environ.get('PATH', '')}"}
    done = subprocess.run([str(npm), "ci", "--no-audit", "--no-fund"], cwd=target, env=env,
                          capture_output=True, text=True)
    if done.returncode:
        raise SetupError(f"npm ci failed: {(done.stderr or done.stdout).strip()[-800:]}")
    command = [node, str(target / "node_modules" / ".bin" / "mmdc")]
    check = subprocess.run([*command, "--version"], capture_output=True, text=True, env=env)
    if check.returncode or check.stdout.strip() != cli:
        raise SetupError(f"mermaid CLI {cli} did not run after install: {(check.stderr or check.stdout).strip()[-500:]}")
    _test_render(command, env)
    (target / "install.json").write_text(json.dumps(
        {"node": node, "mmdc": command[1], "node_version": _version(node), "mermaid_cli": cli}, indent=2) + "\n")
    return command
