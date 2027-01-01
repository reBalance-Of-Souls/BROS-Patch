"""netcode_mode.py -- <game>\\bros_net.txt, now that the launchers' "New netcode" switch is gone (RL-5e, 2026-12; r4).

The battle's netcode is chosen in the game's room (RL-5): the host's choice in Create room's Netcode row and in ranked
and free battle's (Classic, Improved delay based, Rollback). Berg, 2026-12-01: "the new netcode switch in the launcher
would go away, and switching will simply be done in game."

The master (dinput8.dll, PART 41) still reads one file, <game>\\bros_net.txt, once, as the game starts. A file read
gives the battles of its mode its values (lock 1: Improved delay based -- and Rollback until its barrier --; lock 0:
Classic), so an expert's own keys (capture, demodt, tempo, resend, v2's ...) still reach the game; its mode is also the
fallback used when the room plug-in does not answer (a lab sitting). With no file every mode plays its own values
(the master's NET_MODE_TABLE: RL-5e D2, in TR-3c's master), protocol v2 included.

IN THE LAUNCHER. At every launch that installs the master (the launcher and its right-click Quick Launch; BalanceInit
through its --prepare), launch_step() tidies what the old switch left: a bros_net.txt that is exactly one the launcher
wrote -- CLASSIC's text, NEW's, NEW as it was written before (EARLIER), or a version's shipped file: its values one of
them and no line of the player's own -- is moved aside once, to bros_net.txt.launcher-<date>-<time> (never deleted,
never over another file), with one console line. Comments do not count, as for the switch (its older texts had
other comments), but one: a comment line starting with the word `keep` ("# keep: a lab's fallback") makes any file
its writer's. Any other file stays as it is -- NEW with a player's own lines, a hand edit, a file marked `# keep` --
and gets one line at each launch; one without protocol v2 (lock 1 with no `scheme 2`) is told that its Rollback battles
play Improved delay based (TR-3c drops a Rollback battle whose seat has no v2). No file: nothing. A file that cannot be
read or moved stops the launch (NetcodeError), as the switch's step did.

BY HAND, for a game started from BLEACH_Rebirth_of_Souls.exe:

    python launcher\\netcode_mode.py status [<game folder>]    what the next game start reads (changes nothing)
    python launcher\\netcode_mode.py classic [<game folder>]   the backup netcode: CLASSIC's values
    python launcher\\netcode_mode.py new [<game folder>]       the backup netcode: NEW's values, protocol v2

The game folder defaults to Json\\config.json's GAME_PATH, then to D:\\SteamLibrary\\steamapps\\common\\BLEACH Rebirth of Souls.
`classic` and `new` stay as a backup option (r4, 2026-12-11; Rollback, chosen in the room, is the main one): each
writes its text under a `# keep: written by netcode_mode.py <command>` line, so the launchers leave the file. Its mode
is the fallback netcode, used when the room plug-in does not answer (a lab sitting), and its values go to the battles
of its mode; the room's choice still decides every battle it answers. `new` keeps a player's own lines for the master's
other keys, as the switch did; any other file of the player's is kept first, as bros_net.txt.user-<date>-<time>. To
go back to no file, move bros_net.txt away by hand.

THE FILES THE OLD SWITCH WROTE (kept here to recognise them):

  CLASSIC  lock 0, sleep 8, window 3, delay 0, probe 0 -- the shipped game's values.
  NEW      lock 1, sleep 1, window 8, delay 0, probe 1 -- build 3 (NETCODE 04) with NETUP part 1 (2026-11-06) -- and
           scheme 2 (NETUP part 2, 2026-11-07: protocol v2). The public patch wrote sleep 8 from 2026-10-15 to
           2026-11-06, and NEW was written with delay -1 from 2026-09-29 to 2026-10-14 (EARLIER). With a player's own
           lines for the master's other keys (EXTRA_KEYS) the file is the player's: it stays.
"""
import datetime
import json
import os
import sys

DEFAULT_GAME = r"D:\SteamLibrary\steamapps\common\BLEACH Rebirth of Souls"
EXE = "BLEACH_Rebirth_of_Souls.exe"
NAME = "bros_net.txt"

# this module lives in <repo>/launcher/; the repo's Json/ folder is where the launcher keeps its settings
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# the master's values: (lock, sleep, window, delay, probe)
DEFAULTS = (1, 1, 8, 0, 1)                   # dinput8_proxy.c: g_net_cfg_* initialisers (no file = these)
CLASSIC = (0, 8, 3, 0, 0)                    # the shipped game ("`lock 0`, `sleep 8`, `window 3` is stock"; delay 0, probe 0)
# delay -1: one frame off the input delay (2026-09-29). delay -2 was tried in real matches the same day (5a3249a) and
# dropped. As guest at RTT' 68 it ran D 2 with ~5,500 micro-stalls per battle (about one frame in three waiting a few
# ms) and 2 % frozen time, and the user found some dashes hard to get out. delay -1 in real play: 77-170 stalls, 0.06 %.
# sleep 1 again since 2026-11-06 (NETUP part 1, D:\\Development Log\\NETUP_2026-11-06). The public patch had moved to
# sleep 8 on 2026-10-15: with sleep 1 the other side's next input is nearly always in hand a frame early, and at low
# ping (D 1) that alone tripped the game's speed-up rule (NETCODE 02 §5.1), so the rig ran at 72 Hz on 66-74% of
# frames. The master now raises that threshold by one record (`tempo`), and the diagnostics relay's 2,082 battles show
# sleep 8 as the costlier choice: at times its thread ran every 15.5 ms (the system tick) on 16 of 34 machines, and on
# the same machines sleep 1 had fewer felt stalls (5.8 -> 3.6 a minute) at about 1.3 frames less input delay.
NEW = (1, 1, 8, 0, 1)                        # build 3 + NETUP part 1 (sleep 8 in the public patch 2026-10-15..11-06)
EARLIER = {(1, 8, 8, 0, 1), (1, 1, 8, -1, 1), (1, 1, 8, -2, 1)}  # NEW as the launcher wrote it before: its own file

TEXT = {
    "classic": (
        "# bros_net.txt -- CLASSIC: the game's own netcode. Written by the netcode toggle (the launcher or netcode_mode.py).\n"
        "# The master (dinput8.dll, PART 41) reads this once, at game start. These are the shipped game's values:\n"
        "# nothing about the network changes; the master only measures (its NET lines in patch_ranked.log).\n"
        "lock 0\nsleep 8\nwindow 3\ndelay 0\nprobe 0\n"),
    "new": (
        "# bros_net.txt -- NEW: the Rebalance netcode, build 3 (NETCODE 04). Written by the netcode toggle (the launcher or\n"
        "# netcode_mode.py).\n"
        "# The master (dinput8.dll, PART 41) reads this once, at game start.\n"
        "# lock 1: one lock around the send queues (the shipped game has none); sleep 1: the network thread every 1 ms\n"
        "# instead of 8; window 8: 8 inputs per packet instead of 3; delay 0: the input delay the game computes;\n"
        "# probe 1: the guest checks each host snapshot against its own simulation before adopting it\n"
        "# (measurement only).\n"
        "# scheme 2: protocol v2 (NETUP part 2) -- both players agree on one input delay at every battle's start; against a\n"
        "# player without it, the battle plays the netcode above.\n"
        "lock 1\nsleep 1\nwindow 8\ndelay 0\nprobe 1\nscheme 2\n"),
}
# The master's keys the switch does not set -- capture, demodt, demolag, and NETUP part 1's tempo and resend: when the
# switch writes NEW it keeps a player's own lines for them (so `tempo 0` or `demodt 0` survives a launcher start; the
# launcher dropped them before 2026-11-06). CLASSIC never carries them: it is the game's own netcode.
# NETUP part 2 (2026-11-07): protocol v2's keys too -- `scheme` (a player's own `scheme 0` after the NEW file's
# `scheme 2` turns v2 off: the master takes a key's last line), vmargin, pctl, dmin, dmax, optb, hash, vtempo,
# fallback, nsched and late. The NEW file's own lines (its `scheme 2`) are not a player's: extra_lines leaves them out.
EXTRA_KEYS = (b"capture", b"demodt", b"demolag", b"tempo", b"resend",
              b"scheme", b"vmargin", b"pctl", b"dmin", b"dmax", b"optb", b"hash", b"vtempo", b"fallback", b"nsched",
              b"late")


def extra_lines(raw):
    """The lines of `raw` (bytes, or None) that set one of EXTRA_KEYS, as written, in file order. A key is the run of
    letters a line starts with, as the master reads it; comment lines start with '#'. The NEW file's own lines of those
    keys (its `scheme 2`) are left out, once each, so that NEW + a player's lines reads back as the same lines."""
    out = []
    if not isinstance(raw, bytes):
        return out
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    own = [x.strip(b" \t") for x in TEXT["new"].encode().split(b"\n") if _key(x) in EXTRA_KEYS]
    for line in raw.replace(b"\r\n", b"\n").replace(b"\r", b"\n").split(b"\n"):
        if _key(line) in EXTRA_KEYS:
            if line.strip(b" \t") in own:
                own.remove(line.strip(b" \t"))
                continue
            out.append(line.strip(b" \t"))
    return out


def _key(line):
    """the key the master reads from a line: the run of letters it starts with (after blanks), lower case"""
    s = line.lstrip(b" \t")
    n = 0
    while n < len(s) and (65 <= s[n] <= 90 or 97 <= s[n] <= 122):
        n += 1
    return s[:n].lower() if n else b""


class NetcodeError(Exception):
    """The launch step could not tidy bros_net.txt (it is where it was, unless the message says it was moved). A launcher
    must not start the game on this."""


def c_atoi(b, i):
    """the Windows CRT's atoi on bytes b from index i: leading isspace, an optional sign, digits; a value past the int
    range is clamped to INT_MAX / INT_MIN (measured: the master's parser compiled with its toolchain and run on 433
    files, verify/compare.py)"""
    n = len(b)
    while i < n and b[i] in b" \t\n\v\f\r":
        i += 1
    neg = False
    if i < n and b[i] in b"+-":
        neg = b[i] == ord("-")
        i += 1
    v = 0
    while i < n and 48 <= b[i] <= 57:
        v = v * 10 + (b[i] - 48)
        i += 1
    v = -v if neg else v
    return min(max(v, -2 ** 31), 2 ** 31 - 1)


def parse(data):
    """net_read_cfg (dinput8_proxy.c, PART 41), line for line, on the bytes the master would read (ReadFile of at most
    2,047 bytes). Returns (lock, sleep, window, delay, probe) after the master's clamps."""
    lock, sleep, window, delay, probe = DEFAULTS
    b = bytes(data[:2047])
    b = b.split(b"\0", 1)[0]                          # the master's buffer is a C string
    p, n = 0, len(b)
    if b[:3] == b"\xEF\xBB\xBF":                      # a UTF-8 BOM from an editor
        p = 3
    while p < n:
        while p < n and b[p] in b" \t\r\n":
            p += 1
        if p >= n:
            break
        if b[p] == ord("#"):
            while p < n and b[p] != ord("\n"):
                p += 1
            continue
        key = bytearray()
        while p < n and len(key) < 31 and (65 <= b[p] <= 90 or 97 <= b[p] <= 122):
            key.append(b[p] | 0x20)
            p += 1
        while p < n and b[p] in b" \t=:":
            p += 1
        val = c_atoi(b, p)
        k = bytes(key)
        if k == b"lock":
            lock = 1 if val else 0
        elif k == b"sleep":
            sleep = val
        elif k == b"window":
            window = val
        elif k == b"delay":
            delay = val
        elif k == b"probe":
            probe = 1 if val else 0
        while p < n and b[p] != ord("\n"):
            p += 1
    sleep = min(max(sleep, 1), 8)
    window = min(max(window, 3), 10)
    delay = min(max(delay, -6), 0)
    return (lock, sleep, window, delay, probe)


def scheme_of(data):
    """The protocol the master plays from these bytes: 2 (v2) or 0 -- S2a's parser (v2keys.c, the master since NETUP
    part 2): `scheme` is its last line's value, and 2 only with lock 1 (the master's own lock rule); anything else 0.
    The same loop as parse(), for this one key."""
    lock, scheme = DEFAULTS[0], 0
    b = bytes(data[:2047]).split(b"\0", 1)[0]
    p, n = 0, len(b)
    if b[:3] == b"\xEF\xBB\xBF":
        p = 3
    while p < n:
        while p < n and b[p] in b" \t\r\n":
            p += 1
        if p >= n:
            break
        if b[p] == ord("#"):
            while p < n and b[p] != ord("\n"):
                p += 1
            continue
        key = bytearray()
        while p < n and len(key) < 31 and (65 <= b[p] <= 90 or 97 <= b[p] <= 122):
            key.append(b[p] | 0x20)
            p += 1
        while p < n and b[p] in b" \t=:":
            p += 1
        val = c_atoi(b, p)
        if bytes(key) == b"lock":
            lock = 1 if val else 0
        elif bytes(key) == b"scheme":
            scheme = val
        while p < n and b[p] != ord("\n"):
            p += 1
    return 2 if scheme == 2 and lock == 1 else 0


def describe(v):
    if v == CLASSIC:
        return "CLASSIC (the game's own netcode)"
    if v == NEW:
        return "NEW (the Rebalance netcode, build 3), delay %d" % NEW[3]
    if v in EARLIER:                                   # r3 (hx113 N2): the value that differs from NEW's
        return "NEW (the Rebalance netcode, build 3) at %s, an earlier setting%s" % (
            "sleep %d ms" % v[1] if v[1] != NEW[1] else "delay %d" % v[3],
            " (the master's built-in values)" if v == DEFAULTS else "")
    return "CUSTOM -- lock %d, sleep %d ms, window %d, delay %d, probe %d (neither classic nor new)" % v


def values(v):
    return "lock %d, sleep %d ms, window %d, delay %d, probe %d" % v


def current(game):
    """(state, values, raw bytes or the error): state is 'absent', 'unreadable', 'classic', 'new' or 'custom'. The master
    treats a file it cannot open as absent (CreateFileA fails -> its built-in values)."""
    path = os.path.join(game, NAME)
    if not os.path.exists(path):
        return "absent", DEFAULTS, None
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        return "unreadable", DEFAULTS, e
    v = parse(raw)
    return ("classic" if v == CLASSIC else "new" if v == NEW or v in EARLIER else "custom"), v, raw


def shipped_contents(base_dir):
    """The bytes of every bros_net.txt any version ships. A file on disk with the values of one of them is the
    launcher's own, whatever its comments say."""
    out = set()
    root = os.path.join(base_dir, "GameVersions")
    try:
        names = os.listdir(root)
    except OSError:
        return out
    for v in names:
        try:
            with open(os.path.join(root, v, "Overlay", NAME), "rb") as f:
                out.add(f.read())
        except OSError:
            pass
    return out


def loader_reads_it(dll):
    """True if this dinput8.dll has PART 41 (its code names bros_net.txt), False if not, None if it cannot be read.
    Read out of the DLL itself, the way setup_matchmaking reads the plugin host's ABI tag."""
    try:
        with open(dll, "rb") as f:
            return NAME.encode() in f.read()
    except OSError:
        return None


# ---------------------------------------------------------------------------------------------------------------------
# The launch step: the old switch's file moved aside (RL-5e)
# ---------------------------------------------------------------------------------------------------------------------

FIVE = (b"lock", b"sleep", b"window", b"delay", b"probe")       # the values the switch wrote


def own_lines(raw):
    """The lines of `raw` that set a key other than the switch's five values, as written, in file order -- the
    player's own (extra_lines' EXTRA_KEYS and any other key) -- with the NEW file's own `scheme 2` left out once.
    Comments and blank lines are not lines of a key."""
    out = []
    if not isinstance(raw, bytes):
        return out
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    own = [x.strip(b" \t") for x in TEXT["new"].encode().split(b"\n") if _key(x) and _key(x) not in FIVE]
    for line in raw.split(b"\0", 1)[0].replace(b"\r\n", b"\n").replace(b"\r", b"\n").split(b"\n"):
        s = line.strip(b" \t")
        if not s or s.startswith(b"#") or _key(line) in FIVE:
            continue
        if s in own:
            own.remove(s)
            continue
        out.append(s)
    return out


def keys_set(raw):
    """The keys `raw`'s lines set (comments and blank lines left out), as the master reads them."""
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    return {_key(x) for x in raw.split(b"\0", 1)[0].replace(b"\r", b"\n").split(b"\n")
            if x.strip(b" \t") and not x.strip(b" \t").startswith(b"#")}


def keep_marked(raw):
    """True if a comment line of `raw` starts with the word `keep` ("# keep", "# Keep: lab a0d's fallback"): its
    writer's way to say the file is his, whatever its values -- for a lab's or an expert's file that the tidy step
    would otherwise take for the old switch's (session 3's hx108 N2)."""
    if not isinstance(raw, bytes):
        return False
    for line in raw.split(b"\0", 1)[0].replace(b"\r", b"\n").split(b"\n"):
        s = line.strip(b" \t").lstrip(b"\xef\xbb\xbf")
        if s.startswith(b"#"):
            w = s.lstrip(b"# \t").lower()
            if w.startswith(b"keep") and not w[4:5].isalpha():
                return True
    return False


BY_HAND = ("classic", "new")
KEEP_LINE = "# keep: written by netcode_mode.py %s -- the backup netcode, set by hand; the launchers leave this file\n"


def by_hand_of(raw):
    """'classic' or 'new' when `raw` begins with the line write_by_hand() puts first, else None (r4)."""
    if isinstance(raw, bytes):
        for which in BY_HAND:
            if raw.startswith((KEEP_LINE % which).encode()):
                return which
    return None


def launcher_wrote(raw, base_dir=None):
    """True if `raw` is a bros_net.txt the launcher's old switch wrote as it wrote it: a version's shipped file byte for
    byte, or values the switch wrote (CLASSIC, NEW, EARLIER, a shipped file's), all five set, and no line of the
    player's own. Comments do not count, as for the switch (an older text of NEW, with other comments, is still NEW);
    an empty file or one of comments only is not the switch's (it wrote the five values every time), nor a file
    with a `# keep` line (keep_marked)."""
    if not isinstance(raw, bytes) or keep_marked(raw):
        return False
    shipped = shipped_contents(base_dir) if base_dir else set()
    if raw in shipped:
        return True
    known = {CLASSIC, NEW} | EARLIER | {parse(c) for c in shipped}
    return parse(raw) in known and not own_lines(raw) and set(FIVE) <= keys_set(raw)


class MovedNotReadBack(OSError):
    """The rename was done, but the moved file did not read back as bros_net.txt's bytes (r3, hx113 N3)."""
    def __init__(self, keep):
        OSError.__init__(self, "the moved file %s did not read back" % os.path.basename(keep))
        self.keep = keep


def _move_aside(path, raw):
    """Rename <path> to <name>.launcher-<date>-<time> (-2, -3 ... when the name is taken), never over another file;
    the moved file is read back (MovedNotReadBack) and <path> must be gone. Returns the new path."""
    base = path + ".launcher-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    keep, k = base, 1
    while os.path.lexists(keep):
        k += 1
        keep = "%s-%d" % (base, k)
    os.rename(path, keep)
    # r4 (session 3's hx125 N1): any error of the read-back says the file was moved, as a wrong read does
    try:
        with open(keep, "rb") as f:
            same = f.read() == raw
    except OSError:
        raise MovedNotReadBack(keep)
    if not same:
        raise MovedNotReadBack(keep)
    if os.path.lexists(path):
        raise OSError("%s is still there after the move" % os.path.basename(path))
    return keep


def mode_of(v, raw=None):
    """The battles a file's values go to (the master: the file's mode is lock 1 Improved delay based, lock 0 Classic;
    a Rollback battle plays Improved delay based's values until its barrier -- r3: only with protocol v2 in the file,
    for without it TR-3c's master drops a Rollback battle to Improved delay based, v2_note)."""
    if not v[0]:
        return "Classic battles"
    if raw is not None and scheme_of(raw) != 2:
        return "Improved delay based battles"
    return "Improved delay based battles, and Rollback battles until their barrier"


def v2_note(v, raw):
    """r3 (session 3's hx113 S2): what a kept file without protocol v2 costs now -- its Rollback battles play Improved
    delay based (TR-3c drops them at the setup, and the peer's at v2's HELLO)."""
    if v[0] and scheme_of(raw) != 2:
        return ("; protocol v2 is off in it, so your Rollback battles play Improved delay based -- add `scheme 2`, or "
                "move the file away")
    return ""


def tidy(game, base_dir=None):
    """RL-5e's step: a bros_net.txt the old switch wrote is moved aside once; any other file stays. `base_dir` (the
    repo) says which files the versions ship. Returns one line for the console, or None when there is no file.
    Raises NetcodeError -- with bros_net.txt where it was -- if the folder is not the game's or the file cannot be
    read or moved."""
    if not os.path.isfile(os.path.join(game, EXE)):
        raise NetcodeError("%s is not the game folder (no %s)" % (game, EXE))
    path = os.path.join(game, NAME)
    state, v, raw = current(game)
    if state == "absent":
        return None
    if state == "unreadable":
        raise NetcodeError("%s cannot be read (%s) -- close whatever holds it, or move or remove it by hand"
                           % (path, raw))
    if launcher_wrote(raw, base_dir):
        try:
            keep = _move_aside(path, raw)
        except MovedNotReadBack as e:
            raise NetcodeError("moved the launcher's old %s to %s, but its copy did not read back -- look at that file "
                               "before the next launch" % (path, os.path.basename(e.keep)))
        except OSError as e:
            raise NetcodeError("could not move the launcher's old %s aside (%s)" % (path, e))
        return ("the launcher's netcode switch is gone: the netcode is chosen in the game's room (Create room, ranked "
                "and free battle). The %s it wrote (%s) was moved to %s" % (NAME, describe(v), os.path.basename(keep)))
    mine = own_lines(raw)
    hand = by_hand_of(raw)
    mark = ""
    if keep_marked(raw):
        mark = " (netcode_mode.py %s's backup netcode, its # keep line)" % hand if hand else " (its # keep line)"
    return ("your own %s stays%s: the master gives its values (%s) to %s%s%s"
            % (NAME, mark, values(v), mode_of(v, raw),
               "; your lines: " + ", ".join(x.decode("latin-1") for x in mine) if mine else "", v2_note(v, raw)))


def _keep_copy(path, raw):
    """Keep a file that is about to be replaced as <name>.user-<date>-<time>: created new, never over an earlier copy
    (-2, -3 ... when the name is taken); read back. Returns the copy's path."""
    keep = path + ".user-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    base, k = keep, 1
    while True:
        try:
            with open(keep, "xb") as f:
                f.write(raw)
            break
        except FileExistsError:
            k += 1
            keep = "%s-%d" % (base, k)
    with open(keep, "rb") as f:
        if f.read() != raw:
            raise OSError("the copy %s did not read back" % keep)
    return keep


def _write(path, data):
    """Write through <path>.netcode_mode_tmp and os.replace, so the file is wholly old or wholly new; read back."""
    tmp = path + ".netcode_mode_tmp"
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        with open(tmp, "rb") as f:
            if f.read() != data:
                raise OSError("the temporary file did not read back")
        os.replace(tmp, path)
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        raise
    with open(path, "rb") as f:
        if f.read() != data:
            raise OSError("%s did not read back as written" % os.path.basename(path))


def write_by_hand(game, which, base_dir=None):
    """r4: `classic` / `new` by hand -- the backup netcode. Writes <game>\\bros_net.txt with CLASSIC's or NEW's text
    under KEEP_LINE, so the launchers' tidy step leaves it (keep_marked). Its values go to the battles of its mode, and
    its mode is the fallback netcode, used when the room plug-in does not answer (a lab sitting). `new` keeps a
    player's own lines for the master's other keys (EXTRA_KEYS), as the switch did. The file there is kept first, as
    <name>.user-<date>-<time>, unless it is one this command or the launcher wrote (values known, no `# keep` line of
    another's) and every line of the player's goes into the new file. Returns one line for the console. Raises
    NetcodeError -- with bros_net.txt unchanged -- if the folder is not the game's or a file cannot be read or
    written."""
    if which not in BY_HAND:
        raise NetcodeError("by hand: classic or new, not %r" % (which,))
    if not os.path.isfile(os.path.join(game, EXE)):
        raise NetcodeError("%s is not the game folder (no %s)" % (game, EXE))
    path = os.path.join(game, NAME)
    state, _v, raw = current(game)
    if state == "unreadable":
        raise NetcodeError("%s cannot be read (%s) -- close whatever holds it, or move or remove it by hand"
                           % (path, raw))
    extras = extra_lines(raw) if which == "new" else []
    want = (KEEP_LINE % which).encode() + TEXT[which].encode() + b"".join(x + b"\n" for x in extras)
    kept = None
    if raw != want:
        if raw is not None:
            known = {CLASSIC, NEW} | EARLIER | ({parse(c) for c in shipped_contents(base_dir)} if base_dir else set())
            ours = bool(by_hand_of(raw)) or (parse(raw) in known and not keep_marked(raw))
            lost = [x for x in own_lines(raw) if x not in extras]
            if not ours or lost:
                try:
                    kept = _keep_copy(path, raw)
                except OSError as e:
                    raise NetcodeError("could not keep a copy of your own %s (%s)" % (NAME, e))
        try:
            _write(path, want)
        except OSError as e:
            raise NetcodeError("could not write %s (%s)" % (path, e))
    got = parse(want)
    if got != (CLASSIC if which == "classic" else NEW) or by_hand_of(want) != which:
        raise NetcodeError("%s reads back as %s -- check it" % (NAME, describe(got)))
    line = ("%s set by hand to %s (%s%s)%s -- the fallback netcode when the room plug-in does not answer, and the "
            "values of %s; marked `# keep`, so the launchers leave it"
            % (NAME, which.upper(), values(got), ", protocol v2" if scheme_of(want) == 2 else "",
               ", already in place" if raw == want else "", mode_of(got, want)))
    if kept:
        line += "; the file that was there is kept as %s" % os.path.basename(kept)
    if extras:
        line += "; your own line(s) kept: %s" % ", ".join(x.decode("latin-1") for x in extras)
    return line


def launch_step(base_dir, game, chain=None, loader=None):
    """The launch-time step for the launchers: tidy() for this game folder, its line printed and returned ("" when
    there is no file). `chain` (the version's base.txt chain) is kept for the launchers' calls and not used. `loader`
    is the dinput8.dll installed for this launch; one without PART 41 gets a note. Raises NetcodeError -- the caller
    must then not start the game."""
    line = tidy(game, base_dir)
    if line:
        print("[netcode] " + line)
    if loader and loader_reads_it(loader) is False:
        print("[netcode] note: the dinput8.dll installed for this launch is a game mode's own loader (no PART 41), so "
              "this game runs the game's own netcode whatever the room chooses")
    return line or ""


# ---------------------------------------------------------------------------------------------------------------------
# By hand
# ---------------------------------------------------------------------------------------------------------------------

def _repo_json():
    """The repo's Json/ folder when this module sits in <repo>/launcher/, else None."""
    j = os.path.join(REPO, "Json")
    return j if os.path.isdir(j) else None


def default_game():
    """Json/config.json's GAME_PATH (the launcher's game folder) when it names a folder, else DEFAULT_GAME."""
    j = _repo_json()
    if j:
        try:
            with open(os.path.join(j, "config.json"), "r", encoding="utf-8") as f:
                g = json.load(f).get("GAME_PATH", "")
            if g and os.path.isdir(g):
                return g
        except Exception:
            pass
    return DEFAULT_GAME


def status(game):
    state, v, raw = current(game)
    print("game folder: %s%s" % (game, "" if os.path.isfile(os.path.join(game, EXE)) else "   !! %s not found here" % EXE))
    print("  the netcode: chosen in the game's room (Create room, ranked and free battle), the host's choice")
    if state == "absent":
        print("  %s: none -- every netcode plays its own values (protocol v2 in Improved delay based)" % NAME)
    elif state == "unreadable":
        print("  %s: cannot be read (%s) -- the master reads none" % (NAME, raw))
    else:
        repo = REPO if _repo_json() else None
        if launcher_wrote(raw, repo):
            print("  %s: %d bytes, written by the launcher's old switch (%s) -- the next launcher start moves it aside"
                  % (NAME, len(raw), describe(v)))
        else:
            mine = own_lines(raw)
            hand = by_hand_of(raw)
            print("  %s: %d bytes, %s -- its values (%s) go to %s%s%s" % (
                NAME, len(raw), "set by hand (netcode_mode.py %s, the backup netcode)" % hand if hand else "your own",
                values(v), mode_of(v, raw), "; your lines: " + ", ".join(x.decode("latin-1") for x in mine)
                if mine else "", v2_note(v, raw)))
        print("  protocol v2 (NETUP part 2) in the file: %s" % ("on (scheme 2)" if scheme_of(raw) == 2 else "off"))
        print("  the fallback netcode, when the room plug-in does not answer (a lab sitting): %s"
              % ("Improved delay based" if v[0] else "Classic"))
    return state


def main(argv):
    if len(argv) < 2 or argv[1] not in ("status",) + BY_HAND:
        print(__doc__)
        return 2
    game = argv[2] if len(argv) > 2 else default_game()
    if not os.path.isdir(game):
        print("no such folder: %s -- pass the game folder as the second argument" % game)
        return 2
    if argv[1] in BY_HAND:
        try:
            print(write_by_hand(game, argv[1], REPO if _repo_json() else None))
        except NetcodeError as e:
            print("netcode_mode: %s" % e)
            return 1
        return 0
    status(game)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
