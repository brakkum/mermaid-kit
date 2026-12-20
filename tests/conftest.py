import stat
import sys
from pathlib import Path

import pytest

FAKE = Path(__file__).with_name("fake_mmdc.py")


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    """Keep every test away from a real `mermaid-kit setup` install."""
    home = tmp_path / "kit-home"
    monkeypatch.setenv("MERMAID_KIT_HOME", str(home))
    return home


@pytest.fixture
def fake_mmdc(monkeypatch):
    """Point the kit at the stand-in renderer."""
    FAKE.chmod(FAKE.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("MMDC", str(FAKE))
    return FAKE


def _script(path: Path, body: str) -> Path:
    path.write_text("#!/bin/bash\n" + body)
    path.chmod(0o755)
    return path


@pytest.fixture
def toolchain(tmp_path, monkeypatch):
    """Fake nvm, node and npm. `node --version` prints $FAKE_NODE_VERSION, or fails like
    a missing shared library if $FAKE_NODE_BROKEN is set; `npm ci` installs fake_mmdc.py
    as node_modules/.bin/mmdc, or fails if $FAKE_NPM_FAIL is set.
    PATH and NVM_DIR start empty; tests opt in with use_nvm() or node_on_path()."""
    bin_dir = tmp_path / "node-bin"
    bin_dir.mkdir()
    node = _script(bin_dir / "node", f"""
if [ -n "$FAKE_NODE_BROKEN" ]; then
  echo "node: error while loading shared libraries: libatomic.so.1: cannot open shared object file" >&2; exit 127
fi
if [ "$1" = "--version" ]; then echo "${{FAKE_NODE_VERSION:-v26.3.0}}"; exit 0; fi
exec "{sys.executable}" "$@"
""")
    _script(bin_dir / "npm", f"""
[ "$1" = "ci" ] || exit 2
[ -n "$FAKE_NPM_FAIL" ] && {{ echo "npm ERR! network unreachable" >&2; exit 1; }}
[ "$(command -v node)" = "{node}" ] || {{ echo "npm ran with the wrong node: $(command -v node)" >&2; exit 3; }}
mkdir -p node_modules/.bin && cp "{FAKE}" node_modules/.bin/mmdc && chmod +x node_modules/.bin/mmdc
""")
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    monkeypatch.setenv("NVM_DIR", str(tmp_path / "no-nvm"))
    monkeypatch.delenv("MMDC", raising=False)

    class Toolchain:
        pass

    tc = Toolchain()
    tc.node = node

    def use_nvm(fail: bool = False):
        nvm_dir = tmp_path / "nvm"
        nvm_dir.mkdir(exist_ok=True)
        (nvm_dir / "nvm.sh").write_text(f"""
nvm() {{
  case "$1" in
    install) {"echo 'N/A: version not found' >&2; return 3" if fail else 'echo "Now using node $2" >&2'} ;;
    which) echo "{node}" ;;
  esac
}}
""")
        monkeypatch.setenv("NVM_DIR", str(nvm_dir))

    def node_on_path(version: str = "v26.3.0"):
        monkeypatch.setenv("FAKE_NODE_VERSION", version)
        monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")

    tc.use_nvm, tc.node_on_path = use_nvm, node_on_path
    return tc
