"""Runs a command that sees only what it needs of the machine: bwrap on Linux, sandbox-exec on macOS.

The harness under test may come from anyone, and the agent runs its hooks and its commands. So everything personal is out of
reach, and each caller opens the few folders that its own command needs.
"""

import atexit
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

MACOS = sys.platform == "darwin"
# Where the files of people are, with the sockets of their session, such as those of Docker or of the keys of SSH.
PERSONAL_PLACES = ("/Users", "/Volumes") if MACOS else (
    "/home", "/root", "/tmp", "/var/tmp", "/run", "/mnt", "/media")
# Folders of the system below them, without which nothing works: the names of the network, and NixOS.
SYSTEM = ("/run/systemd/resolve", "/run/current-system", "/run/wrappers", "/run/opengl-driver")
# Files that the variables of the user name, and that a proxy or a company needs.
CERTIFICATES = ("SSL_CERT_FILE", "SSL_CERT_DIR", "NODE_EXTRA_CA_CERTS", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE", "GIT_SSL_CAINFO")
# On macOS, a file that exists and cannot be read stops git. A cache that cannot be written stops a compiler.
MACOS_READ = (".gitconfig", ".config/git", "Library/Preferences/com.apple.security.plist")
MACOS_WRITE = ("Library/Caches/ccache", ".ccache", "Library/Caches/go-build", "Library/Caches/pip", ".cache/pip")
MACOS_TEMPORARY = ("/private/tmp", "/private/var/tmp", "/private/var/folders", "/dev")
# Secrets that some tools keep next to their programs.
SECRETS = ("credentials", "credentials.toml", "credentials.json")
SECRET_NAME = re.compile(r"TOKEN|SECRET|PASSW|CREDENTIAL|API_?KEY|ACCESS_?KEY|PRIVATE_?KEY|AUTH_SOCK|_AUTH$|_PAT$|_DSN$|DATABASE_URL", re.I)


def enclose(wrap, command, **opened):
    """Adds the protection to a command, with what it needs. See Sandbox.__call__."""
    return wrap(command, **opened) if isinstance(wrap, Sandbox) else wrap(command)


def variables(wrap, values, needed=()):
    """Without the secrets of the user, except those whose name starts with one of `needed`."""
    if not (isinstance(wrap, Sandbox) and wrap.isolated):
        return dict(values)
    return {name: value for name, value in values.items()
            if not SECRET_NAME.search(name) or name.startswith(tuple(needed) or ("\0",))}


class Sandbox:
    """The protection of one campaign. `hidden` is never visible, whatever a caller opens.

    Without `isolated`, only `hidden` is out of reach: the rest of the machine stays as it is.
    """

    def __init__(self, hidden, isolated=True):
        self.hidden, self.isolated = [Path(path) for path in hidden], isolated
        self.places = _places()
        self.programs = programs(os.environ.get("PATH", ""), self.places, self.hidden) if isolated else []
        self.copies = None

    def __call__(self, command, read=(), write=(), blank=(), copies=(), network=True):
        """`read` and `write` are opened. In them, `blank` is empty, and what is written there is lost.

        `copies` are files that the command can change without changing those of the user.
        """
        if not self.isolated:
            return [*(_macos_clone(self.hidden) if MACOS else _linux_clone(self.hidden)), *command]
        read = [*self.programs, *_certificates(), *(Path(path) for path in read)]
        write, blank, copies = ([Path(path) for path in paths if os.path.lexists(path)] for paths in (write, blank, copies))
        make = self._macos if MACOS else self._linux
        return [*make([path for path in read if path.exists()], write, blank, copies, network), *command]

    def _linux(self, read, write, blank, copies, network):
        found = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--unshare-pid", "--unshare-ipc"]
        if not network:
            found += ["--unshare-net"]
        for place in self.places:
            found += ["--tmpfs", str(place)]
        temporary = Path(tempfile.gettempdir()).resolve()
        if self._covered(temporary):
            found += ["--dir", str(temporary)]  # empty, but there: the variable TMPDIR names it
        read = [*read, *(Path(path) for path in SYSTEM if os.path.isdir(path)), Path("/etc/resolv.conf").resolve()]
        read = [path for path in read if path.exists() and self._covered(path)]
        # From the outside to the inside: a folder must not cover one that was opened below it.
        opened = [(path, "--ro-bind") for path in read] + [(path, "--bind") for path in write]
        for path, how in sorted(dict(opened).items(), key=lambda item: len(item[0].parts)):
            found += [how, str(path), str(path)]
        for path in blank:
            found += ["--tmpfs", str(path)] if path.is_dir() else ["--ro-bind", "/dev/null", str(path)]
        for path in copies:
            found += ["--bind", str(self._copy(path)), str(path)]
        seen = [*read, *write]
        for path in [*self.hidden, *_secrets(self.programs)]:
            # An empty folder in its place, unless nothing shows that it exists.
            if not self._covered(path) or any(path.is_relative_to(item) for item in seen):
                found += _empty(path)
        return [*found, "--die-with-parent"]

    def _covered(self, path):
        return any(path.is_relative_to(place) for place in self.places)

    def _copy(self, path):
        if self.copies is None:
            self.copies = tempfile.mkdtemp()
            atexit.register(shutil.rmtree, self.copies, ignore_errors=True)
        number, copy = tempfile.mkstemp(dir=self.copies)
        os.close(number)
        shutil.copyfile(path, copy)
        return copy

    def _macos(self, read, write, blank, copies, network):
        home = Path.home().resolve()
        read = [*read, *(home / name for name in MACOS_READ)]
        write = [*write, *copies, *(home / name for name in MACOS_WRITE), *map(Path, MACOS_TEMPORARY)]
        rules = [
            "(version 1)", "(allow default)",
            # `stat` still works: a program checks each folder on the way to its own.
            _rule("deny file-read-data", self.places), "(deny file-write*)",
            _rule("allow file-read-data", [*read, *write]), _rule("allow file-write*", write),
            _rule("deny file-read-data file-write*", blank), _rule("deny file-read-data file-write*", _secrets(self.programs)),
            # The programs that would open a file outside of the protection.
            "(deny appleevent-send)", "(deny lsopen)",
        ]
        if not network:
            # Each direction apart: a call to another machine also has a local address, which `network*` would accept.
            rules += ["(deny network*)", '(allow network-bind network-inbound (local ip "localhost:*"))',
                      '(allow network-outbound (remote ip "localhost:*"))',
                      "(allow network-bind network-inbound (local unix-socket))", "(allow network-outbound (remote unix-socket))"]
        # After the network, because the last rule wins: Docker can reach every file.
        rules += [_rule("deny network-outbound", [
            home / ".docker", home / ".orbstack", home / ".colima", Path("/private/var/run/docker.sock")])]
        # Claude Code writes a file next to its own, then gives it the name of the first one.
        rules += [f'(allow file-read-data file-write* (regex #"^{re.escape(str(path))}"))' for path in copies]
        # Both names: a rule on `file-read-data` wins over one on `file-read*`, wherever it is.
        rules += [_rule("deny file-read-data file-read* file-write*", self.hidden)]
        return ["sandbox-exec", "-p", "".join(rules)]


def _rule(effect, paths):
    texts = {str(path.resolve()).replace("\\", "\\\\").replace('"', '\\"') for path in paths}
    places = " ".join(f'(subpath "{text}")' for text in sorted(texts))
    return f"({effect} {places})" if texts else ""


def _macos_clone(hidden):
    return ["sandbox-exec", "-p", "(version 1)(allow default)" + "".join(
        _rule("deny file-read* file-write*", [path]) for path in hidden)]


def _linux_clone(hidden):
    return ["bwrap", "--dev-bind", "/", "/", *(word for path in hidden for word in _empty(path)), "--die-with-parent"]


def _empty(path):
    if path.is_dir():
        return ["--tmpfs", str(path), "--remount-ro", str(path)]
    return ["--ro-bind", "/dev/null", str(path)]


def _places():
    found = []
    for place in sorted({Path(place) for place in PERSONAL_PLACES} | {Path.home().resolve(), Path(tempfile.gettempdir()).resolve()}):
        if MACOS and place == Path(tempfile.gettempdir()).resolve():
            continue  # it stays open: many programs of macOS need it
        if place.is_dir() and not place.is_symlink() and not any(place.is_relative_to(known) for known in found):
            found.append(place)
    return found


def _certificates():
    return [Path(value) for name in CERTIFICATES if (value := os.environ.get(name))]


def _secrets(folders):
    return [folder / name for folder in folders for name in SECRETS if (folder / name).is_file()]


def programs(search, places, hidden):
    """The folders of the programs that the user installed in a personal place, from their PATH.

    A program often needs what is next to its folder, such as ~/.nvm/versions/node/v22/lib, and may be a link to another place.
    """
    home = Path.home().resolve()
    # These hold much more than programs.
    shared = {home, home / ".local", home / ".config", home / "Library", *places}

    def root(folder):
        parent = folder.parent
        wide = parent in shared or any(path.is_relative_to(parent) for path in (home, Path(tempfile.gettempdir()).resolve(), *hidden))
        return folder if wide or folder.name not in ("bin", "sbin", "shims") else parent

    def personal(path):
        return any(path.is_relative_to(place) for place in places) and not any(path.is_relative_to(item) for item in hidden)

    found, to_visit = [], []
    for text in search.split(os.pathsep):
        folder = Path(text)
        if folder.is_absolute() and folder.is_dir() and personal(folder.resolve()):
            to_visit += [folder, folder.resolve()]
            if (home / ".rustup").is_dir() and folder.resolve() == home / ".cargo/bin":
                to_visit.append(home / ".rustup")
            if folder.resolve() == home / ".local/bin" and (home / ".local/lib").is_dir():
                to_visit.append(home / ".local/lib")
    while to_visit:
        folder = root(to_visit.pop())
        if any(folder.is_relative_to(known) for known in found):
            continue
        found.append(folder)
        # The programs themselves, or the Python of an environment, can be links.
        for place in {folder, folder / "bin"}:
            if place.is_dir():
                for item in place.iterdir():
                    if item.is_symlink() and (target := item.resolve()).is_file() and personal(target):
                        to_visit.append(target.parent)
    return found
