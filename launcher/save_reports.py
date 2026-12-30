"""save_reports.py -- the launcher's "Save reports" button: every log and report of this PC in one zip, sorted, ready to
send (session tg, 2026-12-29; Dev launcher).

Berg, 2026-12-29 19:08 CET: "Add a button that saves all reports and logs and organizes them in a zip file saved to
desktop (path can be changed by the user) so that getting reports sent to me is faster and easier".

WHAT THE PLAYER SEES. Main page, card "Diagnostics", button "Save reports": a small window with the folder the zip goes
to (the Desktop; "Change..." picks another one, which is remembered), room for a name and for what happened (both
optional) and "Save zip". A few seconds later the zip is there and its folder opens with it selected. Nothing is sent.

THE ZIP, BROS_Reports_[<name>_]<date>_<time>.zip:
    START HERE.txt              who, when, what happened; what stands out (crashes, starts that failed, a game that is
                                not the official Steam release, a start with most plug-ins off); the patch and the PC in
                                short; every file with its size and date; what was left out and why
    1 Game log\\                 patch_ranked.log and the one before it
    2 Crash reports\\            the patch's crash and hang logs, the newest dumps
    3 Launcher\\                 the last launch reports with a fresh one of this moment, the console logs, the install report
    4 Online matches\\           the match recordings (BROS_Diagnostics), the room list's last state
    5 Plugin logs\\              every other log beside the exe and in ReBalanceOfSouls
    6 Settings\\                 the small text files the patch reads there
    7 Installed files.txt       the exe, the loader and every plugin with size and md5: who has which build
The other tools stay as they are: "Send diagnostics" and "Send recordings..." (they upload), BROS Diagnostic.bat (a full
examination of the PC) and BROS Launch Report.bat (for a launcher that does not open).

SMALL ENOUGH TO SEND. The zip stays under MAX_ZIP (9.5 MB: a plain Discord upload took 10 MB until August 2026, 20 MB
since). The order above is also the order of importance: when it gets full, old dumps, old recordings and the beginning of
very long logs are left out first, and START HERE.txt says so. The recordings of the advanced diagnostics (BROS_FullDiag,
half a GB an hour) are never in it; START HERE.txt names them and their own button.

PRIVACY. Every text is scrubbed before it is packed, by fulldiag.py's scrubber (the Windows user, the PC's name, this PC's
Steam account and persona names, user folders in paths, tokens, lobby data) and here: a Steam ID or a lobby's number
becomes a short code, <id:4f2a1c>, the same one for the same person in every zip, so that two players' logs of one match
can be read side by side without either's ID; other players' names in the log's own phrases become <name:..>; IP
addresses go. A crash dump is a copy of a small piece of the game's memory and cannot be scrubbed: the window says so.
Never read: files with "token", "secret" or "passw" in the name, the launcher's Json\\config.json, saves.

BY HAND:
    python launcher\\save_reports.py [<game folder>] [--out <folder>] [--name <name>] [--note "<what happened>"]

THE GAME (2026-12-30, session ai): START HERE.txt says whether the game folder is the official Steam release
(launcher/game_check.py, the check the launcher makes before a start) and how many plug-ins armed, declined or faulted
in the last start in patch_ranked.log; a copy that is not the official release, an older build, and a start with most
plug-ins off stand out. Without game_check.py those lines are simply not there.

Standard library only. No function here changes anything but the zip and the remembered folder.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import zipfile
import zlib

VERSION = "save-reports 1 (2026-12-29)"
EXE_NAME = "BLEACH_Rebirth_of_Souls.exe"
PLUGIN_DIR = "ReBalanceOfSouls"
MAX_ZIP = 9500000
SNAP_MINUTES = 3 * 24 * 60               # how far back the fresh launch report looks into what Windows recorded
MB = 1 << 20
LOG_CAP, OTHER_CAP, SETTING_CAP = 40 * MB, 8 * MB, 64 << 10          # the most that is read of one file (its end)
KEEP = {"crash": 40, "dump": 6, "launch": 20, "console": 12, "diag": 30, "setting": 150}
NEVER = re.compile(r"(?i)token|secret|passw|credential")
ERROR = "#ff8a80"

D_GAME, D_CRASH, D_LAUNCHER, D_ONLINE, D_PLUGIN, D_SETTING = (
    "1 Game log", "2 Crash reports", "3 Launcher", "4 Online matches", "5 Plugin logs", "6 Settings")
START, INSTALLED = "START HERE.txt", "7 Installed files.txt"


class SaveError(Exception):
    """Something the player has to know; the text is shown as it is."""


def _sibling(name):
    """Another module of this launcher (launch_report, fulldiag), or None. As a part of the package or beside this file."""
    try:
        import importlib
        if __package__:
            return importlib.import_module(__package__ + "." + name)
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)
        return importlib.import_module(name)
    except Exception:
        return None


# ------------------------------------------------------------------------------------------------ the folder, remembered
def _settings_path():
    root = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
    return os.path.join(root, "BROS Launcher", "save_reports.json")


def load_settings():
    try:
        with open(_settings_path(), encoding="utf-8") as f:
            o = json.load(f)
        return o if isinstance(o, dict) else {}
    except Exception:
        return {}


def save_settings(**new):
    """Best effort: a choice that cannot be remembered is asked for again next time."""
    try:
        o = load_settings()
        o.update(new)
        p = _settings_path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(o, f, indent=1)
        os.replace(p + ".tmp", p)
        return True
    except Exception:
        return False


def desktop_dir():
    """The player's Desktop, OneDrive's when Windows keeps it there."""
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf) == 0 and os.path.isdir(buf.value):
                return buf.value                   # CSIDL_DESKTOPDIRECTORY, as launcher/diagnostics.py finds it
        except Exception:
            pass
    d = os.path.join(os.path.expanduser("~"), "Desktop")
    return d if os.path.isdir(d) else os.path.expanduser("~")


def start_folder():
    """Where the zip goes unless the player says otherwise: his last choice while it exists, else the Desktop."""
    d = load_settings().get("folder")
    return d if isinstance(d, str) and os.path.isdir(d) else desktop_dir()


# ------------------------------------------------------------------------------------------------ what is replaced
_RX_ID64 = re.compile(r"(?<![0-9A-Za-z.])\d{17,20}(?![0-9A-Za-z])")
_RX_IDHEX = re.compile(r"(?i)(?<![0-9a-z])(?:0x)?0{0,7}(1100001[0-9a-f]{8})(?![0-9a-z])")
_RX_IP = re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])")
_KEEP_IP = ("0.0.0.0", "127.0.0.1", "255.255.255.255")
_RX_NAMES = (                                      # the phrases in which our logs name another player
    re.compile(r'(\bname ")([^"\r\n]+)(?=" \(member)'),
    re.compile(r'(\b(?:member|opponent|rival|peer|host|guest|players?) ")([^"\r\n]+)(?=")'),
    re.compile(r'(\bplayers "[^"\r\n]*" and ")([^"\r\n]+)(?=")'),
    re.compile(r'(\()([^()\r\n]+)(?=\) vs )'),
    re.compile(r'(\bvs [^()\r\n]*\()([^()\r\n]+)(?=\)[^\r\n]*\.mp4)'),
    re.compile(r'(<name:[0-9a-f]{6}>" / ")([^"\r\n]+)(?=")'))


def code(what, kind="id"):
    """The short stand-in of a Steam ID, a lobby's number or a name: the same in every zip. 24 bits, so many accounts share
    each code: it tells who is who inside one match, not which account it is."""
    return "<%s:%s>" % (kind, hashlib.sha256(("BROS reports " + str(what)).encode("utf-8")).hexdigest()[:6])


class Scrub(object):
    def __init__(self, base_dir=None):
        fd, lr = _sibling("fulldiag"), _sibling("launch_report")
        self.base = None
        try:
            self.base = fd.make_scrubber(base_dir)
        except Exception:
            if lr is not None:
                self.base = lr.scrub

    def __call__(self, t):
        t = _RX_ID64.sub(lambda m: code(int(m.group(0))), t)
        t = _RX_IDHEX.sub(lambda m: code(int(m.group(1), 16)), t)
        for rx in _RX_NAMES:
            t = rx.sub(lambda m: m.group(1) + (m.group(2) if m.group(2).startswith("<") else code(m.group(2), "name")), t)
        if self.base is None:
            raise SaveError("launcher/fulldiag.py and launcher/launch_report.py are missing: refresh the launcher first.")
        t = self.base(t)

        def ip(m):
            before = t[max(0, m.start() - 24):m.start()].lower()       # a driver's version looks like an address
            return m.group(0) if m.group(0) in _KEEP_IP or "ver" in before or "build" in before or "file" in before else "<ip>"
        return _RX_IP.sub(ip, t)


# ------------------------------------------------------------------------------------------------ what there is
class Item(object):
    """One file for the zip: where it goes, where it is, how much of it is read, how much it matters (small first)."""

    def __init__(self, folder, path, rank, cap=OTHER_CAP, raw=False, name=None):
        self.folder, self.path, self.rank, self.cap, self.raw = folder, path, rank, cap, raw
        self.name = name or os.path.basename(path)
        st = os.stat(path)
        self.size, self.mtime = st.st_size, st.st_mtime

    @property
    def entry(self):
        return self.folder + "/" + self.name


def _names(folder, rx):
    """The files of a folder whose name fits, newest first. A folder that is not there has none."""
    try:
        found = [n for n in os.listdir(folder) if re.search(rx, n, re.I) and not NEVER.search(n)]
    except OSError:
        return []
    out = []
    for n in found:
        p = os.path.join(folder, n)
        try:
            if os.path.isfile(p) and os.path.getsize(p):
                out.append((os.path.getmtime(p), p))
        except OSError:
            pass
    return [p for _t, p in sorted(out, reverse=True)]


def gather(base_dir, game, report_dir=None):
    """Every file that is wanted, in no order."""
    out = []

    def add(folder, paths, rank, **k):
        for i, p in enumerate(paths):
            try:
                out.append(Item(folder, p, rank + i * 0.001, **k))
            except OSError:
                pass
    game = game or ""
    plug = os.path.join(game, PLUGIN_DIR)
    if os.path.isdir(game):
        log = r"\.log(\.\d+)?$"
        add(D_GAME, _names(game, r"^patch_ranked\.log$"), 0, cap=LOG_CAP)
        add(D_GAME, _names(game, r"^patch_ranked\.log\.\d+$"), 1, cap=LOG_CAP)
        cl = os.path.join(game, "crashlogs")
        add(D_CRASH, _names(cl, r"\.log$")[:KEEP["crash"]], 2)
        dumps = _names(cl, r"\.dmp$")[:KEEP["dump"]]
        add(D_CRASH, dumps[:2], 5, cap=64 * MB, raw=True)
        add(D_CRASH, dumps[2:], 9, cap=64 * MB, raw=True)
        add(D_LAUNCHER, _names(game, r"^launcher_install_report.*\.txt$"), 3)
        diag = _names(os.path.join(game, "BROS_Diagnostics"), r"^diag_.*\.jsonl$")[:KEEP["diag"]]
        add(D_ONLINE, diag[:6], 6, cap=LOG_CAP)
        add(D_ONLINE, diag[6:], 10, cap=LOG_CAP)
        add(D_ONLINE, _names(plug, r"^online_room_check\.json$"), 6)
        add(D_PLUGIN, [p for p in _names(game, log) if not os.path.basename(p).lower().startswith("patch_ranked.log")], 7)
        add(D_PLUGIN, _names(plug, log), 7)
        add(D_PLUGIN, _names(game, r"^roomtrain_ot_(trace|crumbs)\.txt$"), 7)
        add(D_PLUGIN, _names(os.path.join(game, "ssrep"), r"\.result\.txt$")[:10], 8)
        for d in (game, plug):
            sets = [p for p in _names(d, r"\.(txt|ini)$") if os.path.getsize(p) <= SETTING_CAP
                    and not re.match(r"(?i)launcher_|roomtrain_ot_|read ?me|checksums", os.path.basename(p))]
            add(D_SETTING + ("/" + PLUGIN_DIR if d == plug else ""), sets[:KEEP["setting"]], 4, cap=SETTING_CAP)
    if report_dir:
        add(D_LAUNCHER, _names(report_dir, r"^launch_.*\.txt$")[:KEEP["launch"]], 3)
        add(D_LAUNCHER, _names(report_dir, r"^watcher_error\.txt$"), 3)
        add(D_LAUNCHER + "/console", _names(os.path.join(report_dir, "console"), r"^console_.*\.log$")[:KEEP["console"]], 3)
        add(D_LAUNCHER, _names(os.path.join(os.path.dirname(report_dir), "logs"), r"\.log(\.\d+)?$"), 3)
    if base_dir:
        add(D_LAUNCHER, _names(os.path.join(base_dir, "Json"), r"^(launcher_install_report|vanilla_report).*\.txt$"), 3)
    return out


def left_alone(game):
    """What is on this PC and never goes in: (what, how many, bytes, where it is sent from)."""
    out = []
    d = os.path.join(game or "", "BROS_FullDiag")
    try:
        subs = [os.path.join(d, n) for n in os.listdir(d) if re.match(r"\d{8}-\d{6}Z_p", n)]
        size = sum(os.path.getsize(os.path.join(s, f)) for s in subs for f in os.listdir(s)
                   if os.path.isfile(os.path.join(s, f)))
        if subs:
            out.append(("recordings of the advanced diagnostics", len(subs), size,
                        "Diagnostics > Advanced diagnostics > Send recordings..."))
    except OSError:
        pass
    return out


# ------------------------------------------------------------------------------------------------ START HERE.txt
def human(n):
    return "%d B" % n if n < 1000 else "%.0f KB" % (n / 1e3) if n < 999500 else "%.1f MB" % (n / 1e6)


def _when(t):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(t))


def _head(path, n=60000):
    try:
        with open(path, "rb") as f:
            return f.read(n).decode("utf-8", "replace")
    except OSError:
        return ""


def _tail(path, n):
    with open(path, "rb") as f:
        size = f.seek(0, 2)
        f.seek(max(0, size - n))
        b = f.read()
    if size > n:                                   # from the next whole line on
        k = b.find(b"\n")
        b = b[k + 1:] if 0 <= k < 100000 else b
    return b, size


def crashes(items, days=7, most=10):
    """The newest crash and hang logs, one line for each moment: (time, "what the log takes for the cause", closed?)."""
    found = {}
    for it in items:
        m = re.match(r"(?i)(crash|hang)(-unhandled)?-(\d{8}-\d{6})", it.name)
        if it.folder != D_CRASH or it.raw or not m or time.time() - it.mtime > days * 86400:
            continue
        t = _head(it.path, 6000)
        c = re.search(r"PROBABLE CULPRIT\s*\r?\n\s*([^\r\n]+)", t)
        line = (c.group(1).strip() if c else next((x.strip() for x in t.splitlines()[1:] if x.strip()), "?"))[:160]
        o = found.setdefault(m.group(3), [it.mtime, line, False, m.group(1).lower()])
        o[2] = o[2] or bool(m.group(2))
    out = sorted(found.values(), reverse=True)[:most]
    return [(t, ("the game hung: " if k == "hang" else "") + line, bool(un)) for t, line, un, k in out]


def game_facts(base_dir, game):
    """launcher/game_check.py's word on the game folder and on the last start in patch_ranked.log:
    ([what stands out], [the lines for THE PATCH]). ([], []) without the module; never raises."""
    gc = _sibling("game_check")
    out, facts = [], []
    if gc is None or not game:
        return out, facts
    try:
        r = gc.check(game, base_dir)
        ls = gc.lines(r)
        facts += ["Game: " + ls[0]] + ["  " + x for x in ls[1:]]
        if r.get("verdict") in ("unofficial", "older"):
            out.append(ls[0])
    except Exception as e:
        facts.append("Game: the check failed (%s)" % e)
    try:
        c = gc.plugin_counts(game)
    except Exception:
        c = None
    if c:
        a, d, f = len(c["armed"]), len(c["declined"]), len(c["faulted"])
        facts.append("Plug-ins in the last start of the game (%s in patch_ranked.log): %d armed, %d declined, %d faulted"
                     % (c["when"] or "?", a, d, f))
        if d > a:
            out.append("In the last start of the game most of the patch was off: %d of %d plug-ins declined to arm%s"
                       % (d, a + d + f, "; %d lines of the log say the game's code is not the code they were written for"
                          % c["not_this_build"] if c["not_this_build"] else ""))
        if f:
            out.append("In the last start of the game %d plug-in(s) faulted as they started: %s"
                       % (f, ", ".join(c["faulted"][:6])))
    return out, facts


def stands_out(items, game, base_dir=None):
    first = game_facts(base_dir, game)[0]
    out = []
    for t, line, closed in crashes(items):
        out.append("%s  %s%s" % (_when(t), line, "  -- the game closed" if closed else ""))
    if out:
        out.insert(0, "Crash reports of the last 7 days (newest first):")
    if os.path.exists(os.path.join(game or "", "crashlogs", "session.active")):
        out.append("The game is running, or its last session did not end cleanly (crashlogs\\session.active is there).")
    bad = [it for it in items if it.folder == D_LAUNCHER and time.time() - it.mtime < 7 * 86400
           and re.match(r"launch_\d{8}_\d{6}_(?!OK|SNAPSHOT)", it.name)]
    for it in bad[:5]:
        m = re.search(r"(?m)^RESULT: ([^\r\n]+)", _head(it.path, 4000))
        out.append("%s  a start of the game or the launcher: %s" % (_when(it.mtime), (m.group(1) if m else it.name)[:160]))
    return first + (out or ["No crash report and no failed start in the last 7 days."])


def _last(rx, text):
    m = None
    for m in re.finditer(rx, text):
        pass
    return m.group(1) if m else None


def patch_facts(base_dir, game):
    out = []
    lr = _sibling("launch_report")
    if lr is not None and base_dir:
        out.append("Launcher: commit %s" % lr._commit(base_dir))
    rep = _head(os.path.join(game or "", "launcher_install_report.txt"), 4000)
    for rx, what in ((r"(?m)^Version: ([^\r\n]+)", "Version installed last: %s"), (r"(?m)^(HEAD [^\r\n]+)", "Installed from: %s"),
                     (r"install report -- ([^\r\n]+)", "Installed at: %s")):
        m = re.search(rx, rep)
        if m:
            out.append(what % m.group(1).strip()[:200])
    try:
        b, _n = _tail(os.path.join(game or "", "patch_ranked.log"), LOG_CAP)
        c = _last(r"match code (\d{3,9}) loaded", b.decode("utf-8", "replace"))
        if c:
            out.append("Online code of the last start: %s (only the same code meets online)" % c)
    except OSError:
        out.append("There is no patch_ranked.log: the patch's loader has not run on this PC, or the game folder is another one")
    out += game_facts(base_dir, game)[1]
    return out or ["(nothing could be read)"]


def pc_facts():
    lr = _sibling("launch_report")
    try:
        if lr is None or os.name != "nt":
            return ["(not Windows)"]
        want = ("Windows:", "CPU:", "Memory:", "Graphics:", "Smart App Control:", "Steam:")
        return [x for x in lr.pc_facts(lr._Win()) if x.startswith(want)]
    except Exception as e:
        return ["(could not be read: %s)" % e]


def my_code():
    """The code this player has in the logs, while Steam is running."""
    lr = _sibling("launch_report")
    try:
        n = int(lr._reg("HKEY_CURRENT_USER", r"Software\Valve\Steam\ActiveProcess", "ActiveUser") or 0)
        return code(76561197960265728 + n) if n else None
    except Exception:
        return None


def installed_files(game):
    out = ["%-40s %12s  %-32s  %s" % ("file", "bytes", "md5", "changed")]
    plug = os.path.join(game or "", PLUGIN_DIR)
    ps = [os.path.join(game or "", EXE_NAME)] + sorted(_names(game or "", r"\.(dll|asi)$")) + sorted(_names(plug, r"\.dll$"))
    for p in ps:
        try:
            st = os.stat(p)
            h = hashlib.md5()
            with open(p, "rb") as f:
                for b in iter(lambda: f.read(MB), b""):
                    h.update(b)
            out.append("%-40s %12d  %s  %s" % (os.path.relpath(p, game), st.st_size, h.hexdigest(), _when(st.st_mtime)))
        except OSError as e:
            out.append("%-40s cannot be read: %s" % (os.path.basename(p), e.strerror or e))
    return "\r\n".join(out) + "\r\n"


# ------------------------------------------------------------------------------------------------ the zip
def _packed(data):
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return len(c.compress(data)) + len(c.flush())


def zip_name(name=""):
    who = re.sub(r"[^A-Za-z0-9_-]+", "", (name or "").replace(" ", "_"))[:24].strip("_-")
    return "BROS_Reports_%s%s.zip" % (who + "_" if who else "", time.strftime("%Y-%m-%d_%H%M"))


def build(base_dir, game, folder, name="", note="", progress=None, max_zip=MAX_ZIP, fresh=True):
    """Makes the zip in `folder`. Returns (its path, its size, the files in it, the notes on what was left out)."""
    say = progress or (lambda t: None)
    if not os.path.isdir(folder):
        raise SaveError("The folder does not exist any more:\n%s\n\nChoose another one." % folder)
    lr = _sibling("launch_report")
    say("Looking at this PC...")
    if fresh and lr is not None:
        try:
            lr.snapshot(game or None, SNAP_MINUTES)          # one more launch_*.txt, the newest: it goes in with the others
        except Exception as e:
            print("[save-reports] no fresh launch report: %s" % e)
    scrub = Scrub(base_dir)
    items = sorted(gather(base_dir, game, lr.report_dir() if lr else None), key=lambda i: (i.rank, -i.mtime))
    path = os.path.join(folder, zip_name(name))
    k = 2
    while os.path.exists(path):
        path = os.path.join(folder, zip_name(name)[:-4] + "_%d.zip" % k)
        k += 1
    tmp = path + ".tmp"
    notes, done, seen = [], [], set()
    room = max_zip - 60000                         # START HERE.txt and the zip's own list
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            def put(entry, data, mtime):
                zi = zipfile.ZipInfo(entry, time.localtime(max(mtime, 315619200))[:6])
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                z.writestr(zi, data, zipfile.ZIP_DEFLATED, 9)
                return z.getinfo(entry).compress_size + 2 * len(entry) + 100

            say("Listing the installed files...")
            room -= put(INSTALLED, scrub(installed_files(game)).encode("utf-8"), time.time())
            for n, it in enumerate(items):
                say("Packing %d of %d: %s" % (n + 1, len(items), it.name))
                entry = it.entry
                if entry.lower() in seen:
                    continue
                try:
                    data, size = _tail(it.path, it.cap)
                except OSError as e:
                    notes.append("%s: could not be read (%s)" % (entry, e.strerror or e))
                    continue
                if it.raw and size > it.cap:
                    notes.append("%s: left out, %s" % (entry, human(size)))
                    continue
                if not it.raw:
                    data = scrub(data.decode("utf-8", "replace")).encode("utf-8")
                cut = size > it.cap
                if len(data) + 200 > room:         # it may not fit: what does it take packed?
                    need = _packed(data) + 2 * len(entry) + 100
                    if need > room and not it.raw and it.rank < 5 and room > 200000:
                        while need > room and len(data) > 4096:       # its end is worth more than nothing
                            data = data[-int(len(data) * min(0.9, 0.95 * room / need)):]
                            data = data[data.find(b"\n") + 1:]
                            need = _packed(data) + 2 * len(entry) + 100
                        cut = True
                    if need > room:
                        notes.append("%s: left out, no room (%s, %s)" % (entry, human(size), _when(it.mtime)))
                        continue
                if cut:
                    notes.append("%s: only its last %s of %s" % (entry, human(len(data)), human(size)))
                room -= put(entry, data, it.mtime)
                seen.add(entry.lower())
                done.append((entry, size, it.mtime))
            say("Writing the summary...")
            for what, count, size, where in left_alone(game):
                notes.append("%s: %d, %s; too big for this zip, they are sent from %s" % (what, count, human(size), where))
            put(START, start_text(base_dir, game, name, note, items, done, notes), time.time())
        with zipfile.ZipFile(tmp) as z:
            broken = z.testzip()
        if broken:
            raise SaveError("The zip could not be written properly (%s). Try again, or choose another folder." % broken)
        os.replace(tmp, path)
    except OSError as e:
        raise SaveError("The zip could not be written to\n%s\n\n%s\n\nChoose another folder." % (folder, e.strerror or e))
    finally:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
    return path, os.path.getsize(path), done, notes


def start_text(base_dir, game, name, note, items, done, notes):
    scrub = Scrub(base_dir)
    me = my_code()
    lines = ["BROS reports -- %s" % time.strftime("%Y-%m-%d %H:%M (UTC%z)"),
             "made by the launcher's Save reports button, " + VERSION, "",
             "From: %s" % ((name or "").strip() or "(no name given)")]
    if me:
        lines.append("In the logs this player is %s" % me)
    lines += ["", "WHAT HAPPENED", *("  " + x for x in ((note or "").strip().splitlines() or ["(nothing was written)"])),
              "", "WHAT STANDS OUT", *("  " + scrub(x) for x in stands_out(items, game, base_dir)),
              "", "THE PATCH", *("  " + scrub(x) for x in patch_facts(base_dir, game)),
              "  Game folder: %s" % scrub(game or "(not known)"),
              "", "THIS PC", *("  " + scrub(x) for x in pc_facts()),
              "", "THE FILES (size on the PC, last written)"]
    for entry, size, mtime in sorted(done):
        lines.append("  %-64s %9s  %s" % (entry, human(size), _when(mtime)))
    lines += ["", "LEFT OUT OR CUT", *("  " + scrub(x) for x in (notes or ["Nothing."])), "",
              "ABOUT NAMES",
              "  Steam IDs, player names, the Windows user, the PC's name and IP addresses are replaced in every text.",
              "  <id:......> and <name:......> stand for the same person in every zip, so two players' logs can be compared.",
              "  Crash dumps (.dmp) are pieces of the game's memory and are packed as they are."]
    return "\r\n".join(lines).encode("utf-8-sig") + b"\r\n"


def show_in_folder(path):
    """The folder with the zip selected, ready to be dragged into a chat. Never raises."""
    try:
        if os.name == "nt":
            subprocess.Popen('explorer /select,"%s"' % os.path.normpath(path))
            return True
        subprocess.Popen(["open", "-R", path] if sys.platform == "darwin" else ["xdg-open", os.path.dirname(path)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception:
        return False


# ------------------------------------------------------------------------------------------------ the window
TITLE = "Save reports"
INTRO = ("Puts your game logs, crash reports and launcher logs into one zip. Send it to Berg on Discord. Nothing is sent by "
         "itself.")
PRIVACY = ("Steam IDs, names and IP addresses are taken out of the texts. Crash dumps are small copies of the game's memory "
           "and can still hold your Steam ID.")


def _theme(theme):
    th = {"bg": "#241129", "panel": "#2e1736", "fg": "#f1e4f5", "muted": "#b9a3c4", "gold": "#e6b450",
          "button_bg": "#3a2144", "font": ("Segoe UI", 10), "small": ("Segoe UI", 9), "title": ("Segoe UI", 13, "bold")}
    th.update(theme or {})
    return th


def open_window(parent, base_dir, game, theme=None, ask_folder=None, opener=show_in_folder):
    """The "Save reports" window (modal). ask_folder and opener are there for the tests."""
    import tkinter as tk
    from tkinter import filedialog
    th = _theme(theme)
    win = tk.Toplevel(parent)
    win.title(TITLE)
    win.configure(bg=th["bg"])
    win.transient(parent)
    win.resizable(False, False)
    pad = {"padx": 14}
    wide = 470
    state = {"busy": False, "result": None, "progress": "", "folder": start_folder(), "path": None}

    def label(text, font="small", fg="fg", **k):
        w = tk.Label(k.pop("master", win), text=text, font=th[font], bg=k.pop("bg", th["bg"]), fg=th[fg], justify="left",
                     wraplength=k.pop("wrap", wide), anchor="w")
        return w
    label(TITLE, "title", "gold").pack(anchor="w", pady=(12, 4), **pad)
    label(INTRO).pack(anchor="w", **pad)

    box = tk.Frame(win, bg=th["panel"], padx=10, pady=7)
    box.pack(fill="x", pady=(10, 8), **pad)
    label("Save to", fg="gold", master=box, bg=th["panel"]).grid(row=0, column=0, sticky="w")
    where = label("", master=box, bg=th["panel"], wrap=wide - 130)
    where.grid(row=1, column=0, sticky="w")

    def button(master, text, command, gold=False):
        return tk.Button(master, text=text, font=th["font"], bg=th["gold"] if gold else th["button_bg"],
                         fg="#241129" if gold else th["fg"], activebackground=th["gold"] if gold else th["button_bg"],
                         activeforeground="#241129" if gold else th["fg"], disabledforeground=th["muted"], relief="flat", bd=0,
                         highlightthickness=0, padx=14, pady=4, cursor="hand2", command=command)

    def change():
        if state["busy"]:
            return
        d = (ask_folder or (lambda **k: filedialog.askdirectory(**k)))(parent=win, initialdir=state["folder"], mustexist=True,
                                                                       title="Where should the zip go?")
        if d:
            state["folder"] = os.path.normpath(d)
            save_settings(folder=state["folder"])
            show()
    change_btn = button(box, "Change...", change)
    change_btn.grid(row=0, column=1, rowspan=2, sticky="e", padx=(10, 0))
    box.grid_columnconfigure(0, weight=1)

    label("Your name (optional)", fg="muted").pack(anchor="w", **pad)
    field = dict(font=th["small"], bg=th["panel"], fg=th["fg"], insertbackground=th["fg"], relief="flat", bd=4,
                 highlightthickness=1, highlightbackground=th["button_bg"], highlightcolor=th["gold"])
    who = tk.Entry(win, width=34, **field)
    who.insert(0, str(load_settings().get("name") or "")[:40])
    who.pack(anchor="w", pady=(1, 6), **pad)
    label("What happened, and when? (optional)", fg="muted").pack(anchor="w", **pad)
    what = tk.Text(win, height=4, width=40, wrap="word", **field)
    what.pack(fill="x", pady=(1, 6), **pad)
    label(PRIVACY, fg="muted").pack(anchor="w", **pad)
    status = label("", "font")
    status.pack(anchor="w", pady=(8, 2), **pad)
    row = tk.Frame(win, bg=th["bg"])
    row.pack(fill="x", pady=(4, 12), **pad)

    def show():
        where.config(text=state["folder"])

    def set_busy(b):
        state["busy"] = b
        for w in (save_btn, change_btn, close_btn):
            w.config(state="disabled" if b else "normal")

    def poll():
        try:
            r = state["result"]
            if r is None:
                status.config(text=state["progress"] or "Working...", fg=th["muted"])
                win.after(120, poll)
                return
            state["result"] = None
            set_busy(False)
            if r[0] == "ok":
                state["path"] = r[1]
                status.config(text="Saved: %s (%s). Send it to Berg on Discord." % (os.path.basename(r[1]), human(r[2])),
                              fg=th["gold"])
                open_btn.config(state="normal")
                opener(r[1])
            else:
                status.config(text=r[1], fg=ERROR)
        except tk.TclError:
            pass                                    # the window is gone

    def work(folder, name, note):
        # a worker thread: no tkinter object is touched here, everything goes through `state`
        try:
            p, size, _done, _notes = build(base_dir, game, folder, name, note, lambda t: state.update(progress=t))
            state["result"] = ("ok", p, size)
        except SaveError as e:
            state["result"] = ("error", str(e))
        except Exception as e:
            print("[save-reports] %r" % e)
            state["result"] = ("error", "Something went wrong: %s" % e)

    def save():
        if state["busy"]:
            return
        name = who.get().strip()[:40]
        save_settings(name=name)
        set_busy(True)
        open_btn.config(state="disabled")
        state.update(progress="", result=None)
        threading.Thread(target=work, args=(state["folder"], name, what.get("1.0", "end")), daemon=True).start()
        poll()

    def close():
        if not state["busy"]:
            try:
                win.grab_release()
            except tk.TclError:
                pass
            win.destroy()

    save_btn = button(row, "Save zip", save, gold=True)
    open_btn = button(row, "Open folder", lambda: state["path"] and opener(state["path"]))
    open_btn.config(state="disabled")
    close_btn = button(row, "Close", close)
    save_btn.pack(side="left")
    open_btn.pack(side="left", padx=8)
    close_btn.pack(side="right")
    show()
    win.protocol("WM_DELETE_WINDOW", close)
    win.bind("<Escape>", lambda e: close())
    win.update_idletasks()
    try:
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - win.winfo_reqwidth()) // 2)
        win.geometry("+%d+%d" % (max(0, x), max(0, parent.winfo_rooty() + 30)))
    except Exception:
        pass
    win.grab_set()
    win.parts = {"save": save_btn, "change": change_btn, "open": open_btn, "close": close_btn, "status": status, "where": where,
                 "name": who, "note": what, "state": state}
    return win


# ------------------------------------------------------------------------------------------------ by hand
def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog="save_reports.py", description="Every log and report of this PC in one zip.")
    ap.add_argument("game", nargs="?", help="the folder that holds %s (default: the launcher's own setting)" % EXE_NAME)
    ap.add_argument("--out", help="where the zip goes (default: the folder chosen last, else the Desktop)")
    ap.add_argument("--name", default="")
    ap.add_argument("--note", default="")
    a = ap.parse_args(argv)
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    lr = _sibling("launch_report")
    game = a.game or (lr._game_from_config(base) if lr else None)
    try:
        p, size, done, notes = build(base, game, a.out or start_folder(), a.name, a.note, lambda t: print("  " + t))
    except SaveError as e:
        print("\n%s" % e)
        return 1
    print("\n  %s\n  %s, %d files%s" % (p, human(size), len(done), ", %d notes in %s" % (len(notes), START) if notes else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
