"""The launcher finds the game by itself (session tg, 2026-12-31; the same file in the Dev launcher and the public one).

Berg, 2026-12-31: "let's add automatic game detection where the launcher finds the game by itself during a first start
instead of waiting for the player to find it. Cuz some people really are that bad with computers we have to make it
even more seamless". Until then a first start said "BLEACH_Rebirth_of_Souls.exe not found. You can find it in your
steam folder" and opened a file dialog.

WHERE IT LOOKS, one after the other, until there is a folder with BLEACH_Rebirth_of_Souls.exe in it:
  1. the folder of the last start (Json/config.json's GAME_PATH). When the game is still there, nothing else happens.
  2. Steam's own records: where Steam is (the registry, the steam:// link's program, the usual folders), its list of
     libraries (libraryfolders.vdf, the old form too) and the game's entry in each (appmanifest_1689620.acf).
  3. Windows' list of installed programs ("Steam App 1689620").
  4. every disk: first the folders that hold a Steam library near the top, then everything else, nearest folders
     first, without Windows' own folders and without the patch's.
1 to 3 take a moment and show nothing: a player with the game in Steam never sees any of this. A window comes up only
when the search takes longer than half a second. When nothing is found it says why, as far as that can be known (Steam
is still downloading the game, Steam has it as installed but its files are gone, the disk of the last start is not
connected, the game is not installed). As long as the window is up it looks at 1 to 3 again every few seconds: the
moment the game is there, the launcher goes on without a click. While Steam is still installing it the launcher waits,
the exe there or not: a patch put into half a game would take the other half for its own.

A copy in a Steam library is taken without a question. One found anywhere else may be a backup, and the launcher puts
the patch into what it is given, so the player is shown those and clicks his. When only the exe is gone (a virus scanner
took it) the folder stays, as long as the launcher has its own copy of the exe there: a launch puts it back.

ensure() is what the launcher calls. It returns the folder with forward slashes, as Tk's file dialog gives it (the
launcher compares its paths as text), or "" when the player closed the window. choose() is the "Change game path"
button. Only names are read, nothing is written; the launcher saves the folder.

    python launcher/find_game.py            what would be found on this PC, and how
"""
from __future__ import annotations

import collections
import os
import re
import sys
import threading
import time

APP_ID = "1689620"
EXE_NAME = "BLEACH_Rebirth_of_Souls.exe"
FOLDER = "BLEACH Rebirth of Souls"
INSTALL_URL = "steam://install/" + APP_ID
REPAIR_URL = "steam://validate/" + APP_ID
STORE_URL = "https://store.steampowered.com/app/" + APP_ID
BACKUP = "_launcher_vanilla_backup"                     # the launcher's own copies of the game's files, the exe too
WHOLE = ("00high", "motion", "script", "sound")         # a copy found on a disk is the game with two of these beside it

QUIET_SECONDS = 0.5             # a search shorter than this shows no window
DISK_SECONDS = 90               # the longest the disks are searched
GONE_SECONDS = 20               # ... when the disk of the last start is not there: it may have another letter now
DEPTH = 9                       # folders deep, from a disk's top
AGAIN_MS = 3000                 # how often the window looks at Steam's records again
READY, QUEUED = 4, 2 | 512      # StateFlags in Steam's entry: installed; an update or the download waits
BUSY = 0x100 | 0x400 | 0x20000 | 0x40000 | 0x80000 | 0x100000 | 0x200000 | 0x400000      # Steam is at the files now
SKIP = {"windows", "windows.old", "$recycle.bin", "$windows.~bt", "$windows.~ws", "$winreagent", "$sysreset",
        "system volume information", "recovery", "perflogs", "msocache", "config.msi", "windowsapps", "winsxs",
        "programdata", "appdata", "application data", "node_modules", "__pycache__", ".git", "site-packages",
        BACKUP, "rebalance-parked"}
FIRST = ("steam", "game", "jogo", "juego", "spiel", "jeux", "giochi", "bleach", "rebirth", "library", "program")

WINDOWS = sys.platform == "win32"

# the launcher's colours (launcher/update_window.py)
BG, PANEL, BORDER, TEXT, MUTED = "#1c0e23", "#2a1734", "#43284f", "#efe1f4", "#b79bc4"
GOLD, GOLD_HOVER, BTN_BG, BTN_HOVER = "#e3b34f", "#f0c66a", "#3a2144", "#4c2c59"
OK_GREEN, BAD_RED, WARN = "#7fd796", "#ff7a7a", "#f2b45a"


# ---- folders ----------------------------------------------------------------------------------------------------
def is_game(folder):
    """BLEACH_Rebirth_of_Souls.exe is in this folder."""
    try:
        return bool(folder) and os.path.isfile(os.path.join(folder, EXE_NAME))
    except (OSError, ValueError):
        return False


def has_folders(folder):
    """The game's own folders are in this one."""
    try:
        names = {n.lower() for n in os.listdir(folder)} if folder else set()
    except (OSError, ValueError):
        return False
    return sum(n in names for n in WHOLE) >= 2


def is_whole(folder):
    """The exe with the game's own folders beside it, not a lone exe somebody kept."""
    return is_game(folder) and has_folders(folder)


def can_mend(folder):
    """The exe is gone and a launch puts it back: the game's folders are there, and the launcher's copy of the exe."""
    return has_folders(folder) and is_game(os.path.join(folder, BACKUP))


def in_library(folder):
    """The folder is where Steam puts a game."""
    up = os.path.dirname(os.path.abspath(folder)).replace("\\", "/").lower().split("/")
    return up[-2:] == ["steamapps", "common"]


def lost_disk(folder):
    """"E:" when the folder is on a disk that is not there now, else ""."""
    drive = os.path.splitdrive(folder)[0]
    return drive.upper() if WINDOWS and drive and not os.path.isdir(drive + "\\") else ""


def _key(path):
    return os.path.normcase(os.path.abspath(path))


def same_folder(a, b):
    """Two ways to write one folder (slashes, capitals, a slash at the end)."""
    return bool(a) and bool(b) and _key(a) == _key(b)


def tidy(path):
    """The folder as the launcher keeps it: the names as they are written on the disk (the registry gives Steam's in
    small letters), forward slashes on Windows."""
    path = os.path.abspath(path)
    if not WINDOWS:
        return path
    drive, rest = os.path.splitdrive(path)
    out = drive.upper() + os.sep if len(drive) == 2 else drive + os.sep
    for part in [p for p in rest.split(os.sep) if p]:
        try:
            part = next((n for n in os.listdir(out) if n.lower() == part.lower()), part)
        except OSError:
            pass
        out = os.path.join(out, part)
    return out.replace("\\", "/")


def shown(path):
    """The folder as a player knows it."""
    return path.replace("/", "\\") if WINDOWS else path


def _masked(path):
    """For the log, which players send around: without the name of their Windows account."""
    return re.sub(r"(?i)([\\/](?:users|home)[\\/])[^\\/]+", r"\1<user>", path)


# ---- Steam's records --------------------------------------------------------------------------------------------
def _reg(hive, key, name):
    """A text out of the registry, whichever of its two halves has it; "" when it is not there."""
    try:
        import winreg
    except ImportError:
        return ""
    for view in (0, winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(getattr(winreg, hive), key, 0, winreg.KEY_READ | view) as k:
                v = winreg.QueryValueEx(k, name)[0]
            if isinstance(v, str) and v.strip():
                return v.strip()
        except OSError:
            pass
    return ""


def _unique(paths):
    out, seen = [], set()
    for p in paths:
        if p and _key(p) not in seen:
            seen.add(_key(p))
            out.append(p)
    return out


def steam_roots():
    """The folders where Steam itself is installed, the registry's first."""
    if WINDOWS:
        out = [_reg("HKEY_CURRENT_USER", r"Software\Valve\Steam", "SteamPath"),
               _reg("HKEY_LOCAL_MACHINE", r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
               _reg("HKEY_LOCAL_MACHINE", r"SOFTWARE\Valve\Steam", "InstallPath")]
        for hive, key in (("HKEY_CLASSES_ROOT", r"steam\Shell\Open\Command"),
                          ("HKEY_CURRENT_USER", r"Software\Classes\steam\Shell\Open\Command")):
            m = re.match(r'\s*"([^"]+)"|\s*(\S+\.exe)', _reg(hive, key, ""), re.I)
            if m:
                out.append(os.path.dirname(m.group(1) or m.group(2)))
        out += [os.path.join(os.environ[v], "Steam") for v in ("ProgramFiles(x86)", "ProgramFiles", "ProgramW6432")
                if os.environ.get(v)]
    else:
        home = os.path.expanduser("~")
        out = [os.path.join(home, *p.split("/")) for p in (
            ".steam/steam", ".steam/root", ".local/share/Steam", ".var/app/com.valvesoftware.Steam/.local/share/Steam",
            ".var/app/com.valvesoftware.Steam/data/Steam", "snap/steam/common/.local/share/Steam",
            "Library/Application Support/Steam")]
        for bottles in ("Library/Application Support/CrossOver/Bottles",
                        "Library/Containers/com.isaacmarovitz.Whisky/Bottles", ".wine"):
            top = os.path.join(home, *bottles.split("/"))
            try:
                tops = [top] if os.path.isdir(os.path.join(top, "drive_c")) else [os.path.join(top, n)
                                                                                 for n in sorted(os.listdir(top))]
            except OSError:
                tops = []
            out += [os.path.join(t, "drive_c", "Program Files (x86)", "Steam") for t in tops]
    return [p for p in _unique(out) if os.path.isdir(p)]


def _read(path):
    try:
        with open(path, "rb") as f:
            b = f.read(4 << 20)
    except OSError:
        return ""
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("mbcs" if WINDOWS else "latin-1", "replace")


def _vdf_text(s):
    return re.sub(r"\\(.)", r"\1", s)


def _of_bottle(root, path):
    """A Windows path out of the Steam of a CrossOver bottle, as this computer has it."""
    m = re.match(r"([A-Za-z]):[\\/]*(.*)", path)
    if WINDOWS or not m:
        return path
    rest = [p for p in re.split(r"[\\/]+", m.group(2)) if p]
    at = root.find(os.sep + "drive_c" + os.sep)
    if at < 0 or m.group(1).lower() not in "cz":
        return path
    return os.path.join(root[:at], "drive_c", *rest) if m.group(1).lower() == "c" else os.path.join(os.sep, *rest)


def steam_libraries(roots=None):
    """Every Steam library's folder (the one that holds steamapps): Steam's own and those of its list."""
    out = []
    for root in steam_roots() if roots is None else roots:
        out.append(root)
        for sub in ("steamapps", "config", "SteamApps"):
            t = _read(os.path.join(root, sub, "libraryfolders.vdf"))
            found = re.findall(r'"path"\s+"((?:[^"\\]|\\.)*)"', t, re.I)
            found += [v for v in re.findall(r'^\s*"\d+"\s+"((?:[^"\\]|\\.)*)"', t, re.M) if "\\" in v or "/" in v]
            out += [_of_bottle(root, _vdf_text(v)) for v in found]
    return _unique(out)


class Entry(object):
    """The game's entry in one library: its folder, .ready (installed), .busy (Steam is at its files now), .queued (it
    waits its turn), when it was last used."""

    def __init__(self, folder, flags, stamp):
        self.folder, self.stamp = folder, stamp
        self.ready, self.busy, self.queued = bool(flags & READY), bool(flags & BUSY), bool(flags & QUEUED)


def steam_entries(libraries=None):
    out = []
    for lib in steam_libraries() if libraries is None else libraries:
        for apps in ("steamapps", "SteamApps"):
            t = _read(os.path.join(lib, apps, "appmanifest_%s.acf" % APP_ID))
            if not t:
                continue

            def value(name, t=t):
                m = re.search(r'"%s"\s+"((?:[^"\\]|\\.)*)"' % name, t, re.I)
                return _vdf_text(m.group(1)) if m else ""

            def number(name):
                return int(value(name)) if value(name).isdigit() else 0
            out.append(Entry(os.path.join(lib, apps, "common", value("installdir") or FOLDER),
                             number("StateFlags"), max(number("LastPlayed"), number("LastUpdated"))))
            break
    return out


class Known(object):
    """What Steam and Windows say, without a look at the disks. .folder "" when the game is not there: .waiting when
    Steam is installing it, .broken when Steam has it as installed all the same. .busy: it is there, and Steam is at its
    files."""

    def __init__(self):
        self.folder, self.how, self.waiting, self.broken, self.busy = "", "", False, False, False
        self.roots = steam_roots()
        self.libraries = steam_libraries(self.roots)
        entries = steam_entries(self.libraries)
        there = sorted((e for e in entries if e.ready and is_game(e.folder)), key=lambda e: e.stamp, reverse=True)
        if there:
            self.folder, self.how, self.busy = there[0].folder, "Steam's own entry", there[0].busy
            return
        self.waiting = any(e.busy or (e.queued and not e.ready) for e in entries)
        if self.waiting:
            return
        for lib in self.libraries:
            p = os.path.join(lib, "steamapps", "common", FOLDER)
            if is_whole(p):
                self.folder, self.how = p, "a Steam library"
                return
        if WINDOWS:
            p = _reg("HKEY_LOCAL_MACHINE",
                     r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam App " + APP_ID, "InstallLocation")
            if is_game(p):
                self.folder, self.how = p, "Windows' list of programs"
                return
        for e in entries:
            if e.ready and can_mend(e.folder):
                self.folder, self.how = e.folder, "Steam's own entry, the exe is missing"
                return
        self.broken = any(e.ready for e in entries)


# ---- the disks --------------------------------------------------------------------------------------------------
def disks():
    """The tops of the disks to search: built-in ones first, then sticks and cards; no network and no DVD."""
    if not WINDOWS:
        return [p for p in [os.path.expanduser("~"), "/mnt", "/media", "/run/media", "/Volumes"] if os.path.isdir(p)]
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.SetErrorMode(k.SetErrorMode(1) | 1)                      # an empty card reader opens no box
        bits = k.GetLogicalDrives()
        tops = ["%s:\\" % chr(65 + i) for i in range(26) if bits >> i & 1]
        kinds = {t: k.GetDriveTypeW(ctypes.c_wchar_p(t)) for t in tops}
        return [t for t in tops if kinds[t] == 3] + [t for t in tops if kinds[t] == 2]
    except Exception:
        return [d for d in ("%s:\\" % chr(65 + i) for i in range(2, 26)) if os.path.isdir(d)]


def _folders(path):
    """The folders in a folder, and whether the game's exe is there. Links to other folders are not followed."""
    out, exe = [], False
    try:
        with os.scandir(path) as it:
            for e in it:
                try:
                    n = e.name.lower()
                    if n == EXE_NAME.lower():
                        exe = exe or e.is_file()
                    elif n not in SKIP and e.is_dir(follow_symlinks=False):
                        if not (getattr(e.stat(follow_symlinks=False), "st_file_attributes", 0) & 0x400):
                            out.append(e.path)
                except OSError:
                    pass
    except OSError:
        pass
    return out, exe


def search_disks(tops, skip=(), step=None, stop=None, seconds=DISK_SECONDS):
    """Folders on these disks that hold the whole game: (inside a Steam library, elsewhere). The search ends at the
    first one inside a Steam library. step(top) is told where it is, stop() ends it."""
    skip = {_key(p) for p in skip if p}
    end, steam, other = time.monotonic() + seconds, [], []
    todo = collections.deque((t, 0, t) for t in tops)
    while todo:
        if (stop and stop()) or time.monotonic() > end:
            break
        path, depth, top = todo.popleft()
        if step:
            step(top)
        subs, exe = _folders(path)
        if exe and is_whole(path):
            if in_library(path):
                steam.append(path)
                break
            other.append(path)
            continue
        for sub in subs:
            name = os.path.basename(sub).lower()
            if _key(sub) in skip:
                continue
            if name == "steamapps":
                p = os.path.join(sub, "common", FOLDER)
                if is_whole(p):
                    return [p], other
            if depth + 1 < DEPTH:
                if any(w in name for w in FIRST):
                    todo.appendleft((sub, depth + 1, top))
                else:
                    todo.append((sub, depth + 1, top))
    return steam, other


class Search(threading.Thread):
    """The whole search on a thread of its own. .done, then .folder, or .others for the player to look at, or neither;
    .known is what Steam's records said, .gone the disk of the last start when it is not there, .place where it is."""

    def __init__(self, skip=(), saved=""):
        threading.Thread.__init__(self, daemon=True)
        self.skip, self.saved = skip, saved
        self.known, self.folder, self.how, self.others, self.place = None, "", "", [], ""
        self.done, self.halt, self.gone = False, False, ""

    def run(self):
        try:
            mend = can_mend(self.saved)
            if not (mend and not in_library(self.saved)):          # a copy of his own that only lacks the exe stays his
                self.known = Known()
                self.folder, self.how = self.known.folder, self.known.how
            if not self.folder and mend and not (self.known and self.known.roots):
                self.folder, self.how = self.saved, "the folder of the last start, the exe is missing"
            if not self.folder and not self.known.waiting and not self.halt:
                self.gone = lost_disk(self.saved)
                steam, self.others = search_disks(disks(), self.skip, self._step, lambda: self.halt,
                                                  GONE_SECONDS if self.gone else DISK_SECONDS)
                if steam:
                    self.folder, self.how = steam[0], "a Steam library on " + self.place
        except Exception as e:                  # a search that breaks is a search that found nothing
            self.how = "%s: %s" % (type(e).__name__, e)
        self.done = True

    def _step(self, top):
        self.place = top


# ---- what the player picks --------------------------------------------------------------------------------------
def of_pick(path):
    """The game's folder for a file or folder the player picked: itself, the ones above it, the game inside it. ""
    when there is no game."""
    if not path:
        return ""
    at = os.path.abspath(path)
    tries = []
    for _ in range(4):
        tries.append(at)
        at = os.path.dirname(at)
    base = tries[0] if os.path.isdir(tries[0]) else os.path.dirname(tries[0])
    tries += [os.path.join(base, *p) for p in ((FOLDER,), ("common", FOLDER), ("steamapps", "common", FOLDER))]
    return next((tidy(p) for p in tries if is_game(p)), "")


def _start_folder(known, saved):
    """Where the file dialog opens: the last folder that still exists on the way to the game."""
    for p in [saved] + [os.path.join(lib, "steamapps", "common", FOLDER) for lib in (known.libraries if known else [])]:
        for q in (p, os.path.dirname(p) if p else ""):
            if q and os.path.isdir(q):
                return q
    return None


def ask_file(parent, known=None, saved=""):
    """Windows' own dialog. The file picked, "" when it was closed."""
    from tkinter import filedialog
    return filedialog.askopenfilename(
        parent=parent, title="Select BLEACH_Rebirth_of_Souls.exe", initialdir=_start_folder(known, saved),
        filetypes=[("BLEACH Rebirth of Souls", EXE_NAME), ("Programs", "*.exe")]) or ""


def choose(parent, saved=""):
    """The "Change game path" button: the folder picked, "" when the player closed the dialog. A pick without the game
    is said, and asked again."""
    from tkinter import messagebox
    while True:
        p = ask_file(parent, None, saved)
        if not p:
            return ""
        folder = of_pick(p)
        if folder:
            return folder
        messagebox.showerror("Not the game's folder", "There is no BLEACH_Rebirth_of_Souls.exe in that folder.\n\n"
                             + WHERE, parent=parent)


WHERE = "In Steam: right-click BLEACH Rebirth of Souls, Manage, Browse local files. That folder is the one."


# ---- the window -------------------------------------------------------------------------------------------------
class _Window(object):
    """Up only while the search takes its time, and when nothing was found. .answer: the folder, "" = closed."""

    def __init__(self, parent, search, saved):
        import tkinter as tk
        self.tk, self.parent, self.search, self.saved = tk, parent, search, saved
        self.answer, self.anim, self.look, self.jobs, self.screen = "", 0, None, {}, "searching"
        t = self.top = tk.Toplevel(parent)
        t.withdraw()
        t.title(parent.title() or "ReBalance of Souls")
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
                if WINDOWS and os.path.exists(ico):
                    t.iconbitmap(ico)
        except Exception:
            pass
        try:
            self.s = max(1.0, float(t.winfo_fpixels("1i")) / 96.0)
        except Exception:
            self.s = 1.0
        self.F, self.W = "Segoe UI" if WINDOWS else "DejaVu Sans", int(520 * self.s)
        outer = tk.Frame(t, bg=BG, padx=int(24 * self.s), pady=int(18 * self.s))
        outer.pack(fill="both", expand=True)
        head = tk.Frame(outer, bg=BG)
        head.pack(fill="x")
        tk.Label(head, text="ReBalance of Souls", font=(self.F, 16, "bold"), bg=BG, fg=GOLD).pack(side="left")
        tk.Frame(outer, bg=BORDER, height=1).pack(fill="x", pady=(10, 12))
        self.body, self.foot = tk.Frame(outer, bg=BG), tk.Frame(outer, bg=BG)
        self.body.pack(fill="both", expand=True)
        self.foot.pack(fill="x", pady=(int(16 * self.s), 0))
        self.bar = None
        t.protocol("WM_DELETE_WINDOW", self.close)

    # -- the pieces
    def _clear(self):
        for w in list(self.body.winfo_children()) + list(self.foot.winfo_children()):
            w.destroy()
        self.bar = None
        self.tk.Frame(self.body, bg=BG, width=self.W, height=1).pack(anchor="w")

    def _label(self, text, size=10, fg=TEXT, bold=False, pady=(0, 0), parent=None):
        lab = self.tk.Label(parent or self.body, text=text, font=(self.F, size, "bold" if bold else "normal"),
                            bg=(parent or self.body)["bg"], fg=fg, justify="left", anchor="w",
                            wraplength=self.W - int(8 * self.s))
        lab.pack(fill="x", pady=pady)
        return lab

    def _button(self, text, cmd, primary=False, side="right", parent=None):
        bg, hov, fg = (GOLD, GOLD_HOVER, "#24122c") if primary else (BTN_BG, BTN_HOVER, TEXT)
        b = self.tk.Button(parent or self.foot, text=text, command=cmd, bg=bg, fg=fg, activebackground=hov,
                           font=(self.F, 10, "bold" if primary else "normal"), activeforeground=fg, relief="flat",
                           bd=0, padx=int(16 * self.s), pady=int(7 * self.s), cursor="hand2", highlightthickness=0)
        b.bind("<Enter>", lambda _e: b.config(bg=hov))
        b.bind("<Leave>", lambda _e: b.config(bg=bg))
        gap = int(8 * self.s)
        b.pack(side=side, padx=(gap, 0) if side == "right" else (0, gap))
        return b

    def _place(self):
        t = self.top
        t.update_idletasks()
        w, h = t.winfo_reqwidth(), t.winfo_reqheight()
        t.geometry("+%d+%d" % (max(0, (t.winfo_screenwidth() - w) // 2), max(0, (t.winfo_screenheight() - h) * 2 // 5)))
        if t.state() == "withdrawn":
            t.deiconify()
            t.lift()
            try:
                t.focus_force()
            except Exception:
                pass

    def _after(self, ms, fn):
        self.jobs[fn.__name__] = self.top.after(ms, fn)             # one of each at a time: end() cancels them

    # -- the screens
    def searching(self):
        self._clear()
        self._label("Looking for your game", 14, bold=True, pady=(0, int(8 * self.s)))
        self._label("The launcher is searching this PC for BLEACH Rebirth of Souls. This can take a minute. You don't "
                    "have to do anything.")
        self.BW, self.BH = self.W - 2, int(12 * self.s)
        self.bar = self.tk.Canvas(self.body, width=self.BW, height=self.BH, bg=PANEL, highlightthickness=1,
                                  highlightbackground=BORDER, bd=0)
        self.bar.pack(anchor="w", pady=(int(16 * self.s), int(6 * self.s)))
        self.fill = self.bar.create_rectangle(0, 0, 0, self.BH, fill=GOLD, width=0)
        self.where = self._label("", 9, MUTED)
        self._button("I'll choose it myself", self.pick)
        self._place()

    def found(self, folder):
        self._clear()
        self.screen = "found"
        self.answer = tidy(folder)
        self._label(u"\u2713  Found your game", 14, OK_GREEN, bold=True, pady=(0, int(8 * self.s)))
        self._label(shown(self.answer), 10, TEXT)
        self._place()
        self._after(1400, self.end)

    def others(self, folders):
        """Copies outside of Steam's libraries: a click on the right one."""
        self._clear()
        self.screen = "others"
        one = len(folders) == 1
        self._label("Is this your game?" if one else "Which one is your game?", 14, bold=True,
                    pady=(0, int(8 * self.s)))
        self._label(("The launcher found this copy of BLEACH Rebirth of Souls. Click it if it is the one you play."
                     if one else
                     "The launcher found more than one copy of BLEACH Rebirth of Souls. Click the one you play.")
                    + " The patch goes into it.", pady=(0, int(10 * self.s)))
        for p in folders[:6]:
            b = self._button(shown(p), lambda p=p: self.picked(p), side="top", parent=self.body)
            b.config(anchor="w", justify="left", wraplength=self.W - int(40 * self.s))
            b.pack_configure(fill="x", padx=0, pady=(0, int(6 * self.s)))
        self._button("No, I'll choose it myself", self.pick)
        self._button("Close", self.close, side="left")
        self._place()

    def missing(self):
        """Nothing found: why, and what to do about it. Steam's records are looked at again every few seconds."""
        k, gone = self.search.known, self.search.gone
        self._clear()
        self.screen = "missing"
        waiting, broken = bool(k and k.waiting) and not gone, bool(k and k.broken) and not gone
        by_itself = " The launcher goes on by itself as soon as the game is there."
        if gone:
            head = "The game's disk is not connected"
            text = ("Last time the game was on %s. Connect it, and the launcher goes on by itself."
                    % ("disk " + gone[0] if len(gone) == 2 else gone))
        elif waiting:
            head, text = "Steam is still installing the game", "Let Steam finish." + by_itself
        elif broken:
            head = "The game's files are missing"
            text = ("Steam has BLEACH Rebirth of Souls as installed, but its files are not there. Let Steam repair it."
                    + by_itself)
        else:
            head = "The game was not found"
            text = "BLEACH Rebirth of Souls does not seem to be installed on this PC. Install it in Steam." + by_itself
        self._label(head, 14, WARN, bold=True, pady=(0, int(8 * self.s)))
        self._label(text)
        if not waiting:
            self._label(("Is it on another disk now? " if gone else "Is it installed? ") + "Then choose it yourself. "
                        + WHERE, 9, MUTED, pady=(int(12 * self.s), 0))
        self.note = self._label("", 9, BAD_RED, pady=(int(8 * self.s), 0))
        if not gone and not waiting:
            self._button("Repair it in Steam" if broken else "Install it in Steam" if k and k.roots else
                         "Get it on Steam", self.install, primary=True)
        self._button("I'll choose it myself", self.pick)
        self._button("Close", self.close, side="left")
        self._place()

    # -- what happens
    def tick(self):
        s = self.search
        if self.screen == "searching":
            if s.done:
                return self.found(s.folder) if s.folder else self.others(s.others) if s.others else self.missing()
            if self.bar is None:
                self.searching()
            self.anim += 1
            seg = self.BW // 4
            x = (self.anim * 8) % (self.BW + seg)
            self.bar.coords(self.fill, x - seg, 0, x, self.BH)
            self.where.config(text="Searching %s" % s.place if s.place else "")
            self._after(50, self.tick)

    def watch(self):
        """Steam's records and the last start's folder again, every few seconds and in every screen, on a thread of its
        own (a sleeping disk takes seconds)."""
        if self.screen == "found":
            return
        if self.look is None:
            box = self.look = {}

            def job():
                k, box["folder"], box["gone"] = None, "", ""
                try:
                    k, box["gone"] = Known(), lost_disk(self.saved)
                    if k.busy:                      # there at last, and Steam has not put every file in its place yet
                        k.waiting = True
                    else:
                        box["folder"] = k.folder
                    if is_game(self.saved):
                        box["folder"] = self.saved
                except Exception:
                    pass
                box["known"] = k                    # last: this is what says that the look is over
            threading.Thread(target=job, daemon=True).start()
        elif "known" in self.look:
            got, self.look = self.look, None
            if got["folder"]:
                self.search.halt, self.search.how = True, "it came while the window was up"
                return self.found(got["folder"])
            was, now, s = self.search.known, got["known"], self.search
            if now and was and (now.waiting and not was.waiting or self.screen == "missing" and
                                (now.waiting, now.broken, got["gone"]) != (was.waiting, was.broken, s.gone)):
                s.known, s.gone, s.halt = now, got["gone"], True
                self.missing()                                      # Steam has begun, or given up: other words
        self._after(AGAIN_MS if self.look is None else 200, self.watch)

    def install(self):
        try:
            k = self.search.known
            open_url(REPAIR_URL if k and k.broken else INSTALL_URL if k and k.roots else STORE_URL)
        except Exception as e:
            self.note.config(text="Steam could not be opened (%s). Open it yourself and look for the game there." % e)

    def picked(self, folder):
        self.search.how = "one of the copies on the disks, clicked"
        self.found(folder)

    def pick(self):
        p = ask_file(self.top, self.search.known, self.saved)
        folder = of_pick(p)
        if folder:
            self.search.halt, self.search.how = True, "chosen by hand"
            self.found(folder)
        elif p:
            if self.screen != "missing":
                self.search.halt = True
                self.missing()
            self.note.config(text="There is no BLEACH_Rebirth_of_Souls.exe in the folder you chose.")
            self._place()

    def close(self):
        if self.screen != "found":
            self.answer = ""
        self.end()

    def end(self):
        self.search.halt = True
        for j in self.jobs.values():
            try:
                self.top.after_cancel(j)
            except Exception:
                pass
        self.top.destroy()

    def run(self):
        self.tick()
        self._after(AGAIN_MS, self.watch)
        self.parent.wait_window(self.top)
        return self.answer


def open_url(url):
    if WINDOWS:
        os.startfile(url)
    else:
        import subprocess
        subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", url], check=False)


# ---- what the launcher calls ------------------------------------------------------------------------------------
def ensure(saved, parent, base_dir="", say=print):
    """The game's folder for this start: the saved one while the game is there, else the one found, or chosen by the
    player. "" when he closed the window. parent is the launcher's (hidden) window."""
    if is_game(saved):
        return saved
    if saved:
        say("[game] %s is not in %s any more" % (EXE_NAME, _masked(saved)))
    here = base_dir or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    t0, s = time.monotonic(), Search([here], saved)
    s.start()
    s.join(QUIET_SECONDS)
    if s.done and s.folder:
        folder = tidy(s.folder)
    else:
        folder = _Window(parent, s, saved).run()
    say("[game] %s after %.1f s%s" % ("found: " + _masked(folder) if folder else "not found, and the window was closed",
                                      time.monotonic() - t0, " (%s)" % s.how if folder and s.how else ""))
    return folder


def main():
    t0, k = time.monotonic(), Known()
    print("Steam:     %s" % (", ".join(k.roots) or "not found"))
    print("Libraries: %s" % (", ".join(k.libraries) or "none"))
    print("Game:      %s (%s, %.2f s)" % (tidy(k.folder) if k.folder else "not found", k.how or
                                          ("Steam is still installing it" if k.waiting else
                                           "installed, says Steam" if k.broken else "no entry"),
                                          time.monotonic() - t0))
    if not k.folder or "--disks" in sys.argv:
        t0 = time.monotonic()
        steam, other = search_disks(disks())
        print("Disks:     %s (%.1f s)" % (", ".join(steam + other) or "nothing", time.monotonic() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
