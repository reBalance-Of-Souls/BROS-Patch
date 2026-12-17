"""The new launcher's parked copies of our loader, tidied (switching fix 3).

Berg, 2026-12-16 01:41 CET, choosing the switching fixes: "Dev/BROS launcher tidies up".

Before each of its launches the new launcher (bros-launcher, src/launcher/game.c and park.c) moves a patch loader it
finds in the game root -- our dinput8.dll, recognised by one of three strings in it -- out of the game folder into
`<Steam library>\\ReBalance-parked\\<yyyymmdd-hhmmss>\\`, writes one line per file to `parked.txt` in that folder
("<sha256> <size> <parked-name>\\t<original-path>", UTF-8) and never deletes it. This launcher copies its own loader
back at every launch (setup_matchmaking), so every switch from here to the new launcher leaves one more copy (about
0.5 MB each).

tidy() removes those copies, and nothing else: a <stamp> folder goes only when every line of its record names this
game's dinput8.dll, every named file is there with the record's SHA-256 and size and carries one of the three strings,
and the folder holds nothing but those files and the record. Any other folder or file under ReBalance-parked\\ is left
as it is. The parked folder itself goes when nothing is left in it (the new launcher makes it again when it parks).
Best effort: a failure is reported, never raised, and never stops a launch.
"""

from __future__ import annotations

import hashlib
import os

PARKED = "ReBalance-parked"
RECORD = "parked.txt"
# the new launcher's own test for a patch loader (bros-launcher src/launcher/game.c, is_patch_loader)
MARKERS = (b"ReBalance VFS attached", b"dinput8 proxy loaded INTO GAME", b"patch_ranked")


def parked_dir(game_path):
    """<library>\\ReBalance-parked for a game folder at <library>\\steamapps\\common\\<game>, else None."""
    g = os.path.normpath(os.path.abspath(game_path))
    common = os.path.dirname(g)
    steamapps = os.path.dirname(common)
    if os.path.basename(common).lower() != "common" or os.path.basename(steamapps).lower() != "steamapps":
        return None
    return os.path.join(os.path.dirname(steamapps), PARKED)


def _same_path(a, b):
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _ours(path):
    with open(path, "rb") as f:
        data = f.read(64 << 20)
    return any(m in data for m in MARKERS)


def _stamp_is_ours(folder, loader_path):
    """-> (True, [files], bytes) when this <stamp> folder holds only parked copies of our loader, else (False, why)."""
    rec = os.path.join(folder, RECORD)
    if not os.path.isfile(rec):
        return False, "no record"
    try:
        with open(rec, encoding="utf-8") as f:
            lines = [ln for ln in f.read().splitlines() if ln.strip()]
    except (OSError, UnicodeDecodeError) as e:
        return False, "record unreadable: %s" % e
    if not lines:
        return False, "empty record"
    named, total = [], 0
    for ln in lines:
        head, sep, orig = ln.partition("\t")
        parts = head.split(" ")
        if not sep or len(parts) != 3:
            return False, "record line not understood"
        sha, size, name = parts
        if not _same_path(orig, loader_path):
            return False, "parked from %s" % orig
        if os.path.basename(name) != name or not name.lower().startswith("dinput8") or \
                not name.lower().endswith(".dll"):
            return False, "parked name %s" % name
        p = os.path.join(folder, name)
        try:
            if not os.path.isfile(p) or os.path.getsize(p) != int(size) or _sha256_file(p) != sha.lower() \
                    or not _ours(p):
                return False, "%s is not the recorded loader" % name
        except (OSError, ValueError) as e:
            return False, "%s: %s" % (name, e)
        named.append(name)
        total += int(size)
    present = set(os.listdir(folder))
    if present != set(named) | {RECORD}:
        return False, "other files: %s" % sorted(present - set(named) - {RECORD})[:3]
    return True, named, total


def tidy(game_path, log=print):
    """Remove the new launcher's parked copies of our loader for this game folder. -> (folders removed, bytes)."""
    base = parked_dir(game_path)
    if not base or not os.path.isdir(base):
        return 0, 0
    loader_path = os.path.join(os.path.normpath(os.path.abspath(game_path)), "dinput8.dll")
    removed = freed = 0
    kept = []
    for entry in sorted(os.listdir(base)):
        folder = os.path.join(base, entry)
        if not os.path.isdir(folder):
            kept.append(entry)
            continue
        try:
            r = _stamp_is_ours(folder, loader_path)
        except OSError as e:
            r = (False, str(e))
        if not r[0]:
            kept.append("%s (%s)" % (entry, r[1]))
            continue
        try:
            for name in r[1]:
                os.remove(os.path.join(folder, name))
            os.remove(os.path.join(folder, RECORD))
            os.rmdir(folder)
            removed += 1
            freed += r[2]
        except OSError as e:
            kept.append("%s (could not remove: %s)" % (entry, e))
    try:
        if not os.listdir(base):
            os.rmdir(base)
    except OSError:
        pass
    if removed:
        log("[parked] removed %d parked cop%s of this launcher's loader (%.1f MB) from %s"
            % (removed, "y" if removed == 1 else "ies", freed / 1e6, base))
    if kept:
        log("[parked] left in %s: %s" % (base, "; ".join(kept[:5]) + (" ..." if len(kept) > 5 else "")))
    return removed, freed


def tidy_quietly(game_path, log=print):
    """tidy(), never raising: a launch never stops over the parked folder."""
    try:
        return tidy(game_path, log)
    except Exception as e:  # noqa: BLE001 -- best effort by design
        try:
            log("[parked] not tidied: %s" % e)
        except Exception:  # noqa: BLE001
            pass
        return 0, 0
