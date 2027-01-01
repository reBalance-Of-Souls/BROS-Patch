"""The launcher's icon (2027-01-01, Berg: "change the launcher icon to that of the rebalance game exe (like the
zangetsu picture) but add an option in the launcher to change the launcher's icon. This is for both dev and live
patch.").

THE ICONS
---------
    ReBalance   ressources/taskbar.ico -- the game's logo, the one taskicon.dll puts on the game's own window (the game
                exe as ReBalance shows it). The default.
    Classic     ressources/pimplin.ico -- the launcher's icon until then.
    Your own    an .ico, .png or .gif picture the player chooses, copied into Json/launcher_icon_own.<ext>: moving or
                deleting the original afterwards changes nothing.
The Advanced page's "Launcher icon" card chooses. Json/launcher_icon.json keeps the choice ({"icon": "rebalance" |
"classic" | "own", "own_file": "launcher_icon_own.png", "own_name": "<the original's name>"}); it and the copy are each
player's own and never committed (.gitignore: Json/launcher_icon*), like Json/quick_menu.json. Absent, damaged, or
naming a picture that is gone: ReBalance.

WHERE IT SHOWS
--------------
apply(): the main window and, as Tk's default, every window the launcher opens after it; with the launcher's own
taskbar identity (set at its start) the taskbar shows it too. apply_to(): one window -- the update window and the
find-the-game window, which open before the main one or on their own. ico_path(): the right-click Quick Launch menu's
icon, which must be an .ico, so a .png or .gif choice gives the menu the ReBalance icon. Tk reads .ico files on Windows
only: elsewhere the built-in icons do not show (as before) and a .png or .gif does.
Nothing here raises to its caller but IconError, from save_choice() and set_own(), with the reason for the player.
"""
import json
import os
import shutil
import sys

CHOICE = ("Json", "launcher_icon.json")
OWN_STEM = "launcher_icon_own"                  # Json/launcher_icon_own.<ext>; its trial copy launcher_icon_own_new.<ext>
BUILTIN = {"rebalance": ("ReBalance", ("ressources", "taskbar.ico")),
           "classic": ("Classic", ("ressources", "pimplin.ico"))}
DEFAULT = "rebalance"
OWN = "own"
KEYS = ("rebalance", "classic", OWN)
OWN_KINDS = ((".ico", b"\x00\x00\x01\x00"), (".png", b"\x89PNG\r\n\x1a\n"), (".gif", b"GIF8"))
MAX_BYTES = 4 * 1024 * 1024
FILE_TYPES = (("Icons and pictures", "*.ico *.png *.gif"), ("All files", "*.*"))


class IconError(Exception):
    """A choice that cannot be saved, or a picture that cannot be the icon; the text is for the player."""


def _json_dir(base_dir):
    return os.path.join(base_dir, CHOICE[0])


def _read(base_dir):
    try:
        with open(os.path.join(base_dir, *CHOICE), "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _write(base_dir, d):
    p = os.path.join(base_dir, *CHOICE)
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(p + ".tmp", p)
    except OSError as e:
        raise IconError("could not save %s (%s)" % (p, e))


def own_file(base_dir):
    """The player's own picture (its copy in Json/), or None when there is none."""
    name = _read(base_dir).get("own_file")
    if not isinstance(name, str) or os.path.basename(name) != name or not name.startswith(OWN_STEM + "."):
        return None
    p = os.path.join(_json_dir(base_dir), name)
    return p if os.path.isfile(p) else None


def load_choice(base_dir):
    """"rebalance", "classic" or "own": ReBalance when the file is absent or damaged, or its choice's picture is gone."""
    key = _read(base_dir).get("icon", DEFAULT)
    if key == OWN:
        return OWN if own_file(base_dir) else DEFAULT
    if key in BUILTIN and os.path.isfile(os.path.join(base_dir, *BUILTIN[key][1])):
        return key
    return DEFAULT


def save_choice(base_dir, key):
    """Save the choice (Json/launcher_icon.json through .tmp, read back). Raises IconError."""
    if key not in KEYS:
        raise IconError("unknown icon %r" % (key,))
    if key == OWN and not own_file(base_dir):
        raise IconError("no picture of your own has been chosen yet")
    d = _read(base_dir)
    d["icon"] = key
    _write(base_dir, d)
    if load_choice(base_dir) != key:
        raise IconError("%s did not read back as written" % os.path.join(base_dir, *CHOICE))


def check_picture(src):
    """".ico", ".png" or ".gif": what src is by its first bytes (not its name). Raises IconError for anything else."""
    try:
        size = os.path.getsize(src)
        with open(src, "rb") as f:
            head = f.read(8)
    except OSError as e:
        raise IconError("%s cannot be read (%s)" % (src, e))
    if size > MAX_BYTES:
        raise IconError("%s is %.1f MB: an icon may be %d MB at most" % (os.path.basename(src), size / 1048576.0,
                                                                          MAX_BYTES // 1048576))
    for ext, magic in OWN_KINDS:
        if head.startswith(magic):
            return ext
    raise IconError("%s is not an .ico, .png or .gif picture" % os.path.basename(src))


def set_own(base_dir, src, test=None):
    """The player's picture becomes the icon: copied to Json/launcher_icon_own_new.<ext>, tried with test(path) when
    given (the launcher loads it into its window: a picture Tk cannot read fails there), renamed to
    Json/launcher_icon_own.<ext>, then chosen. Returns the copy's path. Raises IconError; until the last step the
    choice before stays."""
    ext = check_picture(src)
    d = _json_dir(base_dir)
    trial, dst = os.path.join(d, OWN_STEM + "_new" + ext), os.path.join(d, OWN_STEM + ext)
    try:
        os.makedirs(d, exist_ok=True)
        shutil.copyfile(src, trial)
    except OSError as e:
        raise IconError("could not copy %s into %s (%s)" % (src, d, e))
    if test is not None:
        try:
            test(trial)
        except Exception as e:
            raise IconError("%s cannot be shown as an icon (%s)" % (os.path.basename(src), e))
    try:
        os.replace(trial, dst)
    except OSError as e:
        raise IconError("could not put the picture in place as %s (%s)" % (dst, e))
    cfg = _read(base_dir)
    cfg.update(icon=OWN, own_file=os.path.basename(dst), own_name=os.path.basename(src))
    _write(base_dir, cfg)
    if load_choice(base_dir) != OWN:
        raise IconError("%s did not read back as written" % os.path.join(base_dir, *CHOICE))
    return dst


def path(base_dir, key=None):
    """The picture of key (default: the saved choice); ReBalance's, then Classic's, when it is missing; None if none is
    there at all."""
    key = load_choice(base_dir) if key is None else key
    cands = [own_file(base_dir)] if key == OWN else ([os.path.join(base_dir, *BUILTIN[key][1])] if key in BUILTIN else [])
    cands += [os.path.join(base_dir, *BUILTIN[DEFAULT][1]), os.path.join(base_dir, *BUILTIN["classic"][1])]
    for p in cands:
        if p and os.path.isfile(p):
            return p
    return None


def ico_path(base_dir, key=None):
    """An .ico for key (the right-click menu's icon): the choice's when it is an .ico, else ReBalance's (then
    Classic's); None if none is there."""
    p = path(base_dir, key)
    if p and p.lower().endswith(".ico"):
        return p
    return path(base_dir, DEFAULT)


def label(base_dir, key):
    """The choice's name for the window."""
    if key in BUILTIN:
        return BUILTIN[key][0]
    if key == OWN:
        name = _read(base_dir).get("own_name")
        if own_file(base_dir) and isinstance(name, str) and name:
            return "Your own (%s)" % name
        return "Your own"
    return str(key)


def show(top, p, default):
    """p onto the Tk window top: an .ico by iconbitmap (Windows only: False elsewhere), a .png / .gif by iconphoto (the
    image kept on the window, which would lose it otherwise). default: every window opened afterwards as well."""
    if p.lower().endswith(".ico"):
        if sys.platform != "win32":
            return False
        if default:
            top.iconbitmap(default=p)
        else:
            top.iconbitmap(p)
        return True
    import tkinter
    img = tkinter.PhotoImage(master=top, file=p)
    top.iconphoto(bool(default), img)
    top._bros_launcher_icon = img
    return True


def _rel(p, base_dir):
    try:
        return os.path.relpath(p, base_dir).replace(os.sep, "/")
    except ValueError:
        return p


def apply(window, base_dir, key=None):
    """The icon onto the main window and, as Tk's default, every window the launcher opens after it. A line for the
    log; never raises (a picture that cannot be shown: the ReBalance icon instead)."""
    key = load_choice(base_dir) if key is None else key
    p = path(base_dir, key)
    if not p:
        return "[launcher icon] no icon: ressources/taskbar.ico and ressources/pimplin.ico are both missing"
    try:
        shown = show(window, p, True)
    except Exception as e:
        back = path(base_dir, DEFAULT)
        try:
            if back and back != p:
                show(window, back, True)
        except Exception:
            pass
        return "[launcher icon] %s cannot be shown (%s): the ReBalance icon instead" % (_rel(p, base_dir), e)
    return "[launcher icon] %s: %s%s" % (label(base_dir, key), _rel(p, base_dir),
                                         "" if shown else " (an .ico shows on Windows only)")


def apply_to(top, base_dir):
    """The saved icon onto one window (the update window, the find-the-game window). Never raises."""
    for p in (path(base_dir), path(base_dir, DEFAULT)):
        try:
            if p:
                show(top, p, False)
                return
        except Exception:
            continue
