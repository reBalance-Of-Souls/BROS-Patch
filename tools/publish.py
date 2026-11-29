#!/usr/bin/env python3
"""The public patch as GitHub releases: build a commit's files, check them, upload, publish, prune (2026-11-28).

The plan: D:\\Development Log\\PUBLISHER_2026-11-28\\PLAN.md (history entries sm009, sm011). Run by
.github/workflows/publish.yml (the public repository, at every push to main) and publish-staging.yml (the private
staging repository, which reads the public one). Standard library only, plus git >= 2.40 on the PATH.

    publish.py publish --repo OWNER/NAME [--source URL] [--commit REF] [--full] [--tag-at commit|default]
    publish.py dry-run --out DIR [--source URL|PATH] [--commit REF] [--prev LIST] [--full]
    publish.py verify  --repo OWNER/NAME [--tag bN] [--source URL] [--all]

The token comes from GITHUB_TOKEN (or GH_TOKEN) and is never printed.

WHAT A BUILD IS
---------------
One release per publish, tagged b<n>, holding:
    bros-manifest.json.gz  format 3: every file of the player's folder -- its id, size, and the pack, data offset,
                           compressed size and method (0 stored, 8 deflate) that hold it; the packs (with the release
                           each lives in); the commit; the files whose bytes are git's checkout conversion ("conv": the
                           .bat files) and the big files ("big"); and "blobs": every OTHER git object of the commit
                           (the BigFiles parts, the left-out folders, the .bat files as git stores them), packed after
                           the player's files, so a git checkout -- today's launchers and the installer, through
                           launcher/release_files.py -- gets the whole commit from the releases.
    files-manifest.json    format 2, for launchers whose launcher/release_files.py predates the format-3 list: the git
                           objects of this build's own packs (plain player files and blobs), by git object id.
    pack-b<n>-<k>.zip      the build's NEW contents only. A content any earlier pack holds stays there, and the list
                           points to it (the pack's release is in "packs"). Each pack is under PACK_LIMIT.
A file's id is the id git gives its bytes (sha1 of "blob <size>\\0" + bytes) as they sit in a checkout. For every file
but the converted ones it IS the git object id, so a git checkout is taken over without hashing. A commit that changes
only what players do not use (the left-out folders) publishes nothing: a git checkout gets those few objects from git
until the next build packs them.

THE PLAYER'S TREE
-----------------
The commit's files without EXCLUDE_DIRS, the backups at the root (*.bak) and submodule links; plus the big files that
BigFiles/manifest.json assembles from its parts (shipped whole: the parts are not). Each file's bytes are what git's
checkout writes: git itself converts them (`git --attr-source=<commit> cat-file --filters`, core.autocrlf off), so the
.gitattributes rules cannot drift from git's (the .bat files get CRLF).

COMPACTION
----------
A build packs only what is new. When the packs the build would use number more than MAX_PACKS, or less than MIN_LIVE of
their bytes are still used, the build packs everything again (a "full" build), so a first install downloads only what
it needs. The first build is full; --full forces one.

THE CHECKS (nothing is uploaded when one fails)
----------
    paths     no two paths that differ only by case, no file where another path needs a folder, no name Windows refuses
              (CON, PRN, AUX, NUL, COM1-9, LPT1-9, <>:"|?*\\, a trailing dot or space), no symbolic link
    python    the launcher's code (the launcher script, launcher/**/*.py) compiles, parses as Python 3.8, and vermin
              finds nothing newer than 3.8 (when vermin is installed)
    big files every assembled file has its manifest's size and sha256; no tracked file at an assembled path; every part
    launcher  the launcher's own checks that need no game: the package imports; the Komamura rework's rows, manifest
              (every file's md5) and plugin; the version layers (launcher/version_inherit.py load_layers)
    tests     launcher/tests/test_*.py, when the commit has them (not shipped)

PUBLISHING
----------
draft release b<n> -> upload the packs and both lists -> VERIFY: every file and blob of the build is downloaded back
from GitHub (a new pack whole, an older pack's entries by byte ranges) and its id checked; the list is compared with the
commit's tree as git gives it, every git object included -> publish as the latest release -> prune:
every older b<m> release whose packs the new build does not use is deleted with its tag. Only b<n> tags are touched.
A failure before publishing deletes the draft; a stale draft (a run that was killed) is deleted by the next run.
Nothing new for players (the same files as the latest build): nothing is published.
"""

from __future__ import annotations

import argparse
import ast
import collections
import datetime
import gzip
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor

FORMAT = 3
ENGINE = 1                      # the oldest launcher engine that can apply a format-3 list
LIST3 = "bros-manifest.json.gz"
LIST2 = "files-manifest.json"
TAG_RE = re.compile(r"^b([0-9]+)$")
PACK_LIMIT = 1900 * 1000 * 1000  # bytes in one pack (GitHub: a release file must be under 2 GiB)
PACK_ENTRIES = 60000             # entries in one pack (a zip without zip64 holds 65535)
MAX_PACKS = 20                   # more packs than this in use: a full build
MIN_LIVE = 0.75                  # less than this share of the used packs' bytes still in use: a full build
STORE_GAIN = 0.03                # deflate must save this share, or the file is stored
LEVEL = 6                        # deflate level (9 measured no smaller on this content, 2026-11-28)
WORKERS = max(1, min(4, os.cpu_count() or 1))
INFLIGHT = 1536 << 20            # file bytes read and not yet written to a pack, at most
FETCH_BATCH = 1000               # object ids in one `git fetch`
VERIFY_SPAN = 32 << 20           # bytes in one ranged request while verifying
VERIFY_GAP = 256 << 10           # files this close in a pack share a request
BODY_LIMIT = 120000              # release notes (GitHub's limit is 125,000 characters)

SOURCE_DEFAULT = "https://github.com/reBalance-Of-Souls/BROS-Patch.git"
API_DEFAULT = "https://api.github.com"
UPLOADS_DEFAULT = "https://uploads.github.com"
USER_AGENT = "BROS-publisher/1"

MAIN_SCRIPT = "Bleach Rebirth of Souls Community Patch.py"
EXCLUDE_DIRS = ("Archives/", "tools/", "BigFiles/", ".github/", "launcher/tests/")
CORE = [MAIN_SCRIPT, "launcher/", "*.bat"]
WIN_RESERVED = set(["con", "prn", "aux", "nul"] + ["com%d" % i for i in range(1, 10)] +
                   ["lpt%d" % i for i in range(1, 10)])
WIN_BAD = set('<>:"|?*\\')
ATTRS = ("eol", "filter", "ident", "working-tree-encoding")


class Fail(Exception):
    """A check or a step failed: nothing more is done (a draft made by this run is deleted)."""


def log(msg):
    print(time.strftime("%H:%M:%S ") + msg, flush=True)


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def mb(n):
    return "%.1f MB" % (n / 1e6)


def git_id(data):
    h = hashlib.sha1(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def excluded(path):
    """Why path is not shipped, or None."""
    if path.startswith(EXCLUDE_DIRS):
        return "folder " + path.split("/")[0] + ("/" + path.split("/")[1] if path.startswith("launcher/") else "")
    if "/" not in path and path.lower().endswith(".bak"):
        return "a backup at the root"
    return None


# ================================================================================================================ git
class Source(object):
    """A bare clone of the source repository without file contents (a partial clone): commits and folders only;
    the files a build needs are fetched by id, in batches, as the launcher's update does."""

    def __init__(self, url, work, partial=True):
        self.url = url
        self.dir = os.path.join(work, "source.git")
        self.partial = partial
        os.makedirs(work, exist_ok=True)
        if os.path.exists(self.dir):
            shutil.rmtree(self.dir)
        args = ["clone", "--bare", "--no-tags", "-q"]
        if partial:
            args.append("--filter=blob:none")
        t0 = time.time()
        self.git(args + [url, self.dir], cwd=work, bare=False)
        for k, v in (("gc.auto", "0"), ("maintenance.auto", "false"), ("fetch.unpackLimit", "1"),
                     ("core.autocrlf", "false"), ("core.eol", "lf")):
            self.git(["config", k, v])
        self._cat = None
        self._filt = {}
        log("source: %s cloned without file contents in %.1f s" % (url, time.time() - t0) if partial else
            "source: %s cloned in %.1f s" % (url, time.time() - t0))

    def git(self, args, data=None, cwd=None, bare=True, check=True, env=None):
        cmd = ["git"] + (["--git-dir", self.dir] if bare else []) + list(args)
        e = dict(os.environ, GIT_TERMINAL_PROMPT="0")
        if env:
            e.update(env)
        p = subprocess.run(cmd, input=data, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=e)
        if check and p.returncode:
            raise Fail("git %s failed (exit %d): %s" % (" ".join(args[:3]), p.returncode,
                                                         p.stderr.decode("utf-8", "replace").strip()[-1500:]))
        return p.stdout

    def resolve(self, ref):
        r = self.git(["rev-parse", "--verify", "-q", ref + "^{commit}"], check=False).strip().decode()
        if r:
            return r
        if re.match(r"^[0-9a-f]{7,40}$", ref):
            self.git(["fetch", "-q", "--no-tags", "--filter=blob:none", "origin", ref] if self.partial else
                     ["fetch", "-q", "--no-tags", "origin", ref], check=False)
            r = self.git(["rev-parse", "--verify", "-q", ref + "^{commit}"], check=False).strip().decode()
        if not r:
            raise Fail("%s is not a commit of %s" % (ref, self.url))
        return r

    def tree(self, commit):
        """[(mode, type, oid, path)] of every entry, sorted by path."""
        out = []
        for ent in self.git(["ls-tree", "-r", "-z", "--full-tree", commit]).split(b"\0"):
            if not ent:
                continue
            meta, _, path = ent.partition(b"\t")
            mode, typ, oid = meta.decode().split()
            out.append((mode, typ, oid, path.decode("utf-8")))
        out.sort(key=lambda e: e[3])
        return out

    def attrs(self, commit, paths):
        """{path: {attr: value}} for ATTRS, as the commit's .gitattributes give them."""
        if not paths:
            return {}
        data = b"".join(p.encode("utf-8") + b"\0" for p in paths)
        raw = self.git(["check-attr", "--source=" + commit, "-z", "--stdin"] + list(ATTRS), data=data)
        f = raw.split(b"\0")
        out = collections.defaultdict(dict)
        for i in range(0, len(f) - 2, 3):
            out[f[i].decode("utf-8")][f[i + 1].decode()] = f[i + 2].decode()
        return out

    def fetch(self, oids):
        """Fetch these objects (a partial clone lacks them), FETCH_BATCH at a time."""
        oids = sorted(set(oids))
        if not self.partial or not oids:
            return
        t0 = time.time()
        for i in range(0, len(oids), FETCH_BATCH):
            batch = oids[i:i + FETCH_BATCH]
            for attempt in range(3):
                p = subprocess.run(["git", "--git-dir", self.dir, "-c", "fetch.negotiationAlgorithm=noop",
                                    "fetch", "-q", "origin", "--no-tags", "--recurse-submodules=no",
                                    "--filter=blob:none", "--stdin"],
                                   input="".join(o + "\n" for o in batch).encode(), stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
                if p.returncode == 0:
                    break
                log("fetch: batch %d failed (%s), again" % (i // FETCH_BATCH + 1,
                                                             p.stderr.decode("utf-8", "replace").strip()[-300:]))
                time.sleep(5 * (attempt + 1))
            else:
                raise Fail("the source's files could not be fetched: %s" % p.stderr.decode("utf-8", "replace")[-800:])
        log("fetch: %d file(s) in %.1f s" % (len(oids), time.time() - t0))

    def log_between(self, old, new, limit=200):
        """[(sha, subject)] of the commits after old up to new (merges left out), newest first. When old is not an
        ancestor of new (history rewritten), new's last 20."""
        rng = [new]
        if old:
            p = subprocess.run(["git", "--git-dir", self.dir, "merge-base", "--is-ancestor", old, new],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if p.returncode == 0:
                rng = ["%s..%s" % (old, new)]
            else:
                limit = min(limit, 20)
        raw = self.git(["log", "--no-merges", "-z", "--format=%H%x1f%s", "-n", str(limit)] + rng)
        out = []
        for rec in raw.split(b"\0"):
            if rec.strip():
                sha, _, subj = rec.decode("utf-8", "replace").strip("\n").partition("\x1f")
                out.append((sha, subj))
        return out

    def commit_time(self, commit):
        return int(self.git(["log", "-1", "--format=%ct", commit]).strip())

    def _reader(self, key, args):
        p = self._filt.get(key)
        if p is None:
            p = subprocess.Popen(["git", "--git-dir", self.dir] + args, stdin=subprocess.PIPE,
                                 stdout=subprocess.PIPE, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
            self._filt[key] = p
        return p

    def _read(self, p, line, what):
        p.stdin.write(line.encode("utf-8") + b"\n")
        p.stdin.flush()
        hdr = p.stdout.readline().split()
        if len(hdr) != 3 or hdr[1] != b"blob":
            raise Fail("%s: git has no file for it (%r)" % (what, b" ".join(hdr).decode("utf-8", "replace")))
        n = int(hdr[2])
        chunks, left = [], n
        while left:
            b = p.stdout.read(min(left, 64 << 20))
            if not b:
                raise Fail("%s: git stopped in the middle of the file" % what)
            chunks.append(b)
            left -= len(b)
        p.stdout.read(1)
        return b"".join(chunks)

    def blob(self, oid, what=None):
        return self._read(self._reader("plain", ["cat-file", "--batch"]), oid, what or oid)

    def checkout_bytes(self, commit, oid, path):
        """The file as git's checkout writes it: the commit's .gitattributes applied by git itself. One git per file
        (only the few converted files come here): `cat-file --batch --filters` names the size before conversion in
        its header (git 2.43), which would put a batch reader out of step."""
        return self.git(["--attr-source=" + commit, "-c", "core.autocrlf=false", "-c", "core.eol=lf", "cat-file",
                         "--filters", "--path=" + path, oid])

    def close(self):
        for p in self._filt.values():
            try:
                p.stdin.close()
                p.wait(30)
            except Exception:
                pass
        self._filt = {}


# ======================================================================================================= the tree
class Item(object):
    """One file of the player's folder. kind: "blob" (its id is its git object id), "conv" (git converts it on
    checkout: its id comes from the converted bytes), "big" (assembled from BigFiles parts)."""
    __slots__ = ("path", "oid", "kind", "big", "id", "size")

    def __init__(self, path, oid, kind, big=None):
        self.path, self.oid, self.kind, self.big = path, oid, kind, big
        self.id = oid if kind == "blob" else None
        self.size = None


def read_bigfiles(src, entries):
    """BigFiles/manifest.json of the commit: [{"path", "size", "sha256", "mtime", "parts": [(name, oid)]}]."""
    by_path = {e[3]: e for e in entries}
    ent = by_path.get("BigFiles/manifest.json")
    if ent is None:
        return [], []
    src.fetch([ent[2]])
    try:
        files = json.loads(src.blob(ent[2], "BigFiles/manifest.json").decode("utf-8"))["files"]
    except (ValueError, KeyError, TypeError) as e:
        return [], ["BigFiles/manifest.json cannot be read: %s" % e]
    out, problems = [], []
    for f in files:
        try:
            e = {"path": str(f["path"]), "size": int(f["size"]), "sha256": str(f["sha256"]).lower(),
                 "mtime": int(f["mtime"]), "parts": []}
            for part in f["parts"]:
                pe = by_path.get("BigFiles/" + str(part))
                if pe is None:
                    problems.append("BigFiles/manifest.json: %s names the part %s, which the commit does not have"
                                    % (e["path"], part))
                    continue
                e["parts"].append((str(part), pe[2]))
        except (KeyError, TypeError, ValueError) as x:
            problems.append("BigFiles/manifest.json: an entry cannot be read (%s)" % x)
            continue
        out.append(e)
    return out, problems


ONLY = ()       # dry-run --only: the tree restricted to these path prefixes (a test on part of a big repository)


def player_tree(src, commit, with_extras=False):
    """({path: Item}, {why left out: count}, [problems]) for the commit; with_extras: and ({path: Item}) of the
    commit's other git objects (what a git checkout needs beyond the player's files: the "blobs" table)."""
    entries = src.tree(commit)
    items, skipped, problems = {}, collections.Counter(), []
    for mode, typ, oid, path in entries:
        if typ == "commit":
            skipped["submodule link"] += 1
            continue
        why = excluded(path)
        if why:
            skipped[why] += 1
            continue
        if mode == "120000":
            problems.append("%s is a symbolic link: Windows does not take one reliably" % path)
            continue
        if typ != "blob":
            continue
        items[path] = Item(path, oid, "blob")
    big, bp = read_bigfiles(src, entries)
    problems += bp
    for e in big:
        if e["path"] in items:
            problems.append("%s is both a tracked file and a big file BigFiles/manifest.json assembles" % e["path"])
            continue
        if excluded(e["path"]):
            continue
        items[e["path"]] = Item(e["path"], None, "big", e)
    if ONLY:
        for p in [p for p in items if not p.startswith(ONLY)]:
            del items[p]
            skipped["not in --only"] += 1
    attrs = src.attrs(commit, [p for p, it in items.items() if it.kind == "blob"])
    for p, a in attrs.items():
        it = items.get(p)
        if it is None:
            continue
        if a.get("eol") == "crlf" or any(a.get(k) not in (None, "unspecified", "unset")
                                         for k in ("filter", "working-tree-encoding")) or a.get("ident") == "set":
            it.kind = "conv"
            it.id = None
    if not with_extras:
        return items, skipped, problems
    shipped = set(it.oid for it in items.values() if it.kind == "blob")
    parts = set(oid for it in items.values() if it.kind == "big" for _n, oid in it.big["parts"])
    conv_oids = set(it.oid for it in items.values() if it.kind == "conv")
    extras, seen = {}, set()
    for mode, typ, oid, path in entries:
        if typ != "blob" or oid in shipped or oid in seen:      # a symbolic link's blob too: git checks it out
            continue
        if ONLY and not (path.startswith(ONLY) or oid in parts or oid in conv_oids):
            continue
        seen.add(oid)
        extras[path] = Item(path, oid, "blob")
    return items, skipped, problems, extras


# ======================================================================================================= the checks
def check_paths(paths):
    problems, folded, dirs = [], {}, set()
    for p in paths:
        comps = p.split("/")
        for c in comps:
            if c.split(".")[0].lower() in WIN_RESERVED:
                problems.append("%s: '%s' is a name Windows reserves" % (p, c))
            if any(ch in WIN_BAD or ord(ch) < 32 for ch in c):
                problems.append("%s: '%s' holds a character Windows refuses" % (p, c))
            if c.endswith((" ", ".")):
                problems.append("%s: '%s' ends with a dot or a space, which Windows drops" % (p, c))
        f = p.casefold()
        if f in folded and folded[f] != p:
            problems.append("%s and %s differ only by case: Windows would make them one file" % (folded[f], p))
        folded.setdefault(f, p)
        for i in range(1, len(comps)):
            dirs.add("/".join(comps[:i]).casefold())
    for f, p in folded.items():
        if f in dirs:
            problems.append("%s is a file, and another path needs a folder of that name" % p)
    return problems


def launcher_code(paths):
    return sorted(p for p in paths if p == MAIN_SCRIPT or (p.startswith("launcher/") and p.endswith(".py")))


def check_python(files):
    """files: {path: bytes}. Problems with the launcher's code: syntax, Python 3.8 grammar, vermin."""
    problems = []
    for path, data in sorted(files.items()):
        try:
            compile(data, path, "exec", dont_inherit=True)
        except SyntaxError as e:
            problems.append("%s line %s: %s" % (path, e.lineno, e.msg))
            continue
        try:
            ast.parse(data, filename=path, feature_version=(3, 8))
        except SyntaxError as e:
            problems.append("%s line %s: not Python 3.8 (%s)" % (path, e.lineno, e.msg))
    vermin = shutil.which("vermin")
    if not vermin:
        return problems, "vermin is not installed: the check for library calls newer than Python 3.8 did not run"
    d = tempfile.mkdtemp(prefix="pubcheck_")
    try:
        for path, data in files.items():
            q = os.path.join(d, *path.split("/"))
            os.makedirs(os.path.dirname(q), exist_ok=True)
            with open(q, "wb") as f:
                f.write(data)
        p = subprocess.run([vermin, "-q", "--no-tips", "--violations", "-t=3.8-", d],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if p.returncode:
            for line in p.stdout.decode("utf-8", "replace").splitlines():
                line = line.strip().replace(d + os.sep, "").replace(os.sep, "/")
                if line and not line.lower().startswith(("minimum required", "note:", "tips:")):
                    problems.append("vermin: " + line)
            if not any(x.startswith("vermin:") for x in problems):
                problems.append("vermin failed (exit %d): %s" % (p.returncode, p.stdout.decode()[-400:]))
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return problems, None


SELF_CHECK = r'''
import json, os, sys
base = sys.argv[1]
sys.path.insert(0, base)
bad = []
try:
    import launcher
except Exception as e:
    print("PROBLEM the launcher package does not import: %r" % (e,))
    sys.exit(0)
if os.path.isdir(os.path.join(base, "Reworks", "Komamura")):
    try:
        from launcher import komamura_rework as k
        with open(os.path.join(k.rework_root(base), k.ROWS), "r", encoding="utf-8") as f:
            json.load(f)["tables"]
        man = k.load_manifest(base)
        if not os.path.isfile(os.path.join(base, *k.PLUGIN_SRC)) or \
                not any(e["src"] == "Plugin/pl023rework.dll" for e in man["files"]):
            bad.append("the Komamura rework's plugin is missing from Reworks/Komamura/Plugin")
    except Exception as e:
        bad.append("the Komamura rework: %s" % (e,))
layers = [d for d in os.listdir(os.path.join(base, "GameVersions"))
          if os.path.isfile(os.path.join(base, "GameVersions", d, "inherit.json"))] \
    if os.path.isdir(os.path.join(base, "GameVersions")) else []
if layers:
    try:
        from launcher import version_inherit as vi
        vi.load_layers(base)
    except Exception as e:
        bad.append("the version layers: %s" % (e,))
for b in bad:
    print("PROBLEM " + b)
'''


def self_checks(src, commit, items, work):
    """The launcher's own checks that need no game, run on a folder with the launcher, the reworks and the version
    layers' files; then launcher/tests when the commit has them."""
    want = [p for p in items if p == MAIN_SCRIPT or p.startswith(("launcher/", "Reworks/"))
            or re.match(r"^GameVersions/[^/]+/(base\.txt|inherit\.json|inherit_state/)", p)]
    tests = [e for e in src.tree(commit) if e[3].startswith("launcher/tests/") and e[1] == "blob"]
    d = os.path.join(work, "check-tree")
    if os.path.exists(d):
        shutil.rmtree(d)
    src.fetch([items[p].oid for p in want if items[p].oid] + [e[2] for e in tests])
    for p in want:
        it = items[p]
        data = src.checkout_bytes(commit, it.oid, p) if it.kind == "conv" else src.blob(it.oid, p)
        q = os.path.join(d, *p.split("/"))
        os.makedirs(os.path.dirname(q), exist_ok=True)
        with open(q, "wb") as f:
            f.write(data)
    for _m, _t, oid, p in tests:
        q = os.path.join(d, *p.split("/"))
        os.makedirs(os.path.dirname(q), exist_ok=True)
        with open(q, "wb") as f:
            f.write(src.blob(oid, p))
    problems = []
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable, "-I", "-c", SELF_CHECK, d], cwd=d, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, env=env, timeout=300)
    for line in p.stdout.decode("utf-8", "replace").splitlines():
        if line.startswith("PROBLEM "):
            problems.append(line[8:])
    if p.returncode:
        problems.append("the launcher's checks stopped (exit %d): %s" % (p.returncode,
                                                                        p.stdout.decode("utf-8", "replace")[-600:]))
    ran = 0
    for _m, _t, _oid, path in sorted(tests, key=lambda e: e[3]):
        name = path.rsplit("/", 1)[-1]
        if not (name.startswith("test_") and name.endswith(".py")):
            continue
        ran += 1
        r = subprocess.run([sys.executable, name], cwd=os.path.join(d, "launcher", "tests"), env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
        if r.returncode:
            problems.append("%s failed (exit %d): %s" % (path, r.returncode,
                                                        r.stdout.decode("utf-8", "replace").strip()[-600:]))
    shutil.rmtree(d, ignore_errors=True)
    return problems, ran


# ======================================================================================================= packing
class PackWriter(object):
    """Zip files of whole entries named by id, each deflated (raw deflate, zip method 8) or stored; no zip64, fixed
    times, so the same contents give the same bytes."""

    def __init__(self, folder, tag, limit=None, max_entries=None):
        self.folder, self.tag = folder, tag
        self.limit, self.max_entries = limit or PACK_LIMIT, max_entries or PACK_ENTRIES
        self.k = 0
        self.f = None
        self.done = []          # [{"name", "path", "size", "sha256", "files"}]
        self.on_close = None

    def _open(self):
        self.k += 1
        self.name = "pack-%s-%d.zip" % (self.tag, self.k)
        self.path = os.path.join(self.folder, self.name)
        self.f = open(self.path, "wb")
        self.pos = 0
        self.central = []
        self.cd_size = 22

    def add(self, gid, size, crc, method, data):
        """-> (pack name, data offset, compressed size, method)"""
        nb = gid.encode("ascii")
        need = 30 + len(nb) + len(data) + 46 + len(nb)
        if need + 22 > self.limit:
            raise Fail("a file of %s does not fit a pack (%s at most)" % (mb(len(data)), mb(self.limit)))
        if self.f is not None and (self.pos + self.cd_size + need > self.limit or
                                   len(self.central) >= self.max_entries):
            self.close()
        if self.f is None:
            self._open()
        hdr = self.pos
        self.f.write(struct.pack("<IHHHHHIIIHH", 0x04034b50, 20, 0, method, 0, 0x21, crc, len(data), size, len(nb), 0))
        self.f.write(nb)
        self.f.write(data)
        self.pos += 30 + len(nb) + len(data)
        self.central.append((nb, method, crc, len(data), size, hdr))
        self.cd_size += 46 + len(nb)
        return self.name, hdr + 30 + len(nb), len(data), method

    def close(self):
        if self.f is None:
            return
        cd = []
        for nb, method, crc, cs, us, off in self.central:
            cd.append(struct.pack("<IHHHHHHIIIHHHHHII", 0x02014b50, 20, 20, 0, method, 0, 0x21, crc, cs, us, len(nb),
                                  0, 0, 0, 0, 0, off) + nb)
        cdb = b"".join(cd)
        self.f.write(cdb)
        self.f.write(struct.pack("<IHHHHIIH", 0x06054b50, 0, 0, len(self.central), len(self.central), len(cdb),
                                 self.pos, 0))
        self.f.close()
        self.f = None
        info = {"name": self.name, "path": self.path, "size": os.path.getsize(self.path),
                "sha256": sha256_file(self.path), "files": len(self.central)}
        self.done.append(info)
        if self.on_close:
            self.on_close(info)


def prepare(data, want_sha256=False):
    """(id, size, crc32, method, bytes to store[, sha256]) for one file."""
    gid = git_id(data)
    crc = zlib.crc32(data) & 0xffffffff
    co = zlib.compressobj(LEVEL, zlib.DEFLATED, -15)
    comp = co.compress(data) + co.flush()
    sha = hashlib.sha256(data).hexdigest() if want_sha256 else None
    if len(comp) > len(data) * (1 - STORE_GAIN):
        return gid, len(data), crc, 0, data, sha
    return gid, len(data), crc, 8, comp, sha


def load_list(raw):
    d = json.loads(gzip.decompress(raw).decode("utf-8") if raw[:2] == b"\x1f\x8b" else raw.decode("utf-8"))
    if d.get("format") != FORMAT:
        raise Fail("the previous build's list has format %r; this publisher writes %d" % (d.get("format"), FORMAT))
    return d


class Build(object):
    """One build: the plan, the packs, the two lists."""

    def __init__(self, src, commit, tag, build_no, prev, work, full=False, out=None):
        self.src, self.commit, self.tag, self.no, self.prev = src, commit, tag, build_no, prev
        self.work = work
        self.out = out or os.path.join(work, "dist")
        os.makedirs(self.out, exist_ok=True)
        self.full_asked = full
        self.notes = []          # lines for the summary
        self.problems = []
        self.warnings = []

    # --------------------------------------------------------------------------------------------- the plan
    def plan(self):
        items, skipped, problems, extras = player_tree(self.src, self.commit, with_extras=True)
        self.items, self.skipped, self.extras = items, skipped, extras
        self.problems += problems
        self.problems += check_paths(sorted(items))
        prev = self.prev
        index = {}
        if prev:
            for path, e in prev["files"].items():
                index.setdefault(e[0], (e[2], e[3], e[4], e[5], e[1]))
            for oid, e in prev.get("blobs", {}).items():
                index.setdefault(oid, (e[1], e[2], e[3], e[4], e[0]))
        self.prev_index = index
        for it in extras.values():
            if it.id in index:
                it.size = index[it.id][4]
        prev_big = (prev or {}).get("big", {})
        prev_files = (prev or {}).get("files", {})
        # what can be taken from the previous build without reading a byte
        for it in items.values():
            if it.kind == "blob" and it.id in index:
                it.size = index[it.id][4]
            elif it.kind == "big":
                pb = prev_big.get(it.path)
                pf = prev_files.get(it.path)
                if pb and pf and pb.get("sha256") == it.big["sha256"] and pb.get("size") == it.big["size"] \
                        and pf[0] in index:
                    it.id, it.size = pf[0], pf[1]
        # the converted files' ids come from git's checkout bytes: read now (a few small files), so a build that
        # changes nothing for players is known before anything is packed
        conv = [it for it in items.values() if it.kind == "conv"]
        self.src.fetch([it.oid for it in conv])
        for it in conv:
            data = self.src.checkout_bytes(self.commit, it.oid, it.path)
            it.id, it.size = git_id(data), len(data)
        full, why = self._full_or_not()
        self.full, self.full_why = full, why
        if full:
            self.index = {}
        else:
            self.index = index
        return self

    def _full_or_not(self):
        if self.full_asked:
            return True, "asked for"
        if not self.prev:
            return True, "the first build"
        used = collections.defaultdict(int)
        seen = set()
        new = 0
        for it in list(self.items.values()) + list(self.extras.values()):
            if it.id and it.id in self.prev_index:
                if it.id not in seen:
                    seen.add(it.id)
                    pk, _o, cs, _m, _s = self.prev_index[it.id]
                    used[pk] += cs + 116          # the entry's two headers and its name, twice
            else:
                new += 1
        packs = self.prev.get("packs", {})
        total = sum(packs[p]["size"] for p in used if p in packs)
        live = sum(used.values())
        n = len(used) + (1 if new else 0)
        if n > MAX_PACKS:
            return True, "%d packs would be in use (more than %d)" % (n, MAX_PACKS)
        if total and live < MIN_LIVE * total:
            return True, "only %d%% of the packs in use would still be used" % (100 * live // total)
        return False, "%d pack(s) reused, %d%% of their bytes in use" % (len(used), 100 * live // total if total else 100)

    # --------------------------------------------------------------------------------------------- the packs
    def pack(self, on_pack=None):
        """Read, convert, assemble and compress what no reused pack holds; write the packs (in path order)."""
        src, commit = self.src, self.commit
        todo = [it for it in sorted(self.items.values(), key=lambda i: i.path)
                if not (it.id and it.id in self.index)]
        # the commit's other git objects last: a first install of the player's files reads the packs before them
        todo += [it for it in sorted(self.extras.values(), key=lambda i: i.path) if it.id not in self.index]
        unique, seen = [], set()
        for it in todo:
            key = it.id or it.oid or ("big", it.path)
            if key in seen:
                continue
            seen.add(key)
            unique.append(it)
        want = set()
        for it in unique:
            if it.kind in ("blob", "conv"):
                want.add(it.oid)
            else:
                want.update(oid for _n, oid in it.big["parts"])
        src.fetch(want)
        writer = PackWriter(self.out, self.tag)
        writer.on_close = on_pack
        self.writer = writer
        placed = dict(self.index)               # id -> (pack, offset, csize, method, size)
        new_ids = set()
        t0 = time.time()

        def read(it):
            if it.kind == "blob":
                return src.blob(it.oid, it.path)
            if it.kind == "conv":
                return src.checkout_bytes(commit, it.oid, it.path)
            return b"".join(src.blob(oid, "%s (part %s)" % (it.path, n)) for n, oid in it.big["parts"])

        def finish(it, res):
            gid, size, crc, method, data, sha = res
            if it.kind in ("blob", "conv") and it.id and gid != it.id:
                raise Fail("%s: its bytes do not give the id worked out before (%s, %s)" % (it.path, gid, it.id))
            if it.kind == "big" and (size != it.big["size"] or sha != it.big["sha256"]):
                raise Fail("%s: its parts give %d bytes, sha256 %s; BigFiles/manifest.json names %d bytes, %s"
                           % (it.path, size, sha, it.big["size"], it.big["sha256"]))
            it.id, it.size = gid, size
            if gid in placed:
                return
            name, off, cs, m = writer.add(gid, size, crc, method, data)
            placed[gid] = (name, off, cs, m, size)
            new_ids.add(gid)

        with ThreadPoolExecutor(WORKERS) as ex:
            pending = collections.deque()
            inflight = 0
            for it in unique:
                data = read(it)
                n = len(data)
                pending.append((it, ex.submit(prepare, data, it.kind == "big"), n))
                inflight += n
                del data
                while pending and (inflight > INFLIGHT or pending[0][1].done()):
                    it0, fut, n0 = pending.popleft()
                    finish(it0, fut.result())
                    inflight -= n0
            while pending:
                it0, fut, n0 = pending.popleft()
                finish(it0, fut.result())
        writer.close()
        for it in todo:                         # the twins of what was packed above
            if it.id is None and it.kind == "blob":
                it.id = it.oid
            if it.size is None:
                it.size = placed[it.id][4]
        src.close()
        self.placed = placed
        self.new_ids = new_ids
        self.pack_seconds = time.time() - t0
        log("pack: %d new content(s) in %d pack(s), %.1f s" % (len(new_ids), len(writer.done), self.pack_seconds))
        return self

    # --------------------------------------------------------------------------------------------- the lists
    def lists(self, repo, source_url):
        files, conv, big = {}, {}, {}
        for it in sorted(self.items.values(), key=lambda i: i.path):
            pk, off, cs, m, size = self.placed[it.id]
            files[it.path] = [it.id, size, pk, off, cs, m]
            if it.kind == "conv":
                conv[it.path] = it.oid
            elif it.kind == "big":
                big[it.path] = {"sha256": it.big["sha256"], "size": it.big["size"], "mtime": it.big["mtime"],
                                "parts": [n for n, _o in it.big["parts"]]}
        packs = {}
        prev_packs = (self.prev or {}).get("packs", {})
        used = set(e[2] for e in files.values())
        # (blobs below add their packs)
        for p in self.writer.done:
            packs[p["name"]] = {"tag": self.tag, "size": p["size"], "sha256": p["sha256"], "files": p["files"]}
        blobs = {}
        player_ids = set(e[0] for e in files.values())
        for it in sorted(self.extras.values(), key=lambda i: i.path):
            if it.id in player_ids:
                continue
            pk, off, cs, m, size = self.placed[it.id]
            blobs[it.id] = [size, pk, off, cs, m, it.path]
            used.add(pk)
        for name in used:
            if name not in packs:
                if name not in prev_packs:
                    raise Fail("the list would name a pack nobody has: %s" % name)
                packs[name] = prev_packs[name]
        for name in list(packs):
            if name not in used:
                del packs[name]                  # a pack of this build whose every entry turned out to be reused
        self.m3 = {"format": FORMAT, "build": self.no, "tag": self.tag, "repo": repo, "source": source_url,
                   "commit": self.commit, "commit_time": self.src.commit_time(self.commit), "built": now_iso(),
                   "engine": ENGINE, "core": CORE,
                   "left_out": {"folders": list(EXCLUDE_DIRS), "root_backups": "*.bak", "submodule_links": True},
                   "packs": packs, "files": files, "conv": conv, "big": big, "blobs": blobs}
        own = set(p["name"] for p in self.writer.done)
        f2 = {}
        for it in list(self.items.values()) + list(self.extras.values()):
            if it.kind != "blob":
                continue
            pk, off, cs, m, size = self.placed[it.id]
            if pk in own:
                f2[it.path] = {"oid": it.id, "size": size, "asset": pk, "offset": off, "csize": cs, "method": m}
        self.m2 = {"schema": 2, "commit": self.commit, "release": self.tag, "generated": now_iso(),
                   "assets": {p["name"]: {"size": p["size"], "sha256": p["sha256"]} for p in self.writer.done
                              if p["name"] in packs},
                   "files": f2}
        p3 = os.path.join(self.out, LIST3)
        raw = json.dumps(self.m3, sort_keys=True, separators=(",", ":")).encode("utf-8")
        with open(p3, "wb") as f:
            with gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0, compresslevel=9) as g:
                g.write(raw)
        p2 = os.path.join(self.out, LIST2)
        with open(p2, "wb") as f:
            f.write(json.dumps(self.m2, sort_keys=True, separators=(",", ":")).encode("utf-8"))
        self.list_paths = [p3, p2]
        return self

    def same_as_prev(self):
        """True when the player's files are exactly the previous build's."""
        if not self.prev:
            return False
        a = self.prev["files"]
        if set(a) != set(self.items):
            return False
        for p, it in self.items.items():
            if it.id is None or a[p][0] != it.id:
                return False
        return True

    def stats(self):
        files = self.m3["files"]
        new_files = [p for p, e in files.items() if e[0] in self.new_ids]
        own = [p for p in self.writer.done]
        return {"files": len(files), "bytes": sum(e[1] for e in files.values()),
                "distinct": len(set(e[0] for e in files.values())),
                "new_files": len(new_files), "new_contents": len(self.new_ids),
                "packs_new": len(own), "packs_new_bytes": sum(p["size"] for p in own),
                "packs_all": len(self.m3["packs"]), "packs_all_bytes": sum(p["size"] for p in self.m3["packs"].values()),
                "blobs": len(self.m3["blobs"]), "blobs_bytes": sum(e[0] for e in self.m3["blobs"].values()),
                "full": self.full, "full_why": self.full_why,
                "skipped": dict(self.skipped)}


# ===================================================================================================== GitHub's API
class GitHub(object):
    def __init__(self, repo, token, api=API_DEFAULT, uploads=UPLOADS_DEFAULT):
        if not re.match(r"^[\w.-]+/[\w.-]+$", repo or ""):
            raise Fail("--repo must be OWNER/NAME, not %r" % repo)
        self.repo, self.token, self.api, self.uploads = repo, token, api.rstrip("/"), uploads.rstrip("/")
        self.calls = 0

    def _req(self, method, url, data=None, headers=None, stream=False, timeout=120, tries=4):
        last = None
        for attempt in range(tries):
            req = urllib.request.Request(url, method=method, data=None if hasattr(data, "read") else data)
            if hasattr(data, "read"):
                data.seek(0)
                req.data = data
            req.add_header("User-Agent", USER_AGENT)
            req.add_unredirected_header("X-GitHub-Api-Version", "2022-11-28")
            if self.token:
                req.add_unredirected_header("Authorization", "Bearer " + self.token)
            for k, v in (headers or {}).items():
                req.add_header(k, v)
            if "Accept" not in (headers or {}):
                req.add_header("Accept", "application/vnd.github+json")
            self.calls += 1
            try:
                r = urllib.request.urlopen(req, timeout=timeout)
                if stream:
                    return r
                body = r.read()
                return r.status, dict(r.headers), body
            except urllib.error.HTTPError as e:
                body = e.read()
                if e.code in (500, 502, 503, 504) or (e.code in (403, 429) and
                                                      (e.headers.get("Retry-After") or
                                                       e.headers.get("X-RateLimit-Remaining") == "0")):
                    last = "HTTP %d: %s" % (e.code, body[:300].decode("utf-8", "replace"))
                    wait = int(e.headers.get("Retry-After") or 0) or 5 * (attempt + 1)
                    log("github: %s %s answered %d, again in %d s" % (method, url.split("?")[0], e.code, wait))
                    time.sleep(min(wait, 120))
                    continue
                return e.code, dict(e.headers), body
            except (urllib.error.URLError, OSError) as e:
                last = str(e)
                log("github: %s %s failed (%s), again" % (method, url.split("?")[0], e))
                time.sleep(5 * (attempt + 1))
        raise Fail("GitHub did not answer %s %s: %s" % (method, url.split("?")[0], last))

    def call(self, method, path, body=None, ok=(200, 201, 204), what=""):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        st, hd, raw = self._req(method, self.api + path, data,
                                {"Content-Type": "application/json"} if data is not None else None)
        if st not in ok:
            raise Fail("GitHub refused %s (%s %s -> HTTP %d): %s" % (what or path, method, path, st,
                                                                      raw[:500].decode("utf-8", "replace")))
        return json.loads(raw.decode("utf-8")) if raw.strip() else None

    def releases(self):
        out, page = [], 1
        while True:
            r = self.call("GET", "/repos/%s/releases?per_page=100&page=%d" % (self.repo, page), what="the releases")
            out += r
            if len(r) < 100:
                return out
            page += 1

    def release(self, rid):
        return self.call("GET", "/repos/%s/releases/%d" % (self.repo, rid), what="the release")

    # EVERY change to a draft names its tag and target again. GitHub drops a draft's tag when a PATCH leaves
    # tag_name out (the draft then publishes as "untagged-<hash>", with a git tag of that name): seen on the staging
    # repository's first build, 2026-11-28 23:59 CET, after a PATCH of the notes alone.
    def _tagged(self, body, tag, target):
        b = dict(body)
        b["tag_name"] = tag
        if target:
            b["target_commitish"] = target
        return b

    def default_branch(self):
        return self.call("GET", "/repos/%s" % self.repo, what="the repository")["default_branch"]

    def create_draft(self, tag, name, body, target):
        r = self.call("POST", "/repos/%s/releases" % self.repo,
                      self._tagged({"name": name, "body": body, "draft": True, "prerelease": False}, tag, target),
                      ok=(201,), what="a new draft release")
        if r.get("tag_name") != tag:
            r = self.call("PATCH", "/repos/%s/releases/%d" % (self.repo, r["id"]), self._tagged({}, tag, target),
                          what="the draft's tag")
            if r.get("tag_name") != tag:
                raise Fail("GitHub gave the draft the tag %r, not %s" % (r.get("tag_name"), tag))
        return r

    def upload(self, rel, path, name, ctype):
        size = os.path.getsize(path)
        url = "%s/repos/%s/releases/%d/assets?name=%s" % (self.uploads, self.repo, rel["id"],
                                                           urllib.parse.quote(name))
        for attempt in range(3):
            for a in self.release(rel["id"]).get("assets", []):
                if a["name"] == name:              # a failed try's leftover
                    self.call("DELETE", "/repos/%s/releases/assets/%d" % (self.repo, a["id"]), ok=(204, 404),
                              what="a half-uploaded file")
            t0 = time.time()
            try:
                with open(path, "rb") as f:
                    st, _hd, raw = self._req("POST", url, f, {"Content-Type": ctype, "Content-Length": str(size)},
                                             timeout=900, tries=1)
            except Fail as e:
                st, raw = 0, str(e).encode("utf-8")
            if st == 201:
                a = json.loads(raw.decode("utf-8"))
                if a.get("size") == size:
                    log("upload: %s, %s in %.1f s" % (name, mb(size), time.time() - t0))
                    return a
            log("upload: %s failed (HTTP %d: %s), again" % (name, st, raw[:200].decode("utf-8", "replace")))
            time.sleep(10 * (attempt + 1))
        raise Fail("%s could not be uploaded" % name)

    def edit_body(self, rid, body, tag, target):
        return self.call("PATCH", "/repos/%s/releases/%d" % (self.repo, rid), self._tagged({"body": body}, tag, target),
                         what="the notes")

    def publish(self, rid, tag, target):
        r = self.call("PATCH", "/repos/%s/releases/%d" % (self.repo, rid),
                      self._tagged({"draft": False, "make_latest": "true"}, tag, target), what="publishing the release")
        if r.get("draft") or r.get("tag_name") != tag:
            raise Fail("the release was published as %r (draft %s), not as %s" % (r.get("tag_name"), r.get("draft"),
                                                                                  tag))
        return r

    def make_latest(self, rid):
        return self.call("PATCH", "/repos/%s/releases/%d" % (self.repo, rid), {"make_latest": "true"},
                         what="marking a release latest")

    def latest(self):
        st, _hd, raw = self._req("GET", "%s/repos/%s/releases/latest" % (self.api, self.repo))
        return json.loads(raw.decode("utf-8")) if st == 200 else None

    def delete_release(self, rel):
        self.call("DELETE", "/repos/%s/releases/%d" % (self.repo, rel["id"]), ok=(204, 404), what="an old release")
        if not rel.get("draft"):
            self.delete_tag(rel["tag_name"])

    def delete_tag(self, tag):
        self.call("DELETE", "/repos/%s/git/refs/tags/%s" % (self.repo, urllib.parse.quote(tag)), ok=(204, 404, 422),
                  what="the tag %s" % tag)

    def tag_exists(self, tag):
        st, _hd, _raw = self._req("GET", "%s/repos/%s/git/ref/tags/%s" % (self.api, self.repo, urllib.parse.quote(tag)))
        return st == 200

    def asset_bytes(self, asset, start=None, end=None):
        """An asset's bytes (start..end inclusive), through the API, which redirects to GitHub's download network
        (the token is not sent there)."""
        h = {"Accept": "application/octet-stream"}
        if start is not None:
            h["Range"] = "bytes=%d-%d" % (start, end)
        for attempt in range(4):
            try:
                r = self._req("GET", asset["url"], None, h, stream=True, timeout=300)
                if isinstance(r, tuple):
                    raise Fail("%s could not be downloaded (HTTP %d)" % (asset["name"], r[0]))
                if start is not None and r.status != 206:
                    raise Fail("%s: GitHub ignored the byte range (HTTP %d)" % (asset["name"], r.status))
                return r
            except (urllib.error.URLError, OSError) as e:
                log("download: %s failed (%s), again" % (asset["name"], e))
                time.sleep(5 * (attempt + 1))
        raise Fail("%s could not be downloaded" % asset["name"])


# ================================================================================================= reading a build
class LocalAssets(object):
    """A dry run's folder, read like a release."""

    def __init__(self, folder):
        self.folder = folder

    def whole(self, name):
        return open(os.path.join(self.folder, name), "rb")

    def range(self, name, start, end):
        with open(os.path.join(self.folder, name), "rb") as f:
            f.seek(start)
            return f.read(end - start + 1)


class RemoteAssets(object):
    """A release's files, by name, wherever their release is (packs live in older releases too)."""

    def __init__(self, gh, by_tag):
        self.gh = gh
        self.by_tag = by_tag              # {tag: {asset name: asset json}}

    def _asset(self, name, tag):
        a = self.by_tag.get(tag, {}).get(name)
        if a is None:
            raise Fail("release %s has no %s" % (tag, name))
        return a

    def whole(self, name, tag):
        return self.gh.asset_bytes(self._asset(name, tag))

    def range(self, name, start, end, tag):
        r = self.gh.asset_bytes(self._asset(name, tag), start, end)
        data = r.read()
        if len(data) != end - start + 1:
            raise Fail("%s: %d bytes asked from %d, %d came" % (name, end - start + 1, start, len(data)))
        return data


def _inflate(data, method, size):
    try:
        out = data if method == 0 else zlib.decompress(data, -15)
    except zlib.error as e:
        raise Fail("an entry does not inflate (%s)" % e)
    if len(out) != size:
        raise Fail("an entry inflates to %d bytes, the list says %d" % (len(out), size))
    return out


def verify_build(m3, assets, whole_packs, sample_old=None, local=False):
    """Read every file of the list back from the packs and check its id; whole_packs are streamed from start to end,
    the other packs' entries come by byte ranges (all of them, or sample_old of them). Returns (files checked,
    bytes read)."""
    by_pack = collections.defaultdict(dict)          # pack -> {offset: (id, csize, method, size, path)}
    for path, (gid, size, pk, off, cs, m) in m3["files"].items():
        by_pack[pk].setdefault(off, (gid, cs, m, size, path))
    for oid, (size, pk, off, cs, m, path) in m3.get("blobs", {}).items():
        by_pack[pk].setdefault(off, (oid, cs, m, size, path))
    checked, nbytes = 0, 0
    for pk in sorted(by_pack):
        tag = m3["packs"][pk]["tag"]
        ents = sorted(by_pack[pk].items())
        if pk in whole_packs:
            f = assets.whole(pk) if local else assets.whole(pk, tag)
            pos = 0
            h = hashlib.sha256()
            try:
                for off, (gid, cs, m, size, path) in ents:
                    skip = off - pos
                    while skip > 0:
                        b = f.read(min(skip, 1 << 20))
                        if not b:
                            raise Fail("%s ended before %s" % (pk, path))
                        h.update(b)
                        skip -= len(b)
                    data = _read_n(f, cs, pk, path)
                    h.update(data)
                    pos = off + cs
                    if git_id(_inflate(data, m, size)) != gid:
                        raise Fail("%s in %s does not give its id %s" % (path, pk, gid))
                    checked += 1
                    nbytes += cs
                while True:
                    b = f.read(1 << 20)
                    if not b:
                        break
                    h.update(b)
            finally:
                f.close()
            if h.hexdigest() != m3["packs"][pk]["sha256"]:
                raise Fail("%s does not have the sha256 its list names" % pk)
            continue
        if sample_old is not None and len(ents) > sample_old:
            step = len(ents) / float(sample_old)
            ents = [ents[int(i * step)] for i in range(sample_old)]
        spans, cur = [], []
        for off, ent in ents:
            if cur and (off - (cur[-1][0] + cur[-1][1][1]) > VERIFY_GAP or
                        off + ent[1] - cur[0][0] > VERIFY_SPAN):
                spans.append(cur)
                cur = []
            cur.append((off, ent))
        if cur:
            spans.append(cur)
        for span in spans:
            a, b = span[0][0], span[-1][0] + span[-1][1][1] - 1
            if b < a:
                b = a
            data = assets.range(pk, a, b) if local else assets.range(pk, a, b, tag)
            nbytes += len(data)
            for off, (gid, cs, m, size, path) in span:
                piece = data[off - a:off - a + cs]
                if git_id(_inflate(piece, m, size)) != gid:
                    raise Fail("%s in %s does not give its id %s" % (path, pk, gid))
                checked += 1
    return checked, nbytes


def _read_n(f, n, pk, path):
    chunks, left = [], n
    while left:
        b = f.read(min(left, 8 << 20))
        if not b:
            raise Fail("%s ended inside %s" % (pk, path))
        chunks.append(b)
        left -= len(b)
    return b"".join(chunks)


def expected_tree(src, commit):
    """{path: id} of the commit's player folder, worked out again from git alone (the assembled files by their
    BigFiles manifest's sha256, which verify_build's ids then confirm): an independent check of a list."""
    items, _sk, problems, extras = player_tree(src, commit, with_extras=True)
    if problems:
        raise Fail("; ".join(problems[:5]))
    out = {}
    for it in extras.values():
        out[("blob", it.oid)] = ("object", it.path)
    conv = [it for it in items.values() if it.kind == "conv"]
    src.fetch([it.oid for it in conv])
    for it in items.values():
        if it.kind == "blob":
            out[it.path] = ("id", it.oid)
        elif it.kind == "conv":
            out[it.path] = ("id", git_id(src.checkout_bytes(commit, it.oid, it.path)))
        else:
            out[it.path] = ("big", it.big["sha256"], it.big["size"])
    src.close()
    return out


def compare_with_tree(m3, expected):
    problems = []
    files = m3["files"]
    objects = dict((k[1], v[1]) for k, v in expected.items() if isinstance(k, tuple))
    expected = dict((k, v) for k, v in expected.items() if not isinstance(k, tuple))
    have = set(e[0] for e in files.values()) | set(m3.get("blobs", {}))
    for oid, path in sorted(objects.items())[:200000]:
        if oid not in have:
            problems.append("git object %s (%s) is in no pack" % (oid, path))
            if len(problems) > 20:
                break
    for p in sorted(set(expected) - set(files))[:20]:
        problems.append("missing from the list: %s" % p)
    for p in sorted(set(files) - set(expected))[:20]:
        problems.append("in the list but not in the commit's folder: %s" % p)
    for p, e in sorted(expected.items()):
        if p not in files:
            continue
        if e[0] == "id" and files[p][0] != e[1]:
            problems.append("%s: the list says %s, git says %s" % (p, files[p][0], e[1]))
        elif e[0] == "big" and (m3.get("big", {}).get(p, {}).get("sha256") != e[1] or files[p][1] != e[2]):
            problems.append("%s: the list's big file is not BigFiles/manifest.json's" % p)
    return problems


# ======================================================================================================= notes
def release_notes(src, prev, commit, st, source_url):
    web = re.sub(r"\.git$", "", source_url) if source_url.startswith("https://") else None

    def link(sha):
        return "[%s](%s/commit/%s)" % (sha[:7], web, sha) if web else sha[:7]

    lines = ["Build %s, commit %s." % (st["build"], link(commit)), ""]
    subj = src.log_between(prev["commit"] if prev else None, commit, limit=200 if prev else 1)
    if prev:
        lines.append("Changes since build %s:" % prev["build"])
    for sha, s in subj:
        s = s.replace("\r", " ").strip()
        lines.append("- %s (%s)" % (s, link(sha)))
    if not subj:
        lines.append("- (no commit messages: the files changed outside the commits listed)")
    lines += ["", "For players: %d file(s) changed, %s to download; the whole patch is %d files, %s in %d pack(s)."
              % (st["new_files"], mb(st["packs_new_bytes"]), st["files"], mb(st["packs_all_bytes"]),
                 st["packs_all"])]
    body = "\n".join(lines)
    if len(body) > BODY_LIMIT:
        body = body[:BODY_LIMIT - 200] + "\n\n(cut: the list of changes is longer than a release can hold)"
    return body


# ======================================================================================================= summary
class Summary(object):
    def __init__(self):
        self.lines = []

    def add(self, line=""):
        self.lines.append(line)
        print(line, flush=True)

    def write(self):
        p = os.environ.get("GITHUB_STEP_SUMMARY")
        if p:
            with open(p, "a", encoding="utf-8") as f:
                f.write("\n".join(self.lines) + "\n")


def describe(build, st, s, verdict):
    s.add("## %s" % verdict)
    s.add("")
    s.add("| | |")
    s.add("|---|---|")
    s.add("| build | %s (%s) |" % (st["build"], build.tag))
    s.add("| commit | %s |" % build.commit)
    s.add("| files | %d (%d distinct), %s |" % (st["files"], st["distinct"], mb(st["bytes"])))
    s.add("| new | %d file(s), %d content(s), %d pack(s), %s |" % (st["new_files"], st["new_contents"],
                                                                     st["packs_new"], mb(st["packs_new_bytes"])))
    s.add("| packs in use | %d, %s |" % (st["packs_all"], mb(st["packs_all_bytes"])))
    s.add("| other git objects | %d, %s (for git checkouts: today's launchers, the installer) |" % (
        st["blobs"], mb(st["blobs_bytes"])))
    s.add("| build kind | %s (%s) |" % ("full" if st["full"] else "incremental", st["full_why"]))
    s.add("| left out | %s |" % ", ".join("%s: %d" % kv for kv in sorted(st["skipped"].items())))


# ======================================================================================================= commands
def checks(build, s):
    """Every check; raises Fail with all problems."""
    t0 = time.time()
    problems = list(build.problems)
    code = launcher_code(build.items)
    build.src.fetch([build.items[p].oid for p in code if build.items[p].oid])
    files = {p: (build.src.checkout_bytes(build.commit, build.items[p].oid, p) if build.items[p].kind == "conv"
                 else build.src.blob(build.items[p].oid, p)) for p in code}
    pp, warn = check_python(files)
    problems += pp
    if warn:
        build.warnings.append(warn)
    sc, ran = self_checks(build.src, build.commit, build.items, build.work)
    problems += sc
    log("checks: %d launcher file(s), the launcher's own checks, %d test file(s): %d problem(s) in %.1f s"
        % (len(code), ran, len(problems), time.time() - t0))
    if problems:
        s.add("## Not published: the checks found %d problem(s)" % len(problems))
        for p in problems[:60]:
            s.add("- " + p)
        raise Fail("the checks found %d problem(s)" % len(problems))


def cmd_dry_run(a):
    work = os.path.abspath(a.work or tempfile.mkdtemp(prefix="publish_"))
    os.makedirs(work, exist_ok=True)
    out = os.path.abspath(a.out)
    if os.path.isdir(out) and os.listdir(out):
        raise Fail("--out %s is not empty" % out)
    os.makedirs(out, exist_ok=True)
    s = Summary()
    src = Source(a.source, work, partial=not a.no_partial)
    commit = src.resolve(a.commit)
    prev = None
    if a.prev:
        with open(a.prev, "rb") as f:
            prev = load_list(f.read())
    no = (prev["build"] + 1) if prev else 1
    tag = "b%d" % no
    b = Build(src, commit, tag, no, prev, work, full=a.full, out=out).plan()
    checks(b, s)
    b.pack()
    b.lists(a.repo or "dry/run", a.source)
    st = b.stats()
    st["build"] = no
    describe(b, st, s, "Dry run: build %s in %s" % (tag, out))
    if prev:
        # packs of the previous builds live beside --prev (a dry run's folder)
        pdir = os.path.dirname(os.path.abspath(a.prev))
        for name in b.m3["packs"]:
            if not os.path.exists(os.path.join(out, name)):
                shutil.copyfile(os.path.join(pdir, name), os.path.join(out, name))
    n, nb = verify_build(b.m3, LocalAssets(out), set(p["name"] for p in b.writer.done), local=True)
    s.add("")
    s.add("Read back: %d file(s) from the packs, %s, every id as listed." % (n, mb(nb)))
    exp = expected_tree(Source(a.source, os.path.join(work, "again"), partial=not a.no_partial), commit)
    pr = compare_with_tree(b.m3, exp)
    if pr:
        raise Fail("the list does not match the commit: " + "; ".join(pr[:10]))
    s.add("The list matches the commit's folder as git gives it (%d files)." % len(exp))
    with open(os.path.join(out, "notes.md"), "w", encoding="utf-8") as f:
        f.write(release_notes(b.src, prev, commit, st, a.source))
    s.write()
    if not a.work:
        shutil.rmtree(work, ignore_errors=True)
    return 0


def find_builds(gh):
    rels = gh.releases()
    builds = sorted([r for r in rels if TAG_RE.match(r.get("tag_name", "")) and not r.get("draft")],
                    key=lambda r: int(TAG_RE.match(r["tag_name"]).group(1)))
    # a draft of this publisher (b<n>, or a "Build <n>" whose tag GitHub dropped), and a build published without its
    # tag ("untagged-...", the first staging build): what a run that did not finish leaves; deleted before a publish
    drafts = [r for r in rels if (r.get("draft") and (TAG_RE.match(r.get("tag_name", "")) or BROKEN(r))) or
              (not r.get("draft") and BROKEN(r))]
    return rels, builds, drafts


def BROKEN(r):
    return str(r.get("tag_name", "")).startswith("untagged-") and re.match(r"^Build [0-9]+$", r.get("name") or "")


def fetch_list(gh, rel):
    a = next((x for x in rel.get("assets", []) if x["name"] == LIST3), None)
    if a is None:
        raise Fail("release %s has no %s" % (rel["tag_name"], LIST3))
    return load_list(gh.asset_bytes(a).read())


def cmd_publish(a):
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise Fail("no GITHUB_TOKEN")
    gh = GitHub(a.repo, token, a.api, a.uploads)
    s = Summary()
    work = os.path.abspath(a.work or tempfile.mkdtemp(prefix="publish_"))
    os.makedirs(work, exist_ok=True)
    t_start = time.time()
    rels, builds, drafts = find_builds(gh)
    for d in drafts:
        log("publish: %s %s from a run that did not finish: deleted" % ("the draft" if d.get("draft") else
                                                                       "the release", d["tag_name"]))
        gh.delete_release(d)
    prev_rel = builds[-1] if builds else None
    prev = fetch_list(gh, prev_rel) if prev_rel else None
    src = Source(a.source, work)
    commit = src.resolve(a.commit)
    if prev and prev["commit"] == commit and not a.full:
        s.add("## Nothing to publish")
        s.add("")
        s.add("Build %s already holds commit %s." % (prev["build"], commit))
        s.write()
        return 0
    no = (int(TAG_RE.match(prev_rel["tag_name"]).group(1)) + 1) if prev_rel else 1
    tag = "b%d" % no
    b = Build(src, commit, tag, no, prev, work, full=a.full).plan()
    if not b.problems and b.same_as_prev() and not a.full:
        s.add("## Nothing new for players")
        s.add("")
        s.add("Commit %s changes no file of the player's folder: build %s stays the latest." % (commit,
                                                                                               prev["build"]))
        s.write()
        return 0
    checks(b, s)
    free = shutil.disk_usage(work).free
    need = 0
    if b.full and prev:
        # git's copy of every file (about the packed size) and one pack being written, and some room
        packed = int((sum(dict((e[0], e[1]) for e in prev["files"].values()).values()) +
                      sum(e[0] for e in prev.get("blobs", {}).values())) * 0.85)
        need = packed + min(PACK_LIMIT, packed) + (256 << 20)
    log("publish: %s free in the work folder%s" % (mb(free), (", about %s needed for a full build" % mb(need))
                                                    if need else ""))
    if need and free < need:
        raise Fail("the work folder has %s free; a full build needs about %s" % (mb(free), mb(need)))
    rel = None
    try:
        if gh.tag_exists(tag):
            log("publish: the tag %s exists without a release (a deleted build): deleted" % tag)
            gh.delete_tag(tag)
        # the draft first: each pack is uploaded as soon as it is written, and its file deleted, so the runner's
        # disk holds one pack at a time beside git's copy of the files
        target = commit if a.tag_at == "commit" else gh.default_branch()
        rel = gh.create_draft(tag, "Build %d" % no, "Build %d is being made." % no, target)

        def up(info):
            gh.upload(rel, info["path"], info["name"], "application/zip")
            os.remove(info["path"])

        b.pack(on_pack=up)
        b.lists(a.repo, a.source)
        st = b.stats()
        st["build"] = no
        gh.edit_body(rel["id"], release_notes(src, prev, commit, st, a.source), tag, target)
        gh.upload(rel, b.list_paths[0], LIST3, "application/gzip")
        gh.upload(rel, b.list_paths[1], LIST2, "application/json")
        rel = gh.release(rel["id"])
        by_tag = {r["tag_name"]: {x["name"]: x for x in r.get("assets", [])} for r in builds}
        by_tag[tag] = {x["name"]: x for x in rel.get("assets", [])}
        for name, info in b.m3["packs"].items():
            x = by_tag.get(info["tag"], {}).get(name)
            if x is None or x.get("size") != info["size"] or x.get("state", "uploaded") != "uploaded":
                raise Fail("%s is not on release %s as it should be" % (name, info["tag"]))
            dg = x.get("digest")
            if dg and dg.lower() != "sha256:" + info["sha256"]:
                raise Fail("%s: GitHub's digest %s is not the pack's sha256" % (name, dg))
        t0 = time.time()
        n, nb = verify_build(b.m3, RemoteAssets(gh, by_tag), set(p["name"] for p in b.writer.done),
                             sample_old=None if b.full else 64)
        log("verify: %d file(s) read back from GitHub, %s, in %.1f s" % (n, mb(nb), time.time() - t0))
        exp = expected_tree(Source(a.source, os.path.join(work, "again")), commit)
        pr = compare_with_tree(b.m3, exp)
        if pr:
            raise Fail("the list does not match the commit: " + "; ".join(pr[:10]))
        gh.publish(rel["id"], tag, target)
        latest = None
        for attempt in range(6):                 # GitHub can take a moment to move "latest"
            latest = gh.latest()
            if latest and latest.get("tag_name") == tag:
                break
            if attempt == 3:
                gh.make_latest(rel["id"])
            time.sleep(3)
        else:
            raise Fail("GitHub's latest release is %s, not %s" % ((latest or {}).get("tag_name"), tag))
    except BaseException:
        if rel is not None:
            r = None
            try:
                r = gh.release(rel["id"])
            except Exception:
                pass
            if r is not None and r.get("draft"):
                log("publish: the draft %s is deleted" % tag)
                try:
                    gh.delete_release(r)
                except Exception as e:
                    log("publish: the draft could not be deleted (%s); the next run deletes it" % e)
            elif r is not None:
                # published, then a check failed: withdrawn, and the build before is the latest again
                try:
                    if prev_rel is not None:
                        gh.make_latest(prev_rel["id"])
                    gh.delete_release(r)
                    log("publish: build %s withdrawn (published as %r)%s" % (
                        tag, r.get("tag_name"), "; %s is the latest again" % prev_rel["tag_name"] if prev_rel else ""))
                except Exception as e:
                    log("publish: could not withdraw %s (%s)" % (tag, e))
        raise
    used_tags = set(info["tag"] for info in b.m3["packs"].values()) | {tag}
    pruned = []
    for r in builds:
        if r["tag_name"] not in used_tags:
            gh.delete_release(r)
            pruned.append(r["tag_name"])
    describe(b, st, s, "Published build %d" % no)
    s.add("| read back | %d file(s), %s, every id as listed |" % (n, mb(nb)))
    s.add("| deleted | %s |" % (", ".join(pruned) or "none"))
    s.add("| kept for their packs | %s |" % (", ".join(sorted(used_tags - {tag}, key=lambda t: int(t[1:])))
                                             or "none"))
    s.add("| time | %.0f s, %d API calls |" % (time.time() - t_start, gh.calls))
    for w in b.warnings:
        s.add("")
        s.add("Note: " + w)
    s.write()
    shutil.rmtree(os.path.join(work, "dist"), ignore_errors=True)
    return 0


def cmd_verify(a):
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    gh = GitHub(a.repo, token, a.api, a.uploads)
    _rels, builds, _d = find_builds(gh)
    rel = next((r for r in builds if r["tag_name"] == a.tag), None) if a.tag else (builds[-1] if builds else None)
    if rel is None:
        raise Fail("no build %s" % (a.tag or "at all"))
    m3 = fetch_list(gh, rel)
    by_tag = {r["tag_name"]: {x["name"]: x for x in r.get("assets", [])} for r in builds}
    work = tempfile.mkdtemp(prefix="verify_")
    try:
        exp = expected_tree(Source(m3["source"] if not a.source else a.source, work), m3["commit"])
        pr = compare_with_tree(m3, exp)
        if pr:
            raise Fail("build %s does not match its commit: %s" % (m3["tag"], "; ".join(pr[:10])))
        whole = set(m3["packs"]) if a.all else set(n for n, i in m3["packs"].items() if i["tag"] == m3["tag"])
        n, nb = verify_build(m3, RemoteAssets(gh, by_tag), whole)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    s = Summary()
    s.add("## Build %s verified" % m3["build"])
    s.add("")
    s.add("%d files read back from GitHub (%s), every id as listed; the list matches commit %s." % (n, mb(nb),
                                                                                                   m3["commit"]))
    s.write()
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    for name in ("publish", "dry-run", "verify"):
        p = sub.add_parser(name)
        p.add_argument("--source", default=SOURCE_DEFAULT if name != "verify" else None,
                       help="the repository to publish from (a URL, or a path for a dry run)")
        p.add_argument("--commit", default="HEAD", help="the commit or branch to publish (default: the source's HEAD)")
        p.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"), help="OWNER/NAME of the releases")
        p.add_argument("--api", default=API_DEFAULT)
        p.add_argument("--uploads", default=UPLOADS_DEFAULT)
        p.add_argument("--work", default=None, help="the work folder (default: a temporary one)")
        p.add_argument("--full", action="store_true", help="pack everything again")
        p.add_argument("--tag-at", choices=("commit", "default"), default="commit",
                       help="where the tag points: the published commit (its own repository) or the release "
                            "repository's default branch (the staging repository, which lacks the commit)")
        p.add_argument("--out", help="dry run: the folder for the packs and lists")
        p.add_argument("--prev", help="dry run: the previous build's list (its packs beside it)")
        p.add_argument("--no-partial", action="store_true", help="dry run from a local path: a plain clone")
        p.add_argument("--only", action="append", default=[], help="dry run: only the paths under this prefix "
                       "(repeatable; a test on part of the tree)")
        p.add_argument("--tag", help="verify: the build (default: the latest)")
        p.add_argument("--all", action="store_true", help="verify: read every pack whole")
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 2
    try:
        if a.cmd == "dry-run":
            if not a.out:
                raise Fail("dry-run needs --out")
            global ONLY
            ONLY = tuple(a.only)
            return cmd_dry_run(a)
        if a.cmd == "publish":
            return cmd_publish(a)
        return cmd_verify(a)
    except Exception as e:
        if not isinstance(e, Fail):
            import traceback
            traceback.print_exc()
            e = "an unexpected error: %s: %s" % (type(e).__name__, e)
        print("FAILED: %s" % e, file=sys.stderr, flush=True)
        p = os.environ.get("GITHUB_STEP_SUMMARY")
        if p:
            with open(p, "a", encoding="utf-8") as f:
                f.write("\n**Failed:** %s\n" % e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
