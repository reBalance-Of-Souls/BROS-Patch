"""The update before every launch, in a window -- and no console (V1.5 delivery B.3; pass rn, 2026-11-02; the
installer's kind of window, session cu, 2026-11-28).

WHY
---
Every launcher script updates its checkout before it installs anything (its pulling_from_git()). Until now that ran
with git's output captured: the main launcher printed "Checking for updates, please wait" into a console and showed
nothing else until git was done -- for a large update, minutes of a console window with one line in it -- and the
five Quick Launch scripts did the same in their own consoles. Berg (V1.5 answer 8, 2026-11-01): an update window with
the MB, like the public beta's. The plan he approved (V15_PLAN.md §1 item 8, §4 B): the phase, "x of y MB" and a bar;
no console; nothing at all when there is nothing new; developers keep today's pull rules.

WHAT pull() DOES -- a drop-in for pulling_from_git(): the same git steps in the same order, the same result, the same
exceptions
--------------------------------------------------------------------------------------------------------------------
  Without a DevToken (BalanceLeadTools/DevToken.txt) -- a player's checkout, which must equal origin/main:
      git config core.longpaths true
      git remote add origin <the public patch>        NEW 2026-11-28: only when the checkout has no origin
      git ls-remote origin refs/heads/main            NEW: asks the remote first
      git fetch --filter=blob:none origin             only when the remote has a commit origin/main lacks; NEW
                                                      2026-11-28: the history only, the files come in the next step
      the files from the newest GitHub release        NEW 2026-11-28: the files origin/main needs that this clone
                                                      lacks, from the release's download network (THE FILES, FROM
                                                      A RELEASE below)
      git fetch origin --stdin, in batches            NEW 2026-11-28: whatever the release did not have (THE FILES,
                                                      IN BATCHES below)
      git lfs fetch origin <origin/main>              NEW: only when that commit needs LFS objects this clone lacks
      git reset --hard origin/main                    NEW 2026-12-13: a corrupt .git/index is moved aside first
                                                      and the reset writes a new one (THE INDEX below)
      git clean -fd -e Json                           NEW 2026-11-28 (evening): a path git could not remove is let go
                                                      when it lies in a GameVersions folder this commit does not have
                                                      (an old version's leftovers, never installed) -- logged and
                                                      shown, the update goes on; anything else fails as before
                                                      (CLEAN below)
      git pull                                        returned; any failure raises subprocess.CalledProcessError, as
                                                      before (a stale checkout is a desync, so the caller stops)
  With a DevToken -- a developer's checkout, which IS the work:
      git config core.longpaths true
      git ls-remote <upstream remote> <branch>        NEW, as above (no upstream, or no answer: straight to the pull)
      git fetch <upstream remote>                     only when the remote has something new
      git lfs fetch <remote> <upstream>               only when needed
      git pull                                        returned; a refusal is printed and returned, never raised: the
                                                      caller's install report names it, and the launch goes on
  A fetch here passes --progress and -c fetch.unpackLimit=1: git reports no progress at all for a fetch of fewer
  than 100 objects (it unpacks them loose, quietly; measured with git 2.43), and an indexed pack is what a large
  fetch keeps anyway.

THE WINDOW (2026-11-28, session cu: the installer's kind of window)
----------
Berg, 2026-11-28 18:47 CET: "a proper graphical interface instead of a CMD prompt with a progress bar and everything.
Similar to how the installer was set up." The update runs in the window of the Patch-Installer's installer_gui.py
(lr002): the launcher's palette and header, the update's steps each with its state, the bar with its MB, speed and time
left, a collapsible log, Copy report, Open log folder and Cancel. Its screens:
    progress    the steps: Check for updates, Download the update's history, Download the update's files, Download
                the large files (git-LFS, only when needed), Put the files in place, Assemble the big files (only
                when the update ships some: launcher/bigfiles.py); a developer's: the check, the download, the large
                files, Update the files (the pull)
    question    "An update is available" with its size, before a download whose size is known (THE SIZE below;
                until now a message box)
    failed      what went wrong in plain words, the step, git's last lines; Try again, Close (until now a box)
    stopped     after Cancel: everything that arrived is kept; Try again, Close
When it opens: as soon as the remote has something the checkout lacks (a new commit, missing LFS objects, a commit
fetched earlier that the checkout has not taken yet, files a stopped download left missing), when the question is
asked or something fails, and while the check itself (git ls-remote) takes longer than SHOW_DELAY seconds: a slow or
dead connection shows "Checking for updates" instead of nothing. A check that answers sooner with nothing new shows
nothing, as before. Over the launcher's window (a launch, Refresh) it opens at once and modal, as rn's did: a click
must not reach the launcher's own buttons while the update runs. A shown update ends on "The update is complete" (or
"up to date"; a developer's skipped or refused pull says so) for a moment, then the launcher goes on.
Try again runs the whole update again from the check; everything that already arrived is kept. Close after a failure
hands the failure to the caller, as before -- and it is not said a second time: show_error() leaves out the start's
"Update failed" box, and failure_shown() tells launch() to leave out its "Launch Error". Close after Cancel: a failed
update for a player (no launch), the local tree for a developer. Close after the big files failed: the update itself
is done, and the launcher's own call tries them once more, with its message if they fail again (the restart after an
update leaves them to that call: BROS_BIGFILES_FAILURE_SHOWN).
Phases on the bar: "The server is preparing the update" (git's "remote:" lines), "Downloading the update's history"
(the fetch, git's count of objects), "Downloading the update" (the release, then the batches: MB, MB/s, time left),
"Downloading large files" (git-LFS, "x of y MB" read from GIT_LFS_PROGRESS), "Putting the files in place" (reset
--hard, clean and pull; the developer's merge), "Assembling the big files" (MB written).
Every git command, its exit code and the end of its output go to %LOCALAPPDATA%\\BROS Launcher\\logs\\update.log (the
run before kept as update.1.log). Copy report puts a summary on the clipboard -- Windows, Python, Git, the folder,
the disk, the commits, the download, the steps, the error with its hint, the log's last lines -- with the Windows
user's folder written as %USERPROFILE%, and saves it as update-report.txt beside the log.
A modal window when the caller has one (a launch, Refresh): the main window cannot start a second launch underneath.
Nothing in the window or in the question names a file or says what the update holds.
_Window keeps the interface launcher/bigfiles.py's ensure_shown() uses (_Window(parent, title, Progress()), .ok,
.show_now(), .request_show(), .run(work)): with a Progress that has no steps it is the plain bar.

THE SIZE, AND THE QUESTION (2026-11-26)
---------------------------------------
Before a download the player is told its size and asked (since 2026-11-28 in the window's question screen; a message
box when there is no window): Download downloads, Close the launcher closes it (a stale checkout is a desync, so
nothing starts without the update; a developer's Skip goes on with the local tree). git cannot say
what a fetch will transfer before it transfers it, so the size comes from the release step: a table at the remote's
refs/bros/update-size (one small commit, at a ref no clone fetches by default) -- what the update to commit X
downloads for a checkout on commit Y, for the last SIZE_HISTORY commits the branch was on, and for any other checkout
(the whole download, said as "up to"). It is written in the repository that pushes the update, before the push:
    python launcher/update_window.py size [<commit to publish> [<commit the players are on> ...]]
    git push <remote> +refs/bros/update-size            (with the update itself)
No table at the remote, or a table for another commit (a push made without that step): nothing is asked and the
update downloads at once, in its window, as before. LFS objects a checkout still lacks when there is no commit to
fetch (a download stopped halfway) are asked about with their exact size.

THE FILES, IN BATCHES (2026-11-28)
----------------------------------
The V2.0 update reached many players at about 0.5 MB/s, and git downloads a whole update as ONE request: 1.4 to 5 GB
that a dropped connection throws away whole ("early EOF", "unexpected disconnect while reading sideband packet"), so
every retry started from zero. Now the fetch takes the history only (commits and folders, about 1 MB; a clone from
the first installers, which holds every file's history, becomes a blobless one like the installer's), and the files
the new commit needs come after it in requests of about 16 MB, three at once (a connection throttled per download
still adds up). A failed request is retried after a pause, split in two; MAX_FAILS failures in a row end the update
-- a failed update, as before -- and everything that arrived is kept, so the next start goes on from there. The
sizes come from GitHub's API (one request; without it every file counts as 1 MB and the window counts files).
Each batch is a pack of its own: one multi-pack-index over them keeps git fast, and git's automatic repack of the
whole patch (GBs, rewritten in the background once a clone has 50 packs) is switched off for the clone.
A checkout with no origin (seen 2026-11-27, "'origin' does not appear to be a git repository") gets it back, pointing
at the public patch, and its branch follows origin/main again.

THE FILES, FROM A RELEASE (2026-11-28)
--------------------------------------
Before the batches, launcher/release_files.py brings every missing file the repository's newest GitHub release has
(published by .github/workflows/release-files.yml): GitHub's download network instead of its git servers, byte
ranges four at a time, a dropped request resumed where it stopped, each file checked against its git object id and
handed to git as a pack of its own (marked as origin's, like git's own). A release made for an older commit still
serves every file the update did not change; the batches bring the rest. No release, no manifest, no answer from
GitHub, or trouble along the way: printed, and the batches bring everything, as without it. Cancel and a full disk
end the update.

NO CONSOLE
----------
The shortcut starts the launcher with python.exe, which gets a console window -- on Windows 11 usually Windows
Terminal's, and a program cannot hide that one: ShowWindow() on GetConsoleWindow() does nothing there
(microsoft/terminal#12464, open since 2022), so the console stayed on screen behind the launcher, with "Checking for
updates, please wait", for the whole session. Since 2026-11-28 start_windowless(), at the main launcher's first lines,
runs the launcher again with CREATE_NO_WINDOW and ends at once when the start is python.exe with no arguments and a
console made for it: that console closes. The new launcher has a console of its own with no window -- git and every
other program it runs stay invisible, as under a hidden console, and print() works -- and no input (a prompt would
wait unseen); BROS_WINDOWLESS on it stops a second hand-over, its output goes to log_dir()\\<script>.log, and the
main launcher's last error handler says an error in a window instead of waiting for Enter. BROS_CONSOLE=1 keeps the
console. A start from a terminal or a .bat, with arguments, or when the new launcher cannot be started: as before.
hide_console() at a script's first line hides its console window where Windows lets it (Console Host). The main
launcher always did that, once its window was built; it now happens before the update. Started with arguments (a
right-click Quick Launch, a tool's --prepare) it hides the console only when that console was made for it -- a
right-click start's was -- and leaves a terminal it was started from alone (hide_console(force=False)), as the Quick
Launch scripts did until 2026-11-06.
log_to_file() keeps a script's output in %LOCALAPPDATA%\\BROS Launcher\\logs\\<script>.log (the run before as .1;
appended to while the launcher before a restart still has it open), so a hidden console loses nothing; show_error() /
install_check_dialog() say on screen what used to wait for Enter.

Python 3.8 (the players' Windows Python) is the floor. tkinter is imported only when a window is needed; without a
display or without tkinter, pull() still runs every step, with no window, as before.
"""

from __future__ import annotations

import collections
import json
import os
import platform
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback

try:                                    # the release download (THE FILES, FROM A RELEASE)
    from launcher import release_files
except ImportError:
    try:
        import release_files            # run as a script from launcher/
    except ImportError:
        release_files = None

DEVTOKEN = os.path.join("BalanceLeadTools", "DevToken.txt")

# The main launcher's palette (Bleach Rebirth of Souls Community Patch.py, "Palette").
BG = "#1c0e23"
PANEL = "#2a1734"
BORDER = "#43284f"
TEXT = "#efe1f4"
MUTED = "#b79bc4"
GOLD = "#e3b34f"
BTN_BG = "#3a2144"
BTN_HOVER = "#4c2c59"
# ... and the installer's (installer_gui.py)
GOLD_HOVER = "#f0c66a"
OK_GREEN = "#7fd796"
BAD_RED = "#ff7a7a"
WARN = "#f2b45a"

_NO_WINDOW = {"creationflags": subprocess.CREATE_NO_WINDOW} if hasattr(subprocess, "CREATE_NO_WINDOW") else {}


# ------------------------------------------------------------------------------------------------ git, found
# A player's report, 2026-11-29 07:43: 'FAILED at "Check for updates" -- Could not run git: [WinError 2] The system
# cannot find the file specified'. Every git call of the launcher (this module, release_files, bigfiles, the launcher
# script) runs "git" by name, so Windows looks for it on the PATH this process was started with -- and Git can be
# installed without being on it: installed while the installer ran (winget puts Git on the PATH of new windows only,
# InstallerWindows.bat :find_git), installed with "Use Git from Git Bash only", or a PATH older than the registry's.
# The installer looks in Git's usual folders too; so does this, once, when the launcher imports this module (before
# its first git call), and puts the folder it found first on this process's PATH: every git call, and every program
# the launcher starts (the windowless restart, a .bat), inherits it.
GIT_FOUND = {"path": None, "how": None}     # git.exe found off the PATH: its path and where it was found
_GIT_SEARCHED = []


def _reg_value(root, key, name, wow64=False):
    """A string value from the Windows registry (REG_EXPAND_SZ expanded), or None."""
    try:
        import winreg
    except ImportError:
        return None
    access = winreg.KEY_READ | (getattr(winreg, "KEY_WOW64_64KEY", 0) if wow64 else 0)
    try:
        with winreg.OpenKey(root, key, 0, access) as k:
            v, kind = winreg.QueryValueEx(k, name)
    except OSError:
        return None
    if not isinstance(v, str):
        return None
    if kind == getattr(winreg, "REG_EXPAND_SZ", -1):
        try:
            v = winreg.ExpandEnvironmentStrings(v)
        except Exception:
            v = os.path.expandvars(v)
    return v


def _version_key(path):
    return tuple(int(x) for x in re.findall(r"\d+", os.path.basename(path)))


def _git_candidates():
    """(where, folder) pairs that may hold git.exe when "git" is not on this process's PATH, in the order tried
    (Windows only; [] elsewhere)."""
    try:
        import winreg
    except ImportError:
        return []
    out = []
    # the PATH as Windows has it now, in the registry: a Git installed after this process started
    for where, root, key in (("the system PATH", winreg.HKEY_LOCAL_MACHINE,
                              r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                             ("the user PATH", winreg.HKEY_CURRENT_USER, "Environment")):
        for d in (_reg_value(root, key, "Path") or "").split(";"):
            d = d.strip().strip('"')
            if d:
                out.append((where, d))
    # Git for Windows' own record of its folder (64-bit and 32-bit views, a per-user install)
    for root, wow in ((winreg.HKEY_LOCAL_MACHINE, True), (winreg.HKEY_LOCAL_MACHINE, False),
                      (winreg.HKEY_CURRENT_USER, False)):
        v = _reg_value(root, r"SOFTWARE\GitForWindows", "InstallPath", wow)
        if v:
            out.append(("Git for Windows' install record", os.path.join(v, "cmd")))
    # its usual folders: InstallerWindows.bat's, and the 64-bit one a 32-bit Python does not see as ProgramFiles
    for var in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(var):
            out.append(("Git's usual folder", os.path.join(os.environ[var], "Git", "cmd")))
    la = os.environ.get("LOCALAPPDATA")
    if la:
        out.append(("Git's usual folder", os.path.join(la, "Programs", "Git", "cmd")))
    # other ways Git gets onto a PC: scoop, and GitHub Desktop's own copy (its newest version)
    for b in (os.environ.get("SCOOP"), os.path.join(os.path.expanduser("~"), "scoop")):
        if b:
            out.append(("scoop", os.path.join(b, "shims")))
    if la:
        import glob
        for d in sorted(glob.glob(os.path.join(la, "GitHubDesktop", "app-*")), key=_version_key, reverse=True):
            out.append(("GitHub Desktop", os.path.join(d, "resources", "app", "git", "cmd")))
    return out


def ensure_git_on_path():
    """When "git" is not on this process's PATH but git.exe is installed (Windows): its folder first on the PATH,
    noted in GIT_FOUND (the report says so). Once per process; never raises. Returns git.exe's path when it had to be
    found, else None (on the PATH already, or nowhere)."""
    if _GIT_SEARCHED:
        return GIT_FOUND["path"]
    _GIT_SEARCHED.append(1)
    if os.name != "nt":
        return None
    try:
        if shutil.which("git"):
            return None
        for where, d in _git_candidates():
            p = os.path.join(d, "git.exe")
            try:
                if not os.path.isfile(p):
                    continue
            except (OSError, ValueError):
                continue
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
            GIT_FOUND.update(path=p, how=where)
            return p
    except Exception:
        pass
    return None


ensure_git_on_path()

LS_REMOTE_TIMEOUT = 60      # seconds: the remote's answer; longer means offline for a player (a failed update)
POLL_MS = 100
SHOW_DELAY = 1.0            # seconds: a check slower than this opens the window ("Checking for updates")
QUIET_DELAY = 3.0           # seconds: with nothing new, the remaining steps open it only when they take this long
DONE_HOLD_MS = 700          # "The update is complete" stays this long before the launcher goes on
WINDOW_VERSION = "2026-12-13"


# ------------------------------------------------------------------------------------------------ the record
class _UpdateLog(object):
    """update.log (the run before kept as update.1.log) and the lines for the window's log. Lines are kept in memory
    from the first one; the file is opened by pull(), so the release step (size) writes no log file."""

    def __init__(self):
        self.lock = threading.Lock()
        self.lines = collections.deque(maxlen=4000)
        self.q = queue.Queue()
        self.f = None
        self.path = None

    def open(self, name="update"):
        with self.lock:
            if self.f is not None:
                return self.path
            try:
                d = log_dir()
                os.makedirs(d, exist_ok=True)
                p = os.path.join(d, name + ".log")
                mode = "w"
                if os.path.exists(p):
                    try:
                        os.replace(p, os.path.join(d, name + ".1.log"))
                    except OSError:
                        mode = "a"      # still open in the launcher before this one (its restart after an update)
                self.f = open(p, mode, encoding="utf-8", errors="replace")
                self.path = p
                for ln in self.lines:
                    self.f.write(ln + "\n")
                self.f.flush()
            except OSError:
                self.f = None
            return self.path

    def write(self, msg):
        for ln in str(msg).rstrip("\n").split("\n"):
            line = "%s %s" % (time.strftime("%H:%M:%S"), ln)
            with self.lock:
                self.lines.append(line)
                if self.f is not None:
                    try:
                        self.f.write(line + "\n")
                        self.f.flush()
                    except (OSError, ValueError):
                        pass
            self.q.put(line)

    def tail(self, n):
        with self.lock:
            return list(self.lines)[-n:]


_LOG = _UpdateLog()


def _log(msg, echo=True):
    """A line for update.log and the window's log; echo: printed too, as the update's lines always were."""
    _LOG.write(msg)
    if echo:
        try:
            print(msg)
        except Exception:
            pass


def _log_cmd(args, rc, secs, err=""):
    """One git command in the log: what ran, its exit code, its time; the end of its output when it failed."""
    a = " ".join(str(x) for x in args)
    _LOG.write("$ git %s  -> exit %d in %.1f s" % (a if len(a) <= 160 else a[:157] + "...", rc, secs))
    if rc:
        for ln in [x for x in _decode(err).replace("\r", "\n").splitlines() if x.strip()][-5:]:
            _LOG.write("    " + ln.strip()[:300])


def is_dev(base_dir):
    return os.path.exists(os.path.join(base_dir, DEVTOKEN))


# ------------------------------------------------------------------------------------------------ git, plainly
def _decode(b):
    if b is None:
        return ""
    if isinstance(b, str):
        return b
    return b.decode("utf-8", "replace")


def _git(base, args, timeout=None, env=None):
    """git -C base <args>, captured: a CompletedProcess with str stdout / stderr (UTF-8, never a decode error).
    A timeout is returned as exit code 124 with the reason on stderr. Every call goes into the log (_log_cmd).
    env: variables set for this call only, on top of the launcher's own."""
    cmd = ["git", "-C", base] + list(args)
    t0 = time.monotonic()
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout,
                           env=dict(os.environ, **env) if env else None, **_NO_WINDOW)
    except subprocess.TimeoutExpired:
        res = subprocess.CompletedProcess(cmd, 124, "", "fatal: no answer from git within %d s" % timeout)
    except OSError as e:
        res = subprocess.CompletedProcess(cmd, 127, "", "fatal: could not run git: %s" % e)
    else:
        res = subprocess.CompletedProcess(cmd, r.returncode, _decode(r.stdout), _decode(r.stderr))
    _log_cmd(args, res.returncode, time.monotonic() - t0, res.stderr)
    return res


def _check(r):
    if r.returncode:
        raise subprocess.CalledProcessError(r.returncode, r.args, r.stdout, r.stderr)
    return r


def _rev(base, ref):
    r = _git(base, ["rev-parse", "--verify", "--quiet", ref + "^{commit}"])
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def _ls_remote(base, remote, branch):
    """The remote's commit for refs/heads/<branch>: (sha or None, CompletedProcess)."""
    r = _git(base, ["ls-remote", remote, "refs/heads/" + branch], timeout=LS_REMOTE_TIMEOUT)
    if r.returncode:
        return None, r
    for line in r.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == "refs/heads/" + branch:
            return parts[0], r
    return None, subprocess.CompletedProcess(r.args, 2, r.stdout,
                                             "fatal: the remote has no branch %s" % branch)


def _upstream(base):
    """(remote, branch) the current branch pulls from, or None."""
    r = _git(base, ["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"])
    up = r.stdout.strip()
    if r.returncode or "/" not in up:
        return None
    b = _git(base, ["symbolic-ref", "--quiet", "--short", "HEAD"]).stdout.strip()
    remote = _git(base, ["config", "--get", "branch.%s.remote" % b]).stdout.strip() if b else ""
    merge = _git(base, ["config", "--get", "branch.%s.merge" % b]).stdout.strip() if b else ""
    if remote and merge.startswith("refs/heads/"):
        return remote, merge[len("refs/heads/"):]
    return up.split("/", 1)[0], up.split("/", 1)[1]


# ------------------------------------------------------------------------------------------------ git-LFS
_POINTER = re.compile(rb"^version https://git-lfs\.github\.com/spec/v1\n(?:.*\n)*?oid sha256:([0-9a-f]{64})\n"
                      rb"(?:.*\n)*?size (\d+)\n", re.M)


def lfs_available(base):
    return _git(base, ["lfs", "version"], timeout=30).returncode == 0


def _lfs_store(base):
    st = _git(base, ["config", "--get", "lfs.storage"]).stdout.strip()
    common = _git(base, ["rev-parse", "--git-common-dir"]).stdout.strip()
    if common and not os.path.isabs(common):
        common = os.path.join(base, common)
    if st:
        return os.path.join(st if os.path.isabs(st) else os.path.join(common, st), "objects")
    return os.path.join(common, "lfs", "objects")


def lfs_pointers(base, commit):
    """{oid: (size, path)} of every git-LFS pointer in commit's tree, read with git itself (ls-tree, cat-file):
    a pointer is a small blob in the spec's format, whatever .gitattributes says (git-lfs decides the same way)."""
    # A blobless clone (the installer's --filter=blob:none) lacks the new commit's blobs: ls-tree -l would fetch them
    # one request at a time (2 s each, measured 2026-11-27: hours for a big update). git-lfs's checkout filter fetches
    # any pointer there itself.
    if _git(base, ["config", "--get-regexp", r"^remote\..*\.promisor$"]).stdout.strip():
        return {}
    r = subprocess.run(["git", "-C", base, "ls-tree", "-r", "-l", "-z", commit], capture_output=True, **_NO_WINDOW)
    if r.returncode:
        return {}
    small = {}
    for ent in r.stdout.split(b"\0"):
        if not ent:
            continue
        meta, _, path = ent.partition(b"\t")
        f = meta.split()
        if len(f) == 4 and f[1] == b"blob" and f[3] != b"-" and int(f[3]) < 1024:
            small.setdefault(f[2], []).append(path)
    if not small:
        return {}
    r = subprocess.run(["git", "-C", base, "cat-file", "--batch"], input=b"".join(o + b"\n" for o in small),
                       capture_output=True, **_NO_WINDOW)
    out, i, ptrs = r.stdout, 0, {}
    while i < len(out):
        nl = out.find(b"\n", i)
        if nl < 0:
            break
        hdr = out[i:nl].split()
        if len(hdr) < 3 or hdr[1] == b"missing":
            i = nl + 1
            continue
        n = int(hdr[2])
        body = out[nl + 1:nl + 1 + n]
        i = nl + 1 + n + 1
        m = _POINTER.match(body)
        if m:
            oid = m.group(1).decode()
            ptrs.setdefault(oid, (int(m.group(2)), _decode(small[hdr[0]][0])))
    return ptrs


def lfs_missing(base, commit):
    """[(oid, size, path)] of the LFS objects commit needs that this clone's store lacks."""
    store = _lfs_store(base)
    miss = []
    for oid, (size, path) in sorted(lfs_pointers(base, commit).items()):
        if not os.path.exists(os.path.join(store, oid[0:2], oid[2:4], oid)):
            miss.append((oid, size, path))
    return miss


# ------------------------------------------------------------------------------------------------ progress
_UNITS = {"bytes": 1, "byte": 1, "KiB": 1024, "MiB": 1024 ** 2, "GiB": 1024 ** 3}
_RX_RECV = re.compile(r"^(Receiving|Unpacking) objects:\s+\d+% \((\d+)/(\d+)\)(?:, ([\d.]+) (bytes|byte|KiB|MiB|GiB))?")
_RX_DELTA = re.compile(r"^Resolving deltas:\s+\d+% \((\d+)/(\d+)\)")
_RX_REMOTE = re.compile(r"^remote: (Enumerating|Counting|Compressing|Total)")
_RX_FILES = re.compile(r"^(?:Updating|Checking out) files:\s+\d+% \((\d+)/(\d+)\)")
_RX_LFS = re.compile(r"^download (\d+)/(\d+) (\d+)/(\d+) (.*)$")


def parse_git_progress(line):
    """One piece of git's progress output (split at CR and LF) -> a dict, or None for anything else."""
    s = line.strip()
    m = _RX_RECV.match(s)
    if m:
        d = {"kind": "receive", "done": int(m.group(2)), "total": int(m.group(3)), "bytes": None}
        if m.group(4):
            d["bytes"] = int(float(m.group(4)) * _UNITS[m.group(5)])
        return d
    m = _RX_DELTA.match(s)
    if m:
        return {"kind": "deltas", "done": int(m.group(1)), "total": int(m.group(2))}
    if _RX_REMOTE.match(s):
        return {"kind": "remote"}
    m = _RX_FILES.match(s)
    if m:
        return {"kind": "files", "done": int(m.group(1)), "total": int(m.group(2))}
    return None


def parse_lfs_progress(line):
    """One GIT_LFS_PROGRESS line -> (object index, objects, bytes done, object size, name), or None."""
    m = _RX_LFS.match(line.strip())
    if not m:
        return None
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)), m.group(5)


def mb(n):
    return "%.1f" % (n / 1e6) if n < 1e8 else "{:,.0f}".format(n / 1e6)


# ------------------------------------------------------------------------------------------------ the size
SIZE_REF = "refs/bros/update-size"      # the release step's table (the module's docstring)
SIZE_HISTORY = 100                       # commits back from the players' one that get a number of their own


def gb(n):
    """Bytes as the question says them."""
    if n >= 1e9:
        return "%.1f GB" % (n / 1e9)
    return "%d MB" % round(n / 1e6) if n >= 1e6 else "under 1 MB"


def size_parse(text, to_sha, have_sha):
    """The table -> (bytes, exact) for a checkout on have_sha updating to to_sha; None when it is another commit's.
    exact False: have_sha has no line of its own, the number is the whole download."""
    rows = {}
    for line in text.splitlines():
        f = line.split()
        if len(f) == 2:
            rows[f[0]] = f[1]
    if rows.get("to") != to_sha:
        return None
    try:
        return (int(rows[have_sha]), True) if have_sha in rows else (int(rows["*"]), False)
    except (KeyError, ValueError):
        return None


def size_read(base, remote, to_sha, have_sha):
    """Ask the remote for its table: (bytes, exact), or None when it has none for to_sha."""
    r = _git(base, ["fetch", "--quiet", "--no-tags", remote, "+%s:%s" % (SIZE_REF, SIZE_REF)],
             timeout=LS_REMOTE_TIMEOUT)
    if r.returncode:
        return None
    r = _git(base, ["cat-file", "blob", SIZE_REF + ":sizes"])
    return size_parse(r.stdout, to_sha, have_sha) if r.returncode == 0 else None


def _must(base, args, data=None):
    """git -C base <args> for the release step: its stdout (bytes); a failure ends the step with git's own words."""
    r = subprocess.run(["git", "-C", base] + list(args), input=data, capture_output=True, **_NO_WINDOW)
    if r.returncode:
        raise SystemExit("git %s: %s" % (" ".join(args[:2]), _decode(r.stderr).strip()))
    return r.stdout


def size_table(base, to_rev, from_revs, history=SIZE_HISTORY):
    """The release step's numbers: (commit, {a commit the players may be on, or "*" for any other checkout: bytes}).
    Bytes = the blobs of to_rev's tree that the other tree lacks, at their size in this repository's store (what a
    fetch transfers, within a few percent), a git-LFS pointer counting as its object."""
    def blobs(rev):
        d = {}
        for ent in _must(base, ["ls-tree", "-r", "-z", rev]).split(b"\0"):
            meta, _, path = ent.partition(b"\t")
            f = meta.split()
            if len(f) == 3 and f[1] == b"blob":
                d[path] = f[2]
        return d

    to_sha = _decode(_must(base, ["rev-parse", "--verify", to_rev + "^{commit}"])).strip()
    new = blobs(to_sha)
    size = {}
    for line in _must(base, ["cat-file", "--batch-check=%(objectname) %(objectsize:disk)"],
                      b"".join(i + b"\n" for i in sorted(set(new.values())))).splitlines():
        f = line.split()
        if len(f) != 2 or not f[1].isdigit():
            raise SystemExit("an object of %s is not in this repository (%s): run this in a full clone"
                             % (to_rev, _decode(line)))
        size[f[0]] = int(f[1])
    for _oid, (n, path) in lfs_pointers(base, to_sha).items():
        size[new[path.encode("utf-8")]] += n
    table = {"*": sum(size.values())}
    for rev in from_revs:
        for sha in _decode(_must(base, ["rev-list", "--first-parent", "-n", str(history), rev])).split():
            if sha != to_sha and sha not in table:
                have = set(blobs(sha).values())
                table[sha] = sum(n for i, n in size.items() if i not in have)
    return to_sha, table


def size_write(base, to_rev, from_revs):
    """size_table() as a commit at SIZE_REF of this repository, to push with the update. Returns what it holds."""
    to_sha, table = size_table(base, to_rev, from_revs)
    text = "to %s\n" % to_sha + "".join("%s %d\n" % kv for kv in table.items())
    blob = _decode(_must(base, ["hash-object", "-w", "--stdin"], text.encode())).strip()
    tree = _decode(_must(base, ["mktree"], ("100644 blob %s\tsizes\n" % blob).encode())).strip()
    commit = _decode(_must(base, ["commit-tree", tree, "-m", "what the update to %s downloads" % to_sha])).strip()
    _must(base, ["update-ref", SIZE_REF, commit])
    return to_sha, table


class Cancelled(Exception):
    pass


PLAYER_STEPS = (("check", "Check for updates"),
                ("history", "Download the update's history"),
                ("files", "Download the update's files"),
                ("lfs", "Download the large files"),
                ("place", "Put the files in place"),
                ("big", "Assemble the big files"))
DEV_STEPS = (("check", "Check for updates"),
             ("history", "Download the update"),
             ("lfs", "Download the large files"),
             ("place", "Update the files"))


class Progress:
    """Written by the worker, read by the window, under one lock. set() / cancel / add_proc() are what
    release_files.fetch and launcher/bigfiles.py report to; snapshot() is the old five-tuple. The rest is the window's:
    the steps with their state ("wait", "run", "ok", "fail", "skip") and a note, the samples behind the speed and the
    time left, and the question the worker asks the window (ask())."""

    def __init__(self):
        self.lock = threading.Lock()
        self.phase = "Checking for updates"
        self.detail = ""
        self.done = 0.0
        self.total = 0.0               # 0: a bar that moves without a measure
        self.cancel = threading.Event()
        self.cancellable = False
        self.proc = None
        self.procs = set()             # the batch downloads running at once (THE FILES, IN BATCHES)
        self.unit = None               # "bytes": done / total count bytes (MB/s and the time left are shown)
        self.samples = collections.deque(maxlen=240)
        self.steps = collections.OrderedDict()      # key -> [title, state, note]
        self.titles = dict(PLAYER_STEPS)
        self.want_show = threading.Event()          # the worker wants the window on screen
        self.show_at = None                         # time.monotonic() at which a step still running opens it
        self.question = None                        # (bytes, exact) while the worker waits for an answer
        self.answer = None
        self.answered = threading.Event()
        self.stats = collections.OrderedDict()      # what the report says about this run

    def set(self, phase=None, detail=None, done=None, total=None, cancellable=None, unit=None):
        with self.lock:
            if phase is not None:
                if phase != self.phase:
                    self.samples.clear()
                self.phase = phase
            if detail is not None:
                self.detail = detail
            if total is not None:
                if float(total) != self.total:
                    self.samples.clear()
                self.total = float(total)
            if unit is not None:
                self.unit = unit or None
            if done is not None:
                self.done = float(done)
                now = time.monotonic()
                if not self.samples or now - self.samples[-1][0] >= 0.25:
                    self.samples.append((now, self.done))
            if cancellable is not None:
                self.cancellable = cancellable

    def snapshot(self):
        with self.lock:
            return self.phase, self.detail, self.done, self.total, self.cancellable

    def view(self):
        """Everything the window paints, in one read."""
        with self.lock:
            return {"phase": self.phase, "detail": self.detail, "done": self.done, "total": self.total,
                    "cancellable": self.cancellable, "unit": self.unit,
                    "steps": [(k, v[0], v[1], v[2]) for k, v in self.steps.items()]}

    def use_steps(self, steps):
        """The titles of this run's steps (PLAYER_STEPS or DEV_STEPS)."""
        with self.lock:
            self.titles = dict(steps)

    def step(self, key, state=None, note=None):
        """A step's state and note; a step named for the first time is added to the list (in the order named)."""
        with self.lock:
            row = self.steps.get(key)
            if row is None:
                row = self.steps[key] = [self.titles.get(key, key), "wait", ""]
            if state is not None:
                row[1] = state
            if note is not None:
                row[2] = note

    def listed(self, key):
        with self.lock:
            return key in self.steps

    def running_step(self):
        with self.lock:
            for k, v in self.steps.items():
                if v[1] == "run":
                    return k, v[0]
        return None, None

    def reset_steps(self):
        with self.lock:
            self.steps.clear()
            self.phase, self.detail, self.done, self.total, self.unit = "Checking for updates", "", 0.0, 0.0, None
            self.samples.clear()
            self.cancellable = False
            self.cancel.clear()
            self.show_at = None
            self.question, self.answer = None, None
            self.answered.clear()

    def speed(self):
        """Units (bytes) a second over the last ten seconds, or None while it cannot be told."""
        with self.lock:
            s = list(self.samples)
        if len(s) < 2:
            return None
        now = s[-1][0]
        old = [x for x in s if now - x[0] <= 10.0] or s
        t0, d0 = old[0]
        t1, d1 = s[-1]
        if t1 - t0 < 1.0 or d1 < d0:
            return None
        return (d1 - d0) / (t1 - t0)

    def ask(self, size):
        """From the worker: the question before a download (size = (bytes, exact)). Waits for the window's answer;
        True = download. Cancel while it waits counts as no."""
        with self.lock:
            self.answer = None
            self.answered.clear()
            self.question = size
        self.want_show.set()
        while not self.answered.wait(0.2):
            if self.cancel.is_set():
                return False
        with self.lock:
            self.question = None
            return bool(self.answer)

    def give_answer(self, yes):
        with self.lock:
            self.answer = bool(yes)
            self.question = None
        self.answered.set()

    def add_proc(self, p):
        with self.lock:
            self.procs.add(p)
        if self.cancel.is_set():
            _terminate(p)

    def drop_proc(self, p):
        with self.lock:
            self.procs.discard(p)

    def request_cancel(self):
        self.cancel.set()
        with self.lock:
            running = list(self.procs)
        for p in [self.proc] + running:
            _terminate(p)


def _terminate(p):
    if p is not None and p.poll() is None:
        try:
            p.terminate()
        except Exception:
            pass


def _stream(base, args, prog, on_piece=None, env=None):
    """Run git -C base <args>; feed every piece of its stderr (split at CR and LF) to on_piece while it runs.
    Returns a CompletedProcess with str stdout / stderr. Raises Cancelled when the window's Cancel stopped it."""
    cmd = ["git", "-C", base] + list(args)
    e = dict(os.environ)
    if env:
        e.update(env)
    t0 = time.monotonic()
    _LOG.write("$ git %s" % " ".join(str(x) for x in args))
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=e, **_NO_WINDOW)
    except OSError as ex:
        _log_cmd(args, 127, time.monotonic() - t0, str(ex))
        return subprocess.CompletedProcess(cmd, 127, "", "fatal: could not run git: %s" % ex)
    prog.proc = p
    out_chunks, err_chunks = [], []

    def drain_out():
        for chunk in iter(lambda: p.stdout.read(65536), b""):
            out_chunks.append(chunk)

    t = threading.Thread(target=drain_out, daemon=True)
    t.start()
    buf = b""
    while True:
        c = p.stderr.read1(4096) if hasattr(p.stderr, "read1") else p.stderr.read(1)
        if not c:
            break
        err_chunks.append(c)
        buf += c
        parts = re.split(rb"[\r\n]", buf)
        buf = parts.pop()
        if on_piece:
            for piece in parts:
                if piece.strip():
                    on_piece(_decode(piece))
    if buf.strip() and on_piece:
        on_piece(_decode(buf))
    rc = p.wait()
    t.join(5)
    prog.proc = None
    err = _decode(b"".join(err_chunks))
    # What a captured run would have kept: the last state of every progress line, not each repaint.
    err = "\n".join(seg.split("\r")[-1] for seg in err.split("\n"))
    _log_cmd(args, rc, time.monotonic() - t0, err)
    if prog.cancel.is_set():
        raise Cancelled("The update was cancelled.")
    return subprocess.CompletedProcess(cmd, rc, _decode(b"".join(out_chunks)), err)


def _git_progress_feeder(prog, receiving="Downloading the update"):
    """on_piece for a fetch: git's progress -> the window. receiving: the phase while objects arrive."""
    state = {"bytes": 0}

    def feed(piece):
        d = parse_git_progress(piece)
        if not d:
            return
        if d["kind"] == "remote":
            prog.set(phase="The server is preparing the update", detail="", done=0, total=0)
        elif d["kind"] == "receive":
            if d["bytes"] is not None:
                state["bytes"] = d["bytes"]
            prog.set(phase=receiving, done=d["done"], total=d["total"],
                     detail="%s MB received" % mb(state["bytes"]) if state["bytes"] else "")
        elif d["kind"] == "deltas":
            prog.set(phase="Unpacking the update", done=d["done"], total=d["total"],
                     detail="%s MB received" % mb(state["bytes"]) if state["bytes"] else "")
        elif d["kind"] == "files":
            prog.set(phase="Updating files", done=d["done"], total=d["total"], detail="")
    return feed


def _lfs_fetch(base, remote, commit, missing, prog):
    """git lfs fetch <remote> <commit>, its bytes read from GIT_LFS_PROGRESS into the window as "x of y MB"."""
    total = sum(s for _o, s, _p in missing)
    prog.set(phase="Downloading large files", done=0, total=total,
             detail="0.0 of %s MB" % mb(total), cancellable=True)
    fd, pfile = tempfile.mkstemp(prefix="bros_lfs_", suffix=".txt")
    os.close(fd)
    stop = threading.Event()
    per = {}

    def follow():
        pos, part = 0, ""
        while True:
            try:
                with open(pfile, "r", encoding="utf-8", errors="replace") as f:
                    f.seek(pos)
                    data = f.read()
                    pos = f.tell()
            except OSError:
                data = ""
            if data:
                lines = (part + data).split("\n")
                part = lines.pop()
                for ln in lines:
                    p = parse_lfs_progress(ln)
                    if p:
                        per[(p[0], p[4])] = p[2]
                got = sum(per.values())
                prog.set(done=min(got, total), detail="%s of %s MB" % (mb(min(got, total)), mb(total)))
            if stop.is_set():
                break
            time.sleep(0.1)

    t = threading.Thread(target=follow, daemon=True)
    t.start()
    try:
        return _stream(base, ["lfs", "fetch", remote, commit], prog, env={"GIT_LFS_PROGRESS": pfile})
    finally:
        stop.set()
        t.join(2)
        try:
            os.remove(pfile)
        except OSError:
            pass


# ------------------------------------------------------------------------------------------------ the files, in batches
PUBLIC_REPO_URL = "https://github.com/reBalance-Of-Souls/BROS-Patch.git"
BATCH_BYTES = 16 * 1024 * 1024   # about 16 MB a request: a dropped connection costs one batch, not the update
BATCH_FILES = 200                # and at most this many files in one request
WORKERS = 3                      # requests at once
MAX_FAILS = 12                   # failed requests in a row before the update gives up (what arrived is kept)
UNKNOWN_SIZE = 1 << 20           # a file GitHub's API did not size counts as 1 MB for the batches
# A download slower than 1 KB/s for a whole minute counts as dropped: it is retried, not waited on forever.
NET = ["-c", "http.lowSpeedLimit=1000", "-c", "http.lowSpeedTime=60"]
# The batch requests: no negotiation (a request names its files), no automatic gc or maintenance while three of them
# write packs side by side, every batch kept as a pack (fewer than 100 objects would otherwise be unpacked loose).
_BATCH_CFG = ["-c", "fetch.negotiationAlgorithm=noop", "-c", "gc.auto=0", "-c", "maintenance.auto=false",
              "-c", "fetch.unpackLimit=1"]


def ensure_origin(base, url=PUBLIC_REPO_URL):
    """A player's checkout downloads from origin; one without it gets it back, pointing at the public patch.
    True when it was added."""
    if _git(base, ["remote", "get-url", "origin"]).returncode == 0:
        return False
    return _git(base, ["remote", "add", "origin", url]).returncode == 0


def missing_files(base, commit):
    """The object ids of commit's files this clone lacks (a blobless clone's), listed without downloading anything;
    None when git cannot tell."""
    r = _git(base, ["rev-list", "--objects", "--missing=print", "--no-walk", commit])
    if r.returncode:
        return None
    return [ln[1:].strip() for ln in r.stdout.splitlines() if ln.startswith("?") and len(ln.strip()) > 1]


def _github_slug(url):
    m = re.search(r"github\.com[/:]([^/]+)/([^/]+?)(?:\.git)?/?$", url or "")
    return (m.group(1), m.group(2)) if m else None


def github_sizes(base, commit, timeout=30):
    """{blob id: size} of commit's files from GitHub's API -- one request, sizes only -- or {} when it cannot be had
    (another host, no API access, a rate limit): the batches then count files."""
    slug = _github_slug(_git(base, ["remote", "get-url", "origin"]).stdout.strip())
    tree = _git(base, ["rev-parse", "--verify", "--quiet", commit + "^{tree}"]).stdout.strip()
    if not slug or not tree:
        return {}
    try:
        import urllib.request
        req = urllib.request.Request(
            "https://api.github.com/repos/%s/%s/git/trees/%s?recursive=1" % (slug[0], slug[1], tree),
            headers={"User-Agent": "BROS-launcher", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        return {e["sha"]: int(e.get("size") or 0) for e in data.get("tree", []) if e.get("type") == "blob"}
    except Exception:
        return {}


def make_batches(oids, sizes, limit=BATCH_BYTES, max_files=BATCH_FILES):
    """oids in order, cut into requests of about limit bytes (a file bigger than limit is a request of its own)."""
    batches, cur, cur_bytes = [], [], 0
    for o in oids:
        s = sizes.get(o, UNKNOWN_SIZE)
        if cur and (cur_bytes + s > limit or len(cur) >= max_files):
            batches.append(cur)
            cur, cur_bytes = [], 0
        cur.append(o)
        cur_bytes += s
    if cur:
        batches.append(cur)
    return batches


def _fetch_batch(base, batch, prog):
    """One request: git fetch origin --stdin with the batch's ids, one per line (LF: git keeps a CR as part of the
    id). Returns (exit code, git's stderr)."""
    cmd = ["git", "-C", base] + NET + _BATCH_CFG + ["fetch", "origin", "--no-tags", "--recurse-submodules=no",
                                                    "--filter=blob:none", "--stdin"]
    t0 = time.monotonic()
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             **_NO_WINDOW)
    except OSError as e:
        return 127, "fatal: could not run git: %s" % e
    prog.add_proc(p)
    try:
        _out, err = p.communicate("".join(o + "\n" for o in batch).encode("ascii"))
    finally:
        prog.drop_proc(p)
    _log_cmd(["fetch", "origin", "--stdin", "(%d file(s))" % len(batch)], p.returncode, time.monotonic() - t0,
             _decode(err))
    return p.returncode, _decode(err)


def fetch_files(base, oids, prog, sizes=None, workers=WORKERS, limit=BATCH_BYTES, max_files=BATCH_FILES,
                max_fails=MAX_FAILS, fetch=None, pause=None):
    """Download oids (files this blobless clone lacks) from origin in batches -- THE FILES, IN BATCHES in the
    docstring. Raises Cancelled (the window's Cancel) or subprocess.CalledProcessError (max_fails failed requests in a
    row); what arrived before either stays. fetch / pause: the request and the wait, replaceable for the tests."""
    sizes = sizes or {}
    fetch = fetch or _fetch_batch
    pause = pause or (lambda s: prog.cancel.wait(s))       # wakes at once on Cancel
    queue = collections.deque(make_batches(oids, sizes, limit, max_files))
    total_n = len(oids)
    total_b = sum(sizes.get(o, UNKNOWN_SIZE) for o in oids)
    st = {"bytes": 0, "files": 0, "fails": 0, "err": "", "stop": False}
    lock = threading.Lock()

    def report():
        if sizes:
            prog.set(phase="Downloading the update", done=st["bytes"], total=total_b,
                     detail="%s of %s MB" % (mb(st["bytes"]), mb(total_b)))
        else:
            prog.set(phase="Downloading the update", done=st["files"], total=total_n,
                     detail="%d of %d files" % (st["files"], total_n))

    def worker():
        while True:
            with lock:
                if st["stop"] or prog.cancel.is_set() or not queue:
                    return
                batch = queue.popleft()
            rc, err = fetch(base, batch, prog)
            if prog.cancel.is_set():
                return
            with lock:
                if rc == 0:
                    st["files"] += len(batch)
                    st["bytes"] += sum(sizes.get(o, UNKNOWN_SIZE) for o in batch)
                    st["fails"] = 0
                    report()
                    continue
                st["fails"] += 1
                st["err"] = err
                fails = st["fails"]
                if fails >= max_fails:
                    st["stop"] = True
                    return
                if len(batch) > 1:                          # again, in two smaller requests
                    half = len(batch) // 2
                    queue.appendleft(batch[half:])
                    queue.appendleft(batch[:half])
                else:
                    queue.appendleft(batch)
            _log("[update] a request of %d file(s) failed (%d in a row): %s"
                 % (len(batch), fails, (err.strip().splitlines() or ["?"])[-1]))
            prog.set(detail="The connection dropped; trying again (%d of %d)..." % (fails, max_fails))
            pause(min(60, 5 * fails))

    prog.set(phase="Downloading the update", cancellable=True, unit="bytes" if sizes else "files")
    report()
    threads = [threading.Thread(target=worker, daemon=True) for _ in range(max(1, min(workers, len(queue))))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if prog.cancel.is_set():
        raise Cancelled("The update was cancelled.")
    if st["stop"]:
        raise subprocess.CalledProcessError(
            1, ["git", "-C", base, "fetch", "origin", "--stdin"], "",
            "error: the download failed %d times in a row. %d of %d files arrived and are kept: the next start goes "
            "on from there.\n%s" % (st["fails"], st["files"], total_n, st["err"].strip()[-1500:]))
    return st["files"]


def _tidy_packs(base):
    """After a batched download: one index over its many packs keeps git fast, and the automatic repack that would
    rewrite the whole patch once there are 50 packs is switched off for this clone."""
    _git(base, ["config", "gc.autoPackLimit", "0"])
    _git(base, ["multi-pack-index", "write"], timeout=600)


def _release_download(base, oids, prog):
    """release_files.fetch -- THE FILES, FROM A RELEASE. Returns the object ids it brought; every trouble but Cancel
    and a full disk is logged and left to the batches."""
    try:
        return release_files.fetch(base, oids, prog=prog, log=_log)
    except release_files.Cancelled:
        raise Cancelled("The update was cancelled.")
    except release_files.DiskFull as e:
        raise subprocess.CalledProcessError(1, ["git", "-C", base, "fetch", "origin"], "",
                                            "error: not enough free disk space for the update: %s" % e)
    except release_files.Unavailable as e:
        _log("[update] no release to download from (%s): git brings the files" % e)
    except Exception as e:
        _log("[update] the release download stopped (%s: %s): git brings the files" % (type(e).__name__, e))
    return set()


def _download_files(base, commit, prog, show):
    """commit's missing files, when there are any: from the newest release, then in git's batches whatever it did not
    have. Returns how many arrived."""
    oids = missing_files(base, commit)
    if not oids:
        if prog.listed("files"):                # an update was announced: its row says why nothing downloaded
            prog.step("files", "skip" if oids is None else "ok", "" if oids is None else "nothing missing")
        return 0
    show()
    t0 = time.monotonic()
    prog.step("files", "run", "%d file(s)" % len(oids))
    prog.set(phase="Preparing the download", detail="", done=0, total=0, cancellable=True, unit="")
    n = 0
    if release_files is not None:
        prog.set(unit="bytes")
        got = _release_download(base, oids, prog)
        if got:
            n += len(got)
            left = missing_files(base, commit)
            oids = left if left is not None else [o for o in oids if o not in got]
    if oids:
        n += fetch_files(base, oids, prog, sizes=github_sizes(base, commit))
    prog.set(phase="Putting the download together", detail="", done=0, total=0, cancellable=False, unit="")
    _tidy_packs(base)
    prog.stats["download"] = "%d file(s) in %s" % (n, duration(time.monotonic() - t0))
    prog.step("files", "ok", "%d file(s)" % n)
    return n


# ------------------------------------------------------------------------------------------------ the steps
class _Plan:
    """What the remote has and the checkout lacks, decided before any window."""

    def __init__(self):
        self.remote = "origin"
        self.branch = "main"
        self.remote_sha = None
        self.local = None              # the remote's commit as this clone last saw it (what the checkout has)
        self.need_fetch = False
        self.target = None             # the commit the checkout should end on (the upstream, after a fetch)
        self.lfs = []                  # missing LFS objects of target (known before the fetch only if no fetch)
        self.checkout_changes = False

    def anything_new(self):
        return self.need_fetch or bool(self.lfs) or self.checkout_changes


def _plan(base, dev):
    """Ask the remote. Returns (plan, failed CompletedProcess or None)."""
    p = _Plan()
    if dev:
        up = _upstream(base)
        if up is None:
            return None, None              # no upstream: today's pull says so itself
        p.remote, p.branch = up
    p.remote_sha, r = _ls_remote(base, p.remote, p.branch)
    if p.remote_sha is None:
        return None, r
    local = p.local = _rev(base, "refs/remotes/%s/%s" % (p.remote, p.branch))
    p.need_fetch = p.remote_sha != local
    if not p.need_fetch:
        p.target = local
        if dev:
            anc = _git(base, ["merge-base", "--is-ancestor", local, "HEAD"])
            p.checkout_changes = anc.returncode == 1
        else:
            p.checkout_changes = _rev(base, "HEAD") != local
        # The LFS objects are looked for only when the checkout is about to change: reading every pointer costs a
        # moment on each launch, and a launch with nothing new does what it always did (a missing object is then
        # fetched by git-lfs's own checkout filter, silently, as before).
        if p.checkout_changes and lfs_available(base):
            p.lfs = lfs_missing(base, local)
    return p, None


def _short(sha):
    return (sha or "")[:7] or "?"


# ------------------------------------------------------------------------------------------------------------ THE INDEX
# A player's report, 2026-12-12 20:33 (Berg, 2026-12-13 14:18: "I need this fixed"): 'FAILED at "Put the files in
# place" -- Bad signature 0x00000000 / error: bad signature 0x00000000 / fatal: index file corrupt', from "git reset
# --hard origin/main", on a checkout that was up to date -- and the reset runs at every start, so the launcher never
# started again ("The launcher does not start on an old checkout"). .git/index is git's cache of the checkout: which
# blob each file holds, with its size and time. A PC that stops while git writes it (a crash, a power cut, a forced
# shutdown during an update) can leave the file at its length but full of zeros: Windows keeps the size before the
# bytes. It holds nothing the commit does not, and "reset --hard" writes a new one from origin/main. So:
#   * before the reset, an index whose first bytes are not git's "DIRC" (or shorter than its 12-byte header) is moved
#     aside;
#   * a reset that still fails is asked why: "git ls-files" reads the whole index and nothing else, so when it fails
#     too, and says "index" (bad index version, unknown index entry format, ...), the index is moved aside and the reset
#     runs once more. Any other failure (a file Windows will not let go, another git at work: index.lock) is left as it
#     was, for the hints below.
# Moved aside, not deleted: .git/index.corrupt-<UTC time>, beside it (an older such copy goes, so they cannot pile
# up). Without an index the reset writes every file of the commit again: slower once (a few minutes on a slow disk),
# the same files in the end.
def _index_file(base):
    """The checkout's index (git rev-parse --git-path index: git reads no index for that), or None."""
    r = _git(base, ["rev-parse", "--git-path", "index"])
    p = r.stdout.strip() if r.returncode == 0 else ""
    if not p:
        return None
    return os.path.normpath(p if os.path.isabs(p) else os.path.join(base, p))


def _index_header_bad(path):
    """Why the index at path cannot be git's (a reason), or None: absent, unreadable or a git header."""
    try:
        with open(path, "rb") as f:
            head = f.read(12)
    except OSError:
        return None
    if len(head) < 12:
        return "%d bytes, shorter than an index header" % len(head)
    if head[:4] != b"DIRC":
        return "bad signature 0x%s" % head[:4].hex()
    return None


def _set_index_aside(path, why):
    """Moves a corrupt index aside (.git/index.corrupt-<UTC>, the newest one only); True when it is gone."""
    for old in os.listdir(os.path.dirname(path)):
        if old.startswith("index.corrupt-"):
            try:
                os.remove(os.path.join(os.path.dirname(path), old))     # git's own cache, a copy of nothing
            except OSError:
                pass
    aside = path + ".corrupt-" + time.strftime("%Y%m%d-%H%M%S", time.gmtime())
    try:
        os.replace(path, aside)
    except OSError as e:
        _log("[update] the checkout's index (.git/index) is corrupt (%s) and could not be moved aside: %s" % (why, e))
        return False
    _log("[update] the checkout's index (.git/index) was corrupt (%s) -- moved aside to %s; the reset writes a new one "
         "from the commit (a PC that stopped while git wrote it leaves such a file)" % (why, os.path.basename(aside)))
    return True


def _reset_hard(base, ref="origin/main"):
    """git reset --hard <ref>, which a corrupt index cannot stop (THE INDEX above). The CompletedProcess."""
    path = _index_file(base)
    why = _index_header_bad(path) if path else None
    if why:
        _set_index_aside(path, why)
    r = _git(base, ["reset", "--hard", ref])
    if r.returncode and path and os.path.isfile(path):
        # reads every entry of the index, prints at most one line
        probe = _git(base, ["ls-files", "--stage", "--", ".gitattributes"])
        said = [ln.strip() for ln in (probe.stderr or "").splitlines() if "index" in ln.lower()]
        if probe.returncode and said and _set_index_aside(path, said[0]):
            r = _git(base, ["reset", "--hard", ref])
    return r


def _steps_player(base, plan, prog, show):
    """Without a DevToken: today's fetch / reset --hard / clean / pull, every failure raised -- the fetch now the
    history only, and the files in batches after it (THE FILES, IN BATCHES)."""
    if plan is not None and plan.need_fetch:
        show()
        prog.step("history", "run")
        prog.set(phase="Downloading the update's history", detail="", done=0, total=0, cancellable=True, unit="")
        _check(_stream(base, NET + ["-c", "fetch.unpackLimit=1", "fetch", "--filter=blob:none", "--progress",
                                    "origin"], prog, _git_progress_feeder(prog, "Downloading the update's history")))
        plan.target = _rev(base, "refs/remotes/origin/main")
        prog.step("history", "ok", "commit %s" % _short(plan.target))
        if plan.target and lfs_available(base):
            plan.lfs = lfs_missing(base, plan.target)
    # The files the commit needs: after the fetch above, or left over from a start whose download stopped halfway.
    target = (plan.target if plan is not None else None) or _rev(base, "refs/remotes/origin/main")
    if target:
        _download_files(base, target, prog, show)
    if plan is not None and plan.lfs:
        show()
        prog.step("lfs", "run", "%s MB" % mb(sum(s for _o, s, _p in plan.lfs)))
        _check(_lfs_fetch(base, "origin", plan.target, plan.lfs, prog))
        prog.step("lfs", "ok")
    if plan is not None and plan.anything_new():
        show()
    prog.step("place", "run")
    prog.set(phase="Putting the files in place", detail="", done=0, total=0, cancellable=False, unit="")
    _check(_reset_hard(base, "origin/main"))
    left = _clean(base)
    if _upstream(base) is None:
        # a checkout whose origin was put back has lost its branch's link to it too, and "git pull" needs one
        _git(base, ["branch", "--set-upstream-to=origin/main"])
    r = _git(base, ["pull"])
    if r.returncode:
        raise subprocess.CalledProcessError(r.returncode, r.args, r.stdout, r.stderr)
    prog.step("place", "ok", "commit %s" % _short(_rev(base, "HEAD")) + (
        "; %d old folder%s left, Windows would not remove %s" % (len(left), "" if len(left) == 1 else "s",
                                                                 "it" if len(left) == 1 else "them") if left else ""))
    return r


# ------------------------------------------------------------------------------------------------------------ CLEAN
# A player's report, 2026-11-28 14:15: "git clean -fd -e Json -> exit 1", every line of it "warning: failed to remove
# GameVersions/Bros 1.40 (Ywach release patch)/Script/...: Permission denied" -- an old version's folder, in a
# checkout under OneDrive, that Windows would not let go of. The reset had already put every file of the commit in
# place, so the update stopped over files that are not part of the patch. Now such a path is let go when it lies in
# a GameVersions folder the commit does not have: no version of this commit reads from it (it is installed only if
# the player picks it in the version list, which lists every folder there). A path anywhere else, or any line of
# another kind, fails as before: an old file left inside a version of the commit, or inside launcher/, is exactly what
# the clean is there to remove.
_CLEAN_FAILED = re.compile(r"^warning: failed to remove (.+?): ([^:]+)$")


def _clean_leftovers(base, stderr):
    """The GameVersions folders git clean's stderr says it could not empty, when every line is such a warning and
    every path lies in a folder under GameVersions/ the commit does not have; None when anything else is there."""
    lines = [ln.strip() for ln in _decode(stderr).replace("\r", "\n").splitlines() if ln.strip()]
    if not lines:
        return None
    paths = []
    for ln in lines:
        m = _CLEAN_FAILED.match(ln)
        if not m:
            return None
        p = m.group(1).strip()
        if len(p) >= 2 and p[0] == p[-1] == '"':            # quoted by git despite core.quotePath=false
            return None
        paths.append(p.replace("\\", "/"))
    r = _git(base, ["-c", "core.quotePath=false", "ls-tree", "--name-only", "HEAD", "GameVersions/"])
    if r.returncode:
        return None
    have = set(x.strip().split("/", 1)[-1] for x in r.stdout.splitlines() if x.strip())
    left = set()
    for p in paths:
        parts = [x for x in p.split("/") if x]
        if len(parts) < 2 or parts[0] != "GameVersions" or parts[1] in have or parts[1] in (".", ".."):
            return None
        left.add("GameVersions/" + parts[1])
    return sorted(left)


def _clean(base):
    """git clean -fd -e Json (English messages, raw paths); the old version folders it could not remove (logged), or
    CalledProcessError as before."""
    r = _git(base, ["-c", "core.quotePath=false", "clean", "-fd", "-e", "Json"],
             env={"LC_ALL": "C", "LANG": "C", "LANGUAGE": "C"})
    if not r.returncode:
        return []
    left = _clean_leftovers(base, r.stderr)
    if left is None:
        raise subprocess.CalledProcessError(r.returncode, r.args, r.stdout, r.stderr)
    for d in left:
        _log("[update] left in place: %s -- an old version's folder, not part of this commit; Windows would not let "
             "git remove it (an antivirus, OneDrive or an open window can hold it). The update goes on; the folder "
             "still shows in the version list until it is deleted by hand." % d)
    return left


def _steps_dev(base, plan, prog, show):
    """With a DevToken: today's pull; a fetch and the LFS objects ahead of it only to show their progress. Nothing
    here raises: a failed step is left for the pull, whose refusal is returned."""
    if plan is not None and plan.need_fetch:
        show()
        prog.step("history", "run")
        prog.set(phase="Downloading the update", detail="", done=0, total=0, cancellable=True, unit="")
        f = _stream(base, ["-c", "fetch.unpackLimit=1", "fetch", "--progress", plan.remote], prog,
                    _git_progress_feeder(prog))
        if f.returncode == 0:
            plan.target = _rev(base, "refs/remotes/%s/%s" % (plan.remote, plan.branch))
            prog.step("history", "ok", "commit %s" % _short(plan.target))
            if plan.target and lfs_available(base):
                plan.lfs = lfs_missing(base, plan.target)
            anc = _git(base, ["merge-base", "--is-ancestor", plan.target, "HEAD"]) if plan.target else None
            plan.checkout_changes = bool(anc is not None and anc.returncode == 1)
        else:
            prog.step("history", "fail", "left to the pull")
    if plan is not None and plan.lfs and plan.target:
        show()
        prog.step("lfs", "run", "%s MB" % mb(sum(s for _o, s, _p in plan.lfs)))
        lf = _lfs_fetch(base, plan.remote, plan.target, plan.lfs, prog)
        prog.step("lfs", "ok" if lf.returncode == 0 else "fail")
    if plan is not None and plan.anything_new():
        show()
    prog.step("place", "run")
    prog.set(phase="Updating the files", detail="", done=0, total=0, cancellable=False, unit="")
    r = _git(base, ["pull"])
    if r.returncode:
        _log("[git] pull refused, continuing on the local tree (dev mode): " + (r.stderr or r.stdout).strip())
        prog.stats["outcome"] = "refused"
        prog.step("place", "fail", "refused: the local tree is kept")
    else:
        prog.step("place", "ok")
    return r


def _cancelled_result(dev, base):
    cmd = ["git", "-C", base, "pull"]
    text = "error: the update was cancelled before it finished"
    if dev:
        _log("[git] pull refused, continuing on the local tree (dev mode): " + text)
        return subprocess.CompletedProcess(cmd, 1, "", text + "; the launch goes on with the local tree")
    raise subprocess.CalledProcessError(1, cmd, "", text + "; the game is not started without it")


def _download_size(base, plan):
    """(bytes, exact) of what is about to be downloaded, or None when it cannot be told (nothing is asked then)."""
    if plan.need_fetch:
        return size_read(base, plan.remote, plan.remote_sha, plan.local)
    if plan.lfs:
        return sum(s for _o, s, _p in plan.lfs), True
    return None


def _size_words(size):
    n, exact = size
    return "%s%s" % ("" if n < 1e6 else "about " if exact else "up to ", gb(n))


def _confirm(size, dev, parent, title):
    """The question before a download, as a message box (when there is no window): True = download it."""
    return _box("ask", title, "An update is available.\n\nDownload size: %s\n\nOK downloads it now. Cancel %s"
                % (_size_words(size),
                   "skips it: the launch goes on with the local tree." if dev else
                   "closes the launcher: the game does not start without the update."), parent)


# ------------------------------------------------------------------------------------------------ the big files
class _BigFilesFailed(Exception):
    """The update's big files could not be put together (launcher/bigfiles.py). .result: git's result of the update."""

    def __init__(self, text, result=None):
        Exception.__init__(self, text)
        self.result = result


def _bigfiles_module():
    try:
        from launcher import bigfiles as bf
        return bf
    except Exception:
        pass
    try:
        import bigfiles as bf               # run as a script from launcher/
        return bf
    except Exception:
        return None


def _assemble_big_files(base, prog, bf=None):
    """The files the update ships in parts (launcher/bigfiles.py), put together in this window, so that the launcher's
    own call after the update finds nothing to do. Nothing to do (no manifest: the dev repository; everything in
    place): nothing shown. A failure raises _BigFilesFailed."""
    bf = bf or _bigfiles_module()
    if bf is None:
        return 0
    if os.environ.get(_BIG_FILES_SHOWN_ENV):
        # The launcher that ran the update showed why they could not be put together, and the player closed that
        # screen: this launcher (its restart after the update) leaves them to its own call, as before 2026-11-28.
        _log("[update] the big files are left to the launcher's own call (their failure was shown before the "
             "restart)")
        return 0
    try:
        todo = bf.pending(base)
    except Exception as e:
        prog.step("big", "fail")
        raise _BigFilesFailed(str(e) or repr(e))
    if not todo:
        return 0
    total = sum(e["size"] for e in todo)
    prog.want_show.set()
    prog.step("big", "run", "%d file(s)" % len(todo))
    prog.set(phase="Assembling the big files", detail="0.0 of %s MB" % mb(total), done=0, total=total,
             cancellable=False, unit="bytes")
    try:
        n = bf.ensure(base, lambda done: prog.set(done=done, detail="%s of %s MB" % (mb(done), mb(total))))
    except Exception as e:
        prog.step("big", "fail")
        raise _BigFilesFailed(str(e) or repr(e))
    _log("[update] %d big file(s) put together (%s MB)" % (n, mb(total)))
    prog.step("big", "ok", "%d file(s)" % n)
    return n


# ------------------------------------------------------------------------------------------------ pull
_FAILURE_ON_SCREEN = {"shown": False}     # a failure the window showed and the player closed: not shown again
_BIG_FILES_SHOWN_ENV = "BROS_BIGFILES_FAILURE_SHOWN"    # the start's window showed the big files' failure (below)


def failure_shown():
    """True, once, after pull() raised a failure that its window had shown and the player closed: the caller says
    nothing more about it (launch()'s "Launch Error"; the start's "Update failed" box is left out by show_error())."""
    if _FAILURE_ON_SCREEN["shown"]:
        _FAILURE_ON_SCREEN["shown"] = False
        return True
    return False


def _update_job(base, dev, prog, first):
    """The update, on the window's worker thread (and again on Try again). Returns git's last result; raises what the
    steps raise (Cancelled, subprocess.CalledProcessError, ...), SystemExit when a player says no to the download,
    _BigFilesFailed when the big files could not be put together."""
    prog.show_at = time.monotonic() + SHOW_DELAY        # a slow check opens the window
    _git(base, ["config", "core.longpaths", "true"])
    if not dev and ensure_origin(base):
        _log("[update] this checkout had no origin: it points at %s again" % PUBLIC_REPO_URL)
    prog.step("check", "run")
    prog.set(phase="Checking for updates", detail="Asking GitHub for the newest version", done=0, total=0,
             cancellable=False, unit="")
    plan, failed = _plan(base, dev)
    if plan is None and not dev and failed is not None:
        # The remote did not answer: for a player that is today's failed fetch.
        prog.step("check", "fail", "no answer from GitHub")
        raise subprocess.CalledProcessError(failed.returncode, failed.args, failed.stdout, failed.stderr)
    steps = _steps_dev if dev else _steps_player
    head = _rev(base, "HEAD")
    if plan is None or not plan.anything_new():
        # Nothing the checkout lacks: the steps run as before, and the window opens only if one of them needs it
        # (files a stopped download left missing, big files not in place) or they take longer than QUIET_DELAY.
        prog.show_at = time.monotonic() + QUIET_DELAY
        prog.stats["new"] = False
        prog.step("check", "ok", "up to date" if plan is not None else "no upstream")
        prog.stats["commits"] = "this checkout %s, nothing new" % _short(head)
        r = steps(base, plan, prog, prog.want_show.set)
    else:
        prog.stats["new"] = True
        prog.stats["commits"] = "this checkout %s -> GitHub %s" % (_short(head), _short(plan.remote_sha))
        prog.step("check", "ok", "new version %s" % _short(plan.remote_sha))
        for k in (("history", "lfs", "place") if dev else ("history", "files", "lfs", "place")):
            if (k != "history" or plan.need_fetch) and (k != "lfs" or plan.lfs):
                prog.step(k)
        prog.want_show.set()
        if first:                       # Try again does not ask again: the answer was yes
            try:
                size = _download_size(base, plan)
            except Exception:           # the question is an extra: whatever goes wrong with it, the update goes on
                size = None
            if size is not None:
                prog.stats["size"] = _size_words(size)
                if not prog.ask(size):
                    _log("[update] the download was declined (%s)" % _size_words(size))
                    if dev:
                        prog.stats["outcome"] = "skipped"
                        return _cancelled_result(dev, base)
                    raise SystemExit(0)     # a player said no: the launcher closes, as the question told
        r = steps(base, plan, prog, prog.want_show.set)
    if not dev:
        try:
            _assemble_big_files(base, prog)
        except _BigFilesFailed as e:
            e.result = r
            raise
    return r


def _pull_plain(base_dir, dev, prog, parent, title):
    """pull() with no window (no tkinter, no display): every step as before, the question as a message box."""
    _git(base_dir, ["config", "core.longpaths", "true"])
    if not dev and ensure_origin(base_dir):
        _log("[update] this checkout had no origin: it points at %s again" % PUBLIC_REPO_URL)
    plan, failed = _plan(base_dir, dev)
    if plan is None and not dev and failed is not None:
        raise subprocess.CalledProcessError(failed.returncode, failed.args, failed.stdout, failed.stderr)
    steps = _steps_dev if dev else _steps_player
    if plan is not None and plan.anything_new():
        try:
            size = _download_size(base_dir, plan)
        except Exception:
            size = None
        if size is not None and not _confirm(size, dev, parent, title):
            if dev:
                return _cancelled_result(dev, base_dir)
            raise SystemExit(0)
    try:
        return steps(base_dir, plan, prog, lambda: None)
    except Cancelled:
        return _cancelled_result(dev, base_dir)


def pull(base_dir, parent=None, title=None):
    """The update before a launch -- see the module's docstring. parent: the caller's Tk window, if it has one (the
    update window is then modal over it); without one the window is the process's own, shown only if needed."""
    dev = is_dev(base_dir)
    title = title or "Bleach Rebirth of Souls: update"
    _LOG.open()
    _log("[update] %s checkout, update window %s, Python %s, %s" % (
        "a developer's" if dev else "a player's", WINDOW_VERSION, platform.python_version(),
        os.path.basename(sys.executable or "?")), echo=False)
    _FAILURE_ON_SCREEN["shown"] = False
    prog = Progress()
    prog.use_steps(DEV_STEPS if dev else PLAYER_STEPS)
    win = _Window(parent, title, prog)
    if not win.ok:
        return _pull_plain(base_dir, dev, prog, parent, title)
    return win.run_update(lambda first: _update_job(base_dir, dev, prog, first), dev, base_dir)


# ------------------------------------------------------------------------------------------------ the window
def _dpi_aware():
    if sys.platform != "win32":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass


def duration(s):
    s = int(max(0, s))
    if s < 60:
        return "%d s" % s
    if s < 3600:
        return "%d min %02d s" % (s // 60, s % 60)
    return "%d h %02d min" % (s // 3600, (s % 3600) // 60)


def rate_words(bps):
    """A download speed: "0.5 MB/s", "12 MB/s", "350 KB/s"."""
    if bps >= 10e6:
        return "%d MB/s" % round(bps / 1e6)
    if bps >= 1e6:
        return "%.1f MB/s" % (bps / 1e6)
    return "%d KB/s" % max(1, round(bps / 1e3))


def eta_words(s):
    if s < 60:
        return "less than a minute left"
    if s < 3600:
        return "about %d min left" % max(1, round(s / 60))
    return "about %d h %02d min left" % (s // 3600, (s % 3600) // 60)


def mask(text):
    """The Windows user's own folder and name out of a text meant for others (the installer's rule)."""
    home = os.path.expanduser("~")
    out = text
    if home and len(home) > 3:
        for h in {home, home.replace("\\", "/")}:
            out = re.sub(re.escape(h), "%USERPROFILE%", out, flags=re.I)
    user = os.environ.get("USERNAME") or os.environ.get("USER") or ""
    if len(user) >= 3:
        out = re.sub(r"(?<![\w])%s(?![\w])" % re.escape(user), "<user>", out, flags=re.I)
    return out


# What went wrong, in plain words: the installer's hints, said for an update.
HINTS = [
    (r"could not run git|git could not be run",
     "Windows cannot find Git, which the launcher updates with. Run InstallerWindows.bat again: it installs Git when "
     "it is missing and updates the patch folder in place, keeping your settings. Or install Git from "
     "https://git-scm.com/download/win, then start the launcher again."),
    (r"no space left|not enough (free )?(disk )?space|disk is full|there is not enough space",
     "The disk is full. Free some space on it, then press Try again."),
    (r"filename too long|path too long",
     "A path is too long for Windows. Move the patch folder somewhere shorter, such as C:\\Games, and start the "
     "launcher from there."),
    (r"index file corrupt|bad signature 0x|bad index (file|version)|index file smaller than expected|"
     r"unknown index entry format",
     "The patch folder's git index (the hidden file .git\\index inside the BROS-Patch folder) is damaged, usually "
     "after the PC stopped during an update, and the launcher could not replace it. Close the launcher, delete that "
     "one file (git makes a new one), then start the launcher again."),
    (r"index\.lock|\.lock': file exists|another git process",
     "Another program is using the patch folder: close every other launcher window and the installer, then press Try "
     "again."),
    (r"permission denied|access is denied|unable to create|could not lock config|operation not permitted|"
     r"cannot write|read-only",
     "Windows refused to write into the patch folder: an antivirus may be blocking it, or another launcher window is "
     "still open. Close the other windows, then press Try again."),
    (r"dubious ownership|safe\.directory",
     "The patch folder belongs to another Windows user (it was made as administrator, for one). Run the installer "
     "again into a folder of your own."),
    (r"certificate|issuer|self.signed|sec_e_untrusted_root|ssl certificate",
     "A secure connection to GitHub could not be made: something on the PC (an antivirus' web shield, a company "
     "proxy) is checking the connection in between, or the PC's date and time are wrong. Pause the web shield for "
     "the update, or check the clock."),
    (r"could not resolve host|getaddrinfo|name or service not known|no such host|failed to connect|"
     r"couldn't connect|connection refused|network is unreachable|urlopen error|could not reach|no answer from git",
     "Your PC could not reach GitHub. Check the internet connection; if it works for other sites, a VPN, a firewall "
     "or an antivirus may be blocking GitHub."),
    (r"early eof|unexpected disconnect|connection reset|connection was reset|timed out|timeout|the connection "
     r"dropped|crawled|rpc failed|failed \d+ times in a row|remote end hung up|incomplete|http/2 stream|ssl_read|"
     r"recv failure|schannel",
     "The connection to GitHub kept dropping. Everything that arrived is kept: press Try again to continue where it "
     "stopped."),
    (r"big files|could not be put together|do not give the file",
     "The update's big files could not be put together. Check the free space on this disk, then press Try again."),
]


def hint_for(text):
    t = (text or "").lower()
    for pat, words in HINTS:
        if re.search(pat, t):
            return words
    return ("Press Copy report and paste it in the patch's Discord: it says what happened, without your Windows "
            "user name.")


_GIT_VERSION = []


def _git_version():
    if not _GIT_VERSION:
        try:
            r = subprocess.run(["git", "--version"], capture_output=True, timeout=15, **_NO_WINDOW)
            _GIT_VERSION.append(_decode(r.stdout).strip() or "git did not answer")
        except Exception as e:
            _GIT_VERSION.append("git could not be run (%s)" % e)
    return _GIT_VERSION[0]


def _describe(e):
    """An exception the update ended on -> (what, detail): one line for people, the rest for the report."""
    if isinstance(e, _BigFilesFailed):
        return "The update's big files could not be put together", str(e)
    if isinstance(e, subprocess.CalledProcessError):
        err = _decode(getattr(e, "stderr", "") or "") or _decode(getattr(e, "output", "") or "")
        lines = [ln.strip() for ln in err.replace("\r", "\n").splitlines() if ln.strip()]
        said = [ln for ln in lines if ln.lower().startswith(("error:", "fatal:"))]
        what = (said[0] if said else lines[-1] if lines else "git ended with exit code %s" % e.returncode)
        what = re.sub(r"^(error|fatal):\s*", "", what, flags=re.I)
        return what[:1].upper() + what[1:300], err
    return "%s: %s" % (type(e).__name__, e), "".join(traceback.format_exception(type(e), e, e.__traceback__))


def _report_text(prog, dev, base, outcome=None, lines=40):
    """The report for Copy report: outcome = (result line, detail, hint), or None while the update runs."""
    out = ["ReBalance of Souls update report -- %s (update window %s)" % (time.strftime("%Y-%m-%d %H:%M"),
                                                                         WINDOW_VERSION)]
    if outcome:
        out.append("Result:   %s" % outcome[0])
        for ln in (outcome[1] or "").strip().splitlines()[-8:]:
            out.append("    " + ln)
        if outcome[2]:
            out.append("Hint:     %s" % outcome[2])
    else:
        out.append("Result:   still running (%s)" % prog.snapshot()[0])
    out.append("Windows:  %s" % platform.platform())
    out.append("Python:   %s (%s)" % (platform.python_version(), os.path.basename(sys.executable or "?")))
    out.append("Git:      %s" % _git_version())
    if GIT_FOUND["path"]:
        out.append("          not on the PATH Windows gave the launcher: found by %s, %s, and used from there"
                   % (GIT_FOUND["how"], GIT_FOUND["path"]))
    out.append("Folder:   %s (%s)" % (base, "a developer's checkout" if dev else "a player's checkout"))
    try:
        out.append("Disk:     %s free" % gb(shutil.disk_usage(base).free))
    except OSError:
        pass
    for key, label in (("commits", "Commits:"), ("size", "Size:"), ("download", "Download:")):
        if key in prog.stats:
            out.append("%-9s %s" % (label, prog.stats[key]))
    steps = prog.view()["steps"]
    if steps:
        out.append("Steps:    " + "; ".join("%s %s%s" % (t, s, (" (%s)" % n) if n else "") for _k, t, s, n in steps))
    out.append("Log (%s), last %d lines:" % (_LOG.path or "not written", lines))
    out.extend("    " + ln for ln in _LOG.tail(lines))
    return mask("\n".join(out))


def open_folder(path):
    try:
        if sys.platform == "win32":
            os.startfile(path)
        else:
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def _drain(q):
    try:
        while True:
            q.get_nowait()
    except queue.Empty:
        pass


class _Window:
    """The update window, the installer's kind (THE WINDOW in the docstring): the screens progress, question, failed
    and stopped; the worker never touches it. run_update() is pull()'s; run() is the plain bar launcher/bigfiles.py's
    ensure_shown() opens (_Window(parent, title, Progress()), .ok, .show_now(), .run(work))."""

    def __init__(self, parent, title, prog):
        self.prog = prog
        self.ok = False
        self.parent = parent
        self.shown = False
        self.anim = 0
        self.screen = None
        self.log_open = False
        self.th = None
        self.box = {}
        self.final = None
        self.poll_id = None
        self.job = None
        self.dev = False
        self.base = None
        self.first = True
        self.done_text = None
        self.done_color = OK_GREEN
        self.outcome = None
        self.t_start = time.monotonic()
        self.row_keys = []
        self.step_rows = {}
        self.afters = []                # the timers this window set (cancelled when it closes)
        self.top = None
        try:
            import tkinter as tk
            self.tk = tk
            if parent is None:
                _dpi_aware()
                self.top = tk.Tk()
            else:
                self.top = tk.Toplevel(parent)
            self.top.withdraw()
            self._build(title)
            self.ok = True
        except Exception as e:
            _LOG.write("[update] no window (%s: %s): the update runs without one" % (type(e).__name__, e))
            self.ok = False
            try:
                if self.top is not None:
                    self.top.destroy()
            except Exception:
                pass
            self.top = None

    # ---- the frame every screen shares
    def _build(self, title):
        tk = self.tk
        t = self.top
        t.title(title)
        t.configure(bg=BG)
        t.resizable(False, False)
        try:                              # the launcher's icon (launcher/app_icon.py: the game's logo unless changed)
            base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            try:
                from launcher import app_icon
            except Exception:
                app_icon = None
            if app_icon is not None:
                app_icon.apply_to(t, base)
            else:
                ico = os.path.join(base, "ressources", "taskbar.ico")
                if sys.platform == "win32" and os.path.exists(ico):
                    t.iconbitmap(ico)
        except Exception:
            pass
        try:
            self.scale = max(1.0, float(t.winfo_fpixels("1i")) / 96.0)
        except Exception:
            self.scale = 1.0
        s = self.scale
        self.F = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"
        self.MONO = "Consolas" if sys.platform == "win32" else "DejaVu Sans Mono"
        self.W = int(520 * s)
        outer = tk.Frame(t, bg=BG, padx=int(24 * s), pady=int(18 * s))
        outer.pack(fill="both", expand=True)
        head = tk.Frame(outer, bg=BG)
        head.pack(fill="x")
        tk.Label(head, text="ReBalance of Souls", font=(self.F, 16, "bold"), bg=BG, fg=GOLD).pack(side="left")
        tk.Label(head, text="  update", font=(self.F, 11), bg=BG, fg=MUTED).pack(side="left", pady=(6, 0))
        tk.Frame(outer, bg=BORDER, height=1).pack(fill="x", pady=(10, 12))
        self.body = tk.Frame(outer, bg=BG)
        self.body.pack(fill="both", expand=True)
        self.foot = tk.Frame(outer, bg=BG)
        self.foot.pack(fill="x", pady=(14, 0))
        t.protocol("WM_DELETE_WINDOW", self._on_close)
        if self.parent is None:
            # pythonw has no console: an error inside the window goes to the log instead of nowhere
            t.report_callback_exception = lambda typ, val, tb: _LOG.write(
                "window error:\n" + "".join(traceback.format_exception(typ, val, tb)).rstrip())

    def _after(self, ms, fn):
        """top.after(), remembered: _finish() cancels what has not fired yet."""
        i = self.top.after(ms, fn)
        self.afters.append(i)
        if len(self.afters) > 50:
            del self.afters[:-50]
        return i

    def _clear(self):
        for w in list(self.body.winfo_children()) + list(self.foot.winfo_children()):
            w.destroy()
        self.step_rows, self.row_keys, self.steps_frame, self.txt = {}, [], None, None
        self.tk.Frame(self.body, bg=BG, width=self.W + 2, height=1).pack(anchor="w")   # every screen: the bar's

    def _button(self, parent, text, cmd, primary=False, side="right"):
        tk = self.tk
        bg, hov, fg = (GOLD, GOLD_HOVER, "#24122c") if primary else (BTN_BG, BTN_HOVER, TEXT)
        b = tk.Button(parent, text=text, command=cmd, font=(self.F, 10, "bold" if primary else "normal"), bg=bg,
                      fg=fg, activebackground=hov, activeforeground=fg, relief="flat", bd=0,
                      padx=int(16 * self.scale), pady=int(6 * self.scale), cursor="hand2", highlightthickness=0)
        b.bind("<Enter>", lambda _e: b.config(bg=hov) if str(b["state"]) == "normal" else None)
        b.bind("<Leave>", lambda _e: b.config(bg=bg))
        b.pack(side=side, padx=(int(8 * self.scale), 0) if side == "right" else (0, int(8 * self.scale)))
        return b

    def _label(self, parent, text, size=10, fg=TEXT, bold=False, wrap=True, indent=0, **pack):
        """A left-aligned label; wrapped at the window's width, less indent (a panel's padding) when inside one."""
        tk = self.tk
        lab = tk.Label(parent, text=text, font=(self.F, size, "bold" if bold else "normal"), bg=parent["bg"], fg=fg,
                       justify="left", anchor="w",
                       wraplength=(self.W - int(10 * self.scale) - indent) if wrap else 0)
        lab.pack(fill="x", **pack)
        return lab

    def _left_buttons(self):
        self.btn_report = self._button(self.foot, "Copy report", self._copy_report, side="left")
        self._button(self.foot, "Open log folder", lambda: open_folder(log_dir()), side="left")

    # ---- screen: the steps and the bar
    def _screen_progress(self):
        tk = self.tk
        s = self.scale
        self._clear()
        self.screen = "progress"
        self.lab_head = self._label(self.body, "", 13, bold=True, pady=(0, 8))
        if self.job is not None:
            self.steps_frame = tk.Frame(self.body, bg=PANEL, padx=int(14 * s), pady=int(10 * s),
                                        highlightthickness=1, highlightbackground=BORDER)
            self.steps_frame.pack(fill="x")
        self.lab_phase = self._label(self.body, "", 10, bold=True, pady=(12, 4))
        self.BW, self.BH = self.W, int(12 * s)
        self.bar = tk.Canvas(self.body, width=self.BW, height=self.BH, bg=PANEL, highlightthickness=1,
                             highlightbackground=BORDER, bd=0)
        self.bar.pack(anchor="w")
        self.fill = self.bar.create_rectangle(0, 0, 0, self.BH, fill=GOLD, width=0)
        row = tk.Frame(self.body, bg=BG)
        row.pack(fill="x", pady=(4, 0))
        self.lab_detail = tk.Label(row, text="", font=(self.F, 9), bg=BG, fg=MUTED, anchor="w")
        self.lab_detail.pack(side="left")
        self.lab_pct = tk.Label(row, text="", font=(self.F, 9), bg=BG, fg=MUTED, anchor="e")
        self.lab_pct.pack(side="right")
        self.btn_cancel = None
        if self.job is None:
            return
        logf = tk.Frame(self.body, bg=BG)
        logf.pack(fill="both", expand=True, pady=(10, 0))
        self.btn_log = tk.Button(logf, text=u"\u25b8 Details", command=self._toggle_log, font=(self.F, 9), bg=BG,
                                 fg=MUTED, activebackground=BG, activeforeground=TEXT, relief="flat", bd=0,
                                 cursor="hand2", highlightthickness=0)
        self.btn_log.pack(anchor="w")
        self.txt = tk.Text(logf, width=1, height=10, bg=PANEL, fg=MUTED, insertbackground=TEXT, relief="flat",
                           font=(self.MONO, 8), wrap="word", highlightthickness=1, highlightbackground=BORDER)
        _drain(_LOG.q)                              # what is already in tail() is not added twice
        for ln in _LOG.tail(300):
            self.txt.insert("end", ln + "\n")
        self.txt.config(state="disabled")
        if self.log_open:
            self.txt.pack(fill="both", expand=True, pady=(4, 0))
            self.txt.see("end")
        self.btn_cancel = self._button(self.foot, "Cancel", self._cancel)
        self._left_buttons()

    def _toggle_log(self):
        if self.screen != "progress" or self.txt is None:
            return
        self.log_open = not self.log_open
        if self.log_open:
            self.txt.pack(fill="both", expand=True, pady=(4, 0))
            self.txt.see("end")
        else:
            self.txt.pack_forget()
        self.btn_log.config(text=(u"\u25be Details" if self.log_open else u"\u25b8 Details"))
        self._place()

    def _rows(self, steps):
        tk = self.tk
        for w in self.steps_frame.winfo_children():
            w.destroy()
        self.step_rows = {}
        for k, title, _state, _note in steps:
            row = tk.Frame(self.steps_frame, bg=PANEL)
            row.pack(fill="x", pady=2)
            mark = tk.Label(row, text=u"\u25cb", font=(self.F, 10, "bold"), bg=PANEL, fg=MUTED, width=2, anchor="w")
            mark.pack(side="left")
            name = tk.Label(row, text=title, font=(self.F, 10), bg=PANEL, fg=MUTED, anchor="w")
            name.pack(side="left")
            note = tk.Label(row, text="", font=(self.F, 9), bg=PANEL, fg=MUTED, anchor="e")
            note.pack(side="right")
            self.step_rows[k] = (mark, name, note)
        self.row_keys = [k for k, _t, _s, _n in steps]

    def _paint(self):
        v = self.prog.view()
        self.anim += 1
        if self.steps_frame is not None:
            if [k for k, _t, _s, _n in v["steps"]] != self.row_keys:
                self._rows(v["steps"])
            for k, _title, state, note in v["steps"]:
                mark, name, lab = self.step_rows[k]
                sym, col, ncol = {"wait": (u"\u25cb", MUTED, MUTED), "run": (u"\u25cf", GOLD, GOLD),
                                  "ok": (u"\u2713", OK_GREEN, TEXT), "fail": (u"\u2717", BAD_RED, BAD_RED),
                                  "skip": (u"\u2013", MUTED, MUTED)}.get(state, (u"\u25cb", MUTED, MUTED))
                if state == "run" and (self.anim // 5) % 2 and not self.done_text:
                    col = "#9c7a3a"
                mark.config(text=sym, fg=col)
                name.config(fg=ncol, font=(self.F, 10, "bold" if state == "run" else "normal"))
                lab.config(text=note[:48])
        if self.done_text:
            self.lab_head.config(text=self.done_text, fg=self.done_color)
        elif self.job is None:
            self.lab_head.config(text="Updating ReBalance of Souls", fg=TEXT)
        else:
            running = [k for k, _t, st, _n in v["steps"] if st == "run"]
            self.lab_head.config(text="Checking for updates" if running == ["check"] else
                                 "Updating ReBalance of Souls", fg=TEXT)
        self.lab_phase.config(text="" if self.done_text else v["phase"])
        line = "" if self.done_text else v["detail"]
        done, total = v["done"], v["total"]
        if not self.done_text and v["unit"] == "bytes" and total > 0:
            sp = self.prog.speed()
            if sp and sp > 0:
                line += "  \u00b7  %s  \u00b7  %s" % (rate_words(sp), eta_words(max(0.0, total - done) / sp))
        self.lab_detail.config(text=line)
        if self.done_text:
            self.bar.coords(self.fill, 0, 0, self.BW, self.BH)
            self.lab_pct.config(text="")
        elif total > 0:
            f = max(0.0, min(1.0, done / total))
            self.bar.coords(self.fill, 0, 0, int(self.BW * f), self.BH)
            self.lab_pct.config(text="%d %%" % int(f * 100))
        else:
            seg = self.BW // 4
            x = (self.anim * 10) % (self.BW + seg)
            self.bar.coords(self.fill, x - seg, 0, x, self.BH)
            self.lab_pct.config(text="")
        if self.btn_cancel is not None:
            self.btn_cancel.config(state="normal" if (v["cancellable"] and not self.done_text) else "disabled")
        if self.txt is not None:
            added = False
            self.txt.config(state="normal")
            try:
                while True:
                    self.txt.insert("end", _LOG.q.get_nowait() + "\n")
                    added = True
            except queue.Empty:
                pass
            if added and float(self.txt.index("end")) > 2000:
                self.txt.delete("1.0", "500.0")
            self.txt.config(state="disabled")
            if added and self.log_open:
                self.txt.see("end")

    # ---- screen: the question before a download
    def _screen_question(self, size):
        tk = self.tk
        s = self.scale
        self._clear()
        self.screen = "question"
        self._label(self.body, "An update is available", 13, bold=True, pady=(0, 8))
        panel = tk.Frame(self.body, bg=PANEL, padx=int(14 * s), pady=int(12 * s), highlightthickness=1,
                         highlightbackground=BORDER)
        panel.pack(fill="x")
        ind = 2 * int(14 * s) + 2
        self._label(panel, "Download size", 9, MUTED, indent=ind)
        self._label(panel, _size_words(size), 15, GOLD, bold=True, indent=ind, pady=(2, 6))
        self._label(panel, "Everything that arrives is kept: if the connection drops, the next start continues where "
                           "it stopped.", 9, MUTED, indent=ind)
        if self.dev:
            note = "Skip goes on with your local tree, without the update."
        else:
            note = ("The game does not start without the update. Close the launcher stops here; the next start asks "
                    "again.")
        self._label(self.body, note, 9, MUTED, pady=(10, 0))
        self._button(self.foot, "Download", lambda: self._answer(True), primary=True)
        self._button(self.foot, "Skip" if self.dev else "Close the launcher", lambda: self._answer(False))
        self._place()

    def _answer(self, yes):
        self.prog.give_answer(yes)
        _log("[update] the question: %s" % ("download" if yes else "no"), echo=False)
        self._screen_progress()
        self._paint()
        self._place()

    # ---- screen: what went wrong
    def _screen_failed(self, e):
        tk = self.tk
        s = self.scale
        what, detail = _describe(e)
        hint = hint_for(what + "\n" + detail)
        key, title = self.prog.running_step()
        if key is not None:
            self.prog.step(key, "fail")
        else:
            failed = [t for _k, t, st, _n in self.prog.view()["steps"] if st == "fail"]
            title = failed[0] if failed else "The update"
        self.outcome = ('FAILED at "%s" -- %s' % (title, what), detail, hint)
        _log("[update] FAILED at %s: %s" % (title, what))
        self._clear()
        self.screen = "failed"
        self._label(self.body, u"\u2717  The update did not finish", 14, BAD_RED, bold=True, pady=(0, 10))
        self._label(self.body, hint, 10)
        box = tk.Frame(self.body, bg=PANEL, padx=int(12 * s), pady=int(10 * s), highlightthickness=1,
                       highlightbackground=BORDER)
        box.pack(fill="x", pady=(12, 0))
        ind = 2 * int(12 * s) + 2
        self._label(box, "%s: %s" % (title, what), 9, TEXT, bold=True, indent=ind)
        said = re.sub(r"^(error|fatal):\s*", "", what.strip(), flags=re.I).lower()
        last = [ln for ln in (detail or "").strip().splitlines()
                if ln.strip() and re.sub(r"^(error|fatal):\s*", "", ln.strip(), flags=re.I).lower() != said][-4:]
        if last:
            self._label(box, mask("\n".join(last)), 8, MUTED, indent=ind, pady=(4, 0))
        self._label(self.body, self._close_note("big" if isinstance(e, _BigFilesFailed) else "failed"), 9, MUTED,
                    pady=(10, 0))
        self._label(self.body, "Copy report puts what happened on the clipboard, ready to paste in the patch's "
                               "Discord (your Windows user name is left out).", 9, MUTED, pady=(6, 0))
        self._button(self.foot, "Try again", self._try_again, primary=True)
        self._button(self.foot, "Close", self._close_after)
        self._left_buttons()
        self.failed_with = e
        self._place()

    # ---- screen: stopped by Cancel
    def _screen_stopped(self):
        self.outcome = ("stopped by Cancel", "", "")
        _log("[update] stopped by Cancel")
        key, _title = self.prog.running_step()
        if key is not None:
            self.prog.step(key, "fail", "stopped")
        self._clear()
        self.screen = "stopped"
        self._label(self.body, "The update was stopped", 14, WARN, bold=True, pady=(0, 10))
        self._label(self.body, "Everything downloaded so far is kept: Try again continues where it stopped.", 10)
        self._label(self.body, self._close_note("stopped"), 9, MUTED, pady=(10, 0))
        self._button(self.foot, "Try again", self._try_again, primary=True)
        self._button(self.foot, "Close", self._close_after)
        self._left_buttons()
        self.failed_with = None
        self._place()

    def _close_note(self, kind):
        """What Close does, said where it is pressed: at the start (no window of the launcher's yet) or over the
        launcher's window (a launch, Refresh). kind: "failed", "big" (the big files), "stopped" (Cancel)."""
        start = self.parent is None
        if kind == "big":
            return ("Close opens the launcher, which tries once more; " if start else
                    "Close goes back to the launcher, which tries once more at the launch; ") + \
                "the game does not start until these files are in place."
        if kind == "stopped":
            if self.dev:
                return "Close goes on with your local tree, without the update."
            if start:
                return ("The launcher does not start without the update. Close ends here; the next start continues "
                        "the download.")
            return ("Close goes back to the launcher. The game is not started without the update; the next launch "
                    "continues the download.")
        if not start:
            return "Close goes back to the launcher. The game is not started on a patch that did not finish updating."
        if self.dev:
            return "Close ends here: the launcher does not start after this error. The next start tries again."
        return ("The launcher does not start on a patch that did not finish updating: it would not match the other "
                "players'. Close ends here; the next start tries again.")

    # ---- the buttons
    def _cancel(self):
        if self.prog.snapshot()[4]:
            self.prog.request_cancel()
            self.prog.set(phase="Stopping...", cancellable=False)

    def _on_close(self):
        if self.screen == "question":
            self._answer(False)
        elif self.screen in ("failed", "stopped"):
            self._close_after()
        else:
            self._cancel()

    def _try_again(self):
        if self.th is not None:
            return
        _log("[update] Try again")
        self.first = False
        self.done_text = None
        self.outcome = None
        self.prog.stats.pop("outcome", None)
        self.prog.reset_steps()
        self._screen_progress()
        self._place()
        self._start_worker()

    def _close_after(self):
        e = getattr(self, "failed_with", None)
        if self.screen == "stopped":
            self._finish(("cancelled",))
        elif isinstance(e, _BigFilesFailed):
            if self.parent is None:
                os.environ[_BIG_FILES_SHOWN_ENV] = "1"      # the restart after the update does not show it again
            self._finish(("ok", e.result))
        else:
            self._finish(("raise", e, True))

    def _copy_report(self):
        text = _report_text(self.prog, self.dev, self.base or "?", self.outcome)
        try:
            with open(os.path.join(log_dir(), "update-report.txt"), "w", encoding="utf-8") as f:
                f.write(_report_text(self.prog, self.dev, self.base or "?", self.outcome, 200) + "\n")
        except OSError:
            pass
        try:
            self.top.clipboard_clear()
            self.top.clipboard_append(text)
            self.top.update()
            self._flash(u"Copied \u2713")
        except Exception:
            self._flash("Saved in the log folder")

    def _flash(self, text):
        """The Copy report button says what it did, for a moment (in the button: the window keeps its width)."""
        b = self.btn_report
        b.config(text=text, fg=OK_GREEN)
        self._after(2500, lambda: b.config(text="Copy report", fg=TEXT) if b.winfo_exists() else None)

    # ---- on screen
    def request_show(self):
        """From the worker: the window should be on screen."""
        self.prog.want_show.set()

    def show_now(self):
        if self.screen is None:
            self._screen_progress()
        if not self.shown:
            self._show()
            self._paint()
            self.top.update_idletasks()

    def _parent_visible(self):
        try:
            return self.parent is not None and bool(self.parent.winfo_viewable())
        except Exception:
            return False

    def _place(self):
        """Centred over the caller's window, or on the screen (a third of the way down)."""
        if not self.shown:
            return
        t = self.top
        try:
            t.update_idletasks()
            w, h = t.winfo_reqwidth(), t.winfo_reqheight()
            if self._parent_visible():
                x = self.parent.winfo_rootx() + (self.parent.winfo_width() - w) // 2
                y = self.parent.winfo_rooty() + (self.parent.winfo_height() - h) // 3
            else:
                x = (t.winfo_screenwidth() - w) // 2
                y = (t.winfo_screenheight() - h) // 3
            t.geometry("+%d+%d" % (max(0, x), max(0, y)))
        except Exception:
            pass

    def _show(self):
        t = self.top
        self.shown = True
        self._place()
        # Over a visible parent only: a transient window takes its master's state, so over a hidden one (a Quick
        # Launch never shows the launcher's window, MATCHFIND 2026-11-06) it would never appear.
        over = self._parent_visible()
        if over:
            t.transient(self.parent)
        t.deiconify()
        t.lift()
        try:
            t.attributes("-topmost", True)
            self._after(400, lambda: t.attributes("-topmost", False))
        except Exception:
            pass
        if over:
            try:
                t.grab_set()
            except Exception:
                pass

    # ---- the clock
    def _start_worker(self):
        self.box = {}
        first = self.first
        job = self.job

        def work():
            try:
                self.box["r"] = job(first)
            except Cancelled:
                self.box["cancelled"] = True
            except BaseException as e:      # handed to the caller on the main thread, unchanged
                self.box["e"] = e

        self.t_start = time.monotonic()
        self.th = threading.Thread(target=work, daemon=True)
        self.th.start()

    def _poll(self):
        self.poll_id = None
        if self.final is not None:
            return
        try:
            self._tick()
        except self.tk.TclError:
            return                                   # the window is gone
        except Exception:
            _LOG.write("window error:\n" + traceback.format_exc().rstrip())
        if self.final is None:
            try:
                self.poll_id = self._after(POLL_MS, self._poll)
            except Exception:
                pass

    def _tick(self):
        p = self.prog
        if not self.shown and (p.want_show.is_set() or
                               (p.show_at is not None and self.th is not None and time.monotonic() >= p.show_at)):
            if self.screen is None:
                self._screen_progress()
            self._show()
        if p.question is not None and self.screen != "question":
            if not self.shown:
                self._show()
            self._screen_question(p.question)
        if self.screen == "progress" and self.shown:
            self._paint()
        if self.th is not None and not self.th.is_alive():
            self.th = None
            self._worker_done()

    def _worker_done(self):
        box = self.box
        if self.job is None:                        # run(): the plain bar
            self._finish(("ok", None))
            return
        if "r" in box:
            r = box["r"]
            if not self.shown:
                self._finish(("ok", r))
                return
            outcome = self.prog.stats.get("outcome")
            if outcome == "skipped":
                text, col, hold = u"\u2013  Update skipped: your local tree is used", WARN, 2 * DONE_HOLD_MS
            elif outcome == "refused":
                text, col, hold = u"\u2717  git pull refused: your local tree is used", WARN, 4 * DONE_HOLD_MS
            elif self.prog.stats.get("new"):
                text, col, hold = u"\u2713  The update is complete", OK_GREEN, DONE_HOLD_MS
            else:
                text, col, hold = u"\u2713  ReBalance of Souls is up to date", OK_GREEN, DONE_HOLD_MS
            self.done_text, self.done_color = text, col
            _log("[update] %s" % text[3:], echo=False)
            self._paint()
            self._after(hold, lambda: self._finish(("ok", r)))
        elif box.get("cancelled"):
            if not self.shown:
                self._show()
            self._screen_stopped()
        else:
            e = box.get("e")
            if isinstance(e, (SystemExit, KeyboardInterrupt, GeneratorExit)):
                self._finish(("raise", e, False))
                return
            if not self.shown:
                self._show()
            self._screen_failed(e)

    def _finish(self, final):
        if self.final is not None:
            return
        self.final = final
        ids = list(self.afters)
        if self.parent is None:
            try:                                    # the interpreter is this window's own: every timer in it
                ids += list(self.top.tk.splitlist(self.top.tk.call("after", "info")))
            except Exception:
                pass
        for i in ids:
            try:
                self.top.after_cancel(i)
            except Exception:
                pass
        self.afters, self.poll_id = [], None
        try:
            if self.parent is None:
                self.top.quit()
            else:
                try:
                    self.top.grab_release()
                except Exception:
                    pass
                self.top.destroy()
        except Exception:
            pass

    def _loop(self):
        self.poll_id = self._after(POLL_MS, self._poll)
        if self.parent is None:
            self.top.mainloop()
            try:
                self.top.destroy()
            except Exception:
                pass
        else:
            self.parent.wait_window(self.top)
        self._drop_widgets()
        if self.final is None:                      # the window went away by itself: wait for the worker
            th = self.th
            if th is not None:
                th.join()
            self._worker_done_headless()

    def _drop_widgets(self):
        """Every widget let go of, here, on the window's own thread. A failure's traceback holds this object (the
        worker's frame), so it can outlive the window in a reference cycle that only the garbage collector frees --
        on whichever thread happens to run it. A Tk interpreter freed on another thread than its own aborts the
        whole process ("Tcl_AsyncDelete: async handler deleted by the wrong thread"; seen in this module's tests)."""
        for k in ("top", "body", "foot", "steps_frame", "lab_head", "lab_phase", "bar", "lab_detail", "lab_pct",
                  "btn_cancel", "btn_log", "btn_report", "txt", "parent"):
            if k in self.__dict__:
                setattr(self, k, None)
        self.step_rows, self.row_keys, self.afters = {}, [], []

    def _worker_done_headless(self):
        box = self.box
        if "r" in box:
            self.final = ("ok", box["r"])
        elif box.get("cancelled"):
            self.final = ("cancelled",)
        elif "e" in box:
            self.final = ("raise", box["e"], False)
        else:
            self.final = ("ok", None)

    def run_update(self, job, dev, base):
        """pull()'s update in this window: job(first) on a worker thread, the screens, Try again; returns what pull()
        returns, raises what it raises."""
        self.job, self.dev, self.base = job, dev, base
        self._screen_progress()
        if self._parent_visible():
            # Over the launcher's window (a launch, Refresh): on screen and modal before any event is handled, as
            # rn's window was -- a click queued while the remote is asked must not reach the launcher's own buttons
            # (a second launch inside this one). At the start there is no such window: it opens only when needed.
            self._show()
            self._paint()
            self.top.update_idletasks()
        self._start_worker()
        self._loop()
        kind = self.final[0]
        if kind == "ok":
            return self.final[1]
        if kind == "cancelled":
            if not dev:
                _FAILURE_ON_SCREEN["shown"] = True          # the stopped screen said it
            return _cancelled_result(dev, base)
        e, shown = self.final[1], self.final[2]
        if shown:
            _FAILURE_ON_SCREEN["shown"] = True
        raise e

    def run(self, work):
        """Run work() on a thread while the window shows the plain bar; return when it is done (the window is gone
        then). launcher/bigfiles.py's ensure_shown()."""
        if self.screen is None:
            self._screen_progress()
        th = threading.Thread(target=work, daemon=True)
        self.t_start = time.monotonic()
        self.th = th
        th.start()
        self._loop()
        th.join()


# ------------------------------------------------------------------------------------------------ no console
_console_hidden = False


def _console_processes():
    """Names of the processes attached to this console (Windows), lower case; None when it cannot be told."""
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.windll.kernel32
    arr = (wintypes.DWORD * 64)()
    n = k32.GetConsoleProcessList(arr, 64)
    if n <= 0:
        return None
    names = []
    for pid in list(arr)[:min(n, 64)]:
        if pid == os.getpid():
            continue
        h = k32.OpenProcess(0x1000, False, pid)            # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            names.append("?")
            continue
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(1024)
            ok = k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
            names.append(os.path.basename(buf.value).lower() if ok else "?")
        finally:
            k32.CloseHandle(h)
    return names


# The console belongs to someone else when one of these shares it: the script was started from a terminal or a .bat.
_SHELLS = ("cmd.exe", "powershell.exe", "pwsh.exe", "bash.exe", "sh.exe", "wsl.exe", "windowsterminal.exe",
           "openconsole.exe", "wt.exe", "conemu.exe", "conemu64.exe", "conemuc.exe", "conemuc64.exe", "mintty.exe",
           "code.exe", "?")


def console_is_own(names):
    """True when nothing but this launch (python.exe, the py.exe launcher) shares the console."""
    if names is None:
        return False
    return not any(n in _SHELLS for n in names)


def hide_console(force=False):
    """Hide this process's console window (Windows). force: always (the main launcher's rule since its first version);
    otherwise only a console made for this launch -- a terminal the script was started from stays as it is."""
    global _console_hidden
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        h = ctypes.windll.kernel32.GetConsoleWindow()
        if not h:
            return False
        if not force and not console_is_own(_console_processes()):
            return False
        ctypes.windll.user32.ShowWindow(h, 0)
        _console_hidden = True
        return True
    except Exception:
        return False


def console_hidden():
    return _console_hidden


def console_visible():
    """True when this process has a console window on screen, where an input() prompt can be read (always True off
    Windows). False under start_windowless()'s launcher, which has none, and under Windows Terminal, whose own window
    is not the console's (GetConsoleWindow() gives a hidden one there)."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        h = ctypes.windll.kernel32.GetConsoleWindow()
        return bool(h) and bool(ctypes.windll.user32.IsWindowVisible(h))
    except Exception:
        return False


WINDOWLESS_ENV = "BROS_WINDOWLESS"      # set on the launcher start_windowless() starts: it never hands over again
CONSOLE_ENV = "BROS_CONSOLE"            # "1": the launcher keeps its console (to watch its output)
_CREATE_NO_WINDOW = 0x08000000
_CREATE_NEW_PROCESS_GROUP = 0x00000200
_CREATE_BREAKAWAY_FROM_JOB = 0x01000000


def windowless_child():
    """True in the launcher start_windowless() started."""
    return os.environ.get(WINDOWLESS_ENV) == "1"


def start_windowless(script, argv=None):
    """A start from the shortcut or a double-click -- python.exe, no arguments, a console made for this start -- runs
    the launcher again with no console window and ends this process at once: its console closes (NO CONSOLE in the
    module's docstring). Returns False, having done nothing, in every other case: off Windows; with arguments (a
    right-click Quick Launch, a tool's --prepare: their console stays as before); under pythonw.exe or with no console
    window; a console it shares with a terminal or a .bat; BROS_CONSOLE=1; already the launcher it started (then
    its output goes to log_dir()/<script>.log instead of a console nobody sees); or when the new launcher cannot be
    started (it carries on with its console, as before)."""
    argv = list(sys.argv if argv is None else argv)
    if sys.platform != "win32" or len(argv) > 1:
        return False
    if windowless_child():
        log_to_file(os.path.basename(script))
        return False
    if os.environ.get(CONSOLE_ENV) == "1":
        return False
    exe = sys.executable or ""
    if not os.path.isfile(exe) or os.path.basename(exe).lower().startswith("pythonw"):
        return False
    try:
        import ctypes
        if not ctypes.windll.kernel32.GetConsoleWindow():
            return False
        if not console_is_own(_console_processes()):
            return False
    except Exception:
        return False
    env = dict(os.environ)
    env[WINDOWLESS_ENV] = "1"
    cmd = [exe, os.path.abspath(script)]
    # A console of its own, with no window: git and every other program it runs stay invisible, as under today's
    # hidden console, and print() still works. No input: a prompt there would wait unseen (input() gets EOFError).
    # Out of a job first (the one that started python.exe could end its processes with it), then without that.
    for flags in (_CREATE_NO_WINDOW | _CREATE_NEW_PROCESS_GROUP | _CREATE_BREAKAWAY_FROM_JOB,
                  _CREATE_NO_WINDOW | _CREATE_NEW_PROCESS_GROUP):
        try:
            subprocess.Popen(cmd, cwd=os.getcwd(), env=env, stdin=subprocess.DEVNULL, close_fds=True,
                             creationflags=flags)
            break
        except OSError:
            continue
    else:
        return False
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except Exception:
            pass
    os._exit(0)


class _Tee:
    """stdout / stderr into the log file as well; a hidden console is not a terminal anyone reads."""

    def __init__(self, stream, f):
        self.stream, self.f = stream, f

    def write(self, s):
        try:
            if self.stream is not None:
                self.stream.write(s)
        except Exception:
            pass
        try:
            self.f.write(s)
            self.f.flush()
        except Exception:
            pass
        return len(s)

    def flush(self):
        for x in (self.stream, self.f):
            try:
                if x is not None:
                    x.flush()
            except Exception:
                pass

    def isatty(self):
        if _console_hidden or self.stream is None:
            return False
        try:
            return self.stream.isatty()
        except Exception:
            return False

    def fileno(self):
        if self.stream is None:
            raise OSError("no console")
        return self.stream.fileno()

    @property
    def encoding(self):
        return getattr(self.stream, "encoding", "utf-8") or "utf-8"


_log_path = None


def log_dir():
    root = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    return os.path.join(root, "BROS Launcher", "logs")


def log_to_file(name):
    """Keep this run's output in log_dir()/<name>.log (the previous run as .1). Returns the path, or None."""
    global _log_path
    try:
        d = log_dir()
        os.makedirs(d, exist_ok=True)
        stem = re.sub(r"[^A-Za-z0-9 ._-]", "_", os.path.splitext(os.path.basename(name))[0]) or "launcher"
        p = os.path.join(d, stem + ".log")
        mode = "w"
        if os.path.exists(p):
            try:
                os.replace(p, p + ".1")
            except OSError:
                mode = "a"          # still open in the launcher that started this one (its restart after an update)
        f = open(p, mode, encoding="utf-8", errors="replace")
        f.write("[%s] %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), name))
        sys.stdout = _Tee(sys.stdout, f)
        sys.stderr = _Tee(sys.stderr, f)
        _log_path = p
        return p
    except Exception:
        return None


def log_path():
    return _log_path


def log_tail(lines=25):
    if not _log_path:
        return ""
    try:
        with open(_log_path, "r", encoding="utf-8", errors="replace") as f:
            return "\n".join(f.read().splitlines()[-lines:])
    except OSError:
        return ""


# ------------------------------------------------------------------------------------------------ messages
def _box(kind, title, text, parent=None):
    """A message box over parent, or over a hidden window of its own when the script has none."""
    try:
        import tkinter as tk
        from tkinter import messagebox
    except Exception:
        print("[%s]\n%s" % (title, text))
        return True
    own = None
    try:
        if parent is None:
            _dpi_aware()
            own = tk.Tk()
            own.withdraw()
            try:
                own.attributes("-topmost", True)
            except Exception:
                pass
            parent = own
        if kind == "error":
            messagebox.showerror(title, text, parent=parent)
            return True
        if kind == "info":
            messagebox.showinfo(title, text, parent=parent)
            return True
        return bool(messagebox.askokcancel(title, text, parent=parent))
    except Exception:
        print("[%s]\n%s" % (title, text))
        return True
    finally:
        if own is not None:
            try:
                own.destroy()
            except Exception:
                pass


def show_error(title, text, parent=None):
    """A message box -- except the start's "Update failed" box for a failure the update window has just shown (its
    Close): that one goes to the log only."""
    if title == "Update failed" and failure_shown():
        _log("[update] not shown again (the window showed it): %s" % ((text or "").strip().splitlines() or [title])[0],
             echo=False)
        return True
    return _box("error", title, text, parent)


def show_info(title, text, parent=None):
    return _box("info", title, text, parent)


def install_check_dialog(title, text, problem):
    """launcher/install_guard.finish()'s screen for a script with no console: True starts the game, False does not."""
    if problem:
        return _box("ask", title, text + "\n\nOK starts the game anyway. Cancel does not.")
    _box("info", title, text)
    return True


def failure_text(head):
    """What a Quick Launch shows when the game was not started: head, the end of the log, where the log is."""
    tail = log_tail(18)
    out = head
    if tail:
        out += "\n\n" + tail
    if _log_path:
        out += "\n\nThe whole log: %s" % _log_path
    return out


# ------------------------------------------------------------------------------------------------ the release step
if __name__ == "__main__":
    # run in the repository that pushes the update (see THE SIZE in the docstring)
    if len(sys.argv) < 2 or sys.argv[1] != "size":
        sys.exit("usage: python launcher/update_window.py size [<commit to publish> [<commit the players are on> ...]]")
    _to, _table = size_write(os.getcwd(), sys.argv[2] if len(sys.argv) > 2 else "HEAD", sys.argv[3:] or ["@{u}"])
    print("update to %s: %d checkout(s) with a size of their own" % (_to[:10], len(_table) - 1))
    for _sha, _n in list(_table.items())[:4]:
        print("  %-10s %s" % ("any other" if _sha == "*" else _sha[:10], gb(_n)))
    print("written at %s; push it with the update:  git push <remote> +%s" % (SIZE_REF, SIZE_REF))
