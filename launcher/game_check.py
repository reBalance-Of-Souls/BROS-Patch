"""game_check.py -- is the game the official Steam release? Asked before the patched game starts, and told in Save
reports (session ai, 2026-12-30; the same file in the Dev launcher and the public one).

Berg, 2026-12-30 ~20:33 CET: "Yes let's add the warning. Let's clarify that we only support the official steam release
of the game if it detects a cracked version. Make sure it gets it right". Behind it, a beta player's Save reports zip
(2026-12-30): his game was a copy from a download site, its steam_api64.dll not Valve's and its exe another build, so
in every start 56 of the patch's 64 plug-ins found code they were not written for and changed nothing. The game played
as vanilla, and nothing on screen said why.

NOT THE OFFICIAL RELEASE (a cracked copy) is said only on proof, never on a guess:
  * steam_api64.dll beside the exe is not Valve's: its SHA-1 is not the one Steam ships with a build this launcher knows,
    AND it carries no valid code signature of Valve's. The signature (Authenticode) is checked here, in Python, with no
    network: the signer's certificate names Valve, the file's own digest is the one that was signed, and the signature
    verifies with that certificate's key. A Steam emulator or a DLC unlocker replaces this file; Steam never does. A
    signature this module cannot read is NOT counted as proof.
  * files that only Steam emulators, cracks and DLC unlockers leave beside the exe (MARKERS). steam_appid.txt is not
    one: the game ships it.
AN OLDER BUILD is said when the exe is the one Steam ships with a build older than the newest one the repo lists
(Files\\Stock\\steam_1689621_<build>_<manifest>.tsv.gz: Steam's own file list of a build, SHA-1 of every file), told by
those lists or by the player's own Steam (its app manifest and its list of the installed build, read through
launcher/vanilla_revert.py). The cure is Steam's update: the launcher starts the exe itself, so Steam's "update when
the game is started" never runs.
ANYTHING ELSE IS ONLY WRITTEN DOWN, NEVER ASKED: an exe no list knows (a newer Steam update the repo has no list for
yet, or an exe changed by something else) is a line in the launcher's log and in Save reports. A game update that the
patch already handles must not stop every player. The exe is not looked at when the launcher's own exe patch is on
(launcher_patch_state.json "exe": true).

    check(game_path, base_dir=None)        the facts (a dict; "verdict": official | unofficial | older | unknown)
    lines(result)                          the same in words, for the log and for Save reports
    ok_to_start(messagebox, game_path)     launch_patched asks it before the start: a warning with "Start the game
                                           anyway?" for unofficial and older; True starts the game. Asked at every
                                           such start. Never raises: a check that fails starts the game as before.
    plugin_counts(game_path)               the last start in patch_ranked.log: plug-ins armed, declined, faulted
Nothing here writes anything. BROS_GAME_CHECK=unofficial|older in the environment stands in for the result, to see the
messages on a clean PC.
"""
from __future__ import annotations

import glob
import gzip
import hashlib
import json
import os
import re
import struct
import textwrap

VERSION = "game-check 1 (2026-12-30)"
EXE_NAME = "BLEACH_Rebirth_of_Souls.exe"
DLL_NAME = "steam_api64.dll"
DEPOT_ID = "1689621"
OVERRIDE = "BROS_GAME_CHECK"
WIDTH = 50                                     # the longest line a message may have
TITLE_UNOFFICIAL = "Not the official Steam release"
TITLE_OLDER = "An older version of the game"

# Files that only Steam emulators, cracks and DLC unlockers leave beside the exe: (lower-case name, what leaves it).
# A name ending in "/" is a folder. None of them is in Steam's own list of the game (build 21095206) or in the repo.
MARKERS = (
    ("steam_settings/", "a Steam emulator, Goldberg"),
    ("steam_interfaces.txt", "a Steam emulator, Goldberg"),
    ("coldclientloader.ini", "a Steam emulator, Goldberg"),
    ("steam_emu.ini", "a Steam emulator"),
    ("smartsteamemu.ini", "a Steam emulator, SmartSteamEmu"),
    ("smartsteamemu/", "a Steam emulator, SmartSteamEmu"),
    ("steam_api64_o.dll", "the real steam_api64.dll moved aside by a DLC unlocker or an emulator"),
    ("cream_api.ini", "a DLC unlocker, CreamAPI"),
    ("onlinefix.ini", "a crack, Online-Fix"),
    ("onlinefix64.dll", "a crack, Online-Fix"),
    ("codex.ini", "a crack, CODEX"),
    ("steam_api64.cdx", "a crack, CODEX"),
    ("skidrow.ini", "a crack, SKIDROW"),
    ("3dmgame.ini", "a crack, 3DM"),
    ("ali213.ini", "a crack, ALI213"),
)
# what a plug-in writes when the exe's code is not the code it was written for (patch_ranked.log)
NOT_THIS_BUILD = re.compile(r"not the expected bytes|not as measured|is not the stock|are not this exe's|neither stock nor|"
                            r"game updated|another exe build|another build of the game|not the build it was written for")


# ------------------------------------------------------------------------------------------------ files and lists
def _sha1(path, limit=None):
    h = hashlib.sha1()
    n = 0
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
            n += len(b)
            if limit and n > limit:
                raise ValueError("larger than %d bytes" % limit)
    return h.hexdigest()


def _repo(base_dir):
    return base_dir or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def known_builds(base_dir=None):
    """Steam's own lists in the repo: {build (int): {"exe": (size, sha1), "dll": (size, sha1), "manifest": str}}."""
    out = {}
    for p in glob.glob(os.path.join(_repo(base_dir), "Files", "Stock", "steam_%s_*_*.tsv.gz" % DEPOT_ID)):
        m = re.search(r"steam_%s_(\d+)_(\d+)\.tsv\.gz$" % DEPOT_ID, p)
        if not m:
            continue
        rows = {}
        try:
            with gzip.open(p, "rt", encoding="utf-8") as f:
                for line in f:
                    k = line.split("\t", 1)[0].lower()
                    if k in ("bleach_rebirth_of_souls.exe", "steam_api64.dll"):
                        q = line.rstrip("\n").split("\t")
                        if len(q) >= 4 and re.fullmatch(r"[0-9a-f]{40}", q[3]):
                            rows["exe" if k.endswith(".exe") else "dll"] = (int(q[1]), q[3])
        except (OSError, ValueError, EOFError):
            continue
        if rows:
            out[int(m.group(1))] = dict(rows, manifest=m.group(2))
    return out


def steam_install(base_dir, game_path):
    """The player's own Steam for this folder, through vanilla_revert.steam_list: (build or None, {"exe": sha1, "dll":
    sha1}) when the folder is a Steam library's install with Steam's list of its build, else (build or None, {})."""
    try:
        try:
            from launcher import vanilla_revert as vr
        except Exception:
            import vanilla_revert as vr
        sl = vr.steam_list(_repo(base_dir), game_path)
        if not sl.hashed:
            return sl.build, {}
        got = {}
        for k, name in (("exe", EXE_NAME), ("dll", DLL_NAME)):
            row = sl.files.get(name.lower())
            if row and row[2]:
                got[k] = row[2]
        return sl.build, got
    except Exception:
        return None, {}


def in_steam_library(game_path):
    """True when the folder is a Steam library's install of the game (<library>\\steamapps\\common\\<folder>, with
    Steam's appmanifest_1689620.acf beside common\\)."""
    try:
        steamapps = os.path.dirname(os.path.dirname(os.path.normpath(game_path)))
        return os.path.isfile(os.path.join(steamapps, "appmanifest_1689620.acf"))
    except Exception:
        return False


def _patched_exe(game_path):
    try:
        with open(os.path.join(game_path, "launcher_patch_state.json"), "r", encoding="utf-8") as f:
            return json.load(f).get("exe") is True
    except Exception:
        return False


def markers(game_path):
    """[(name as it is on disk, what leaves it)] beside the exe."""
    try:
        names = {n.lower(): n for n in os.listdir(game_path)}
    except OSError:
        return []
    out = []
    for name, what in MARKERS:
        real = names.get(name.rstrip("/"))
        if real is None:
            continue
        isdir = os.path.isdir(os.path.join(game_path, real))
        if isdir == name.endswith("/"):
            out.append((real + ("\\" if isdir else ""), what))
    return out


def _has_bind(path):
    """True when the exe has the section Steam's DRM wrapper adds (.bind), False when not, None when unreadable."""
    try:
        with open(path, "rb") as f:
            h = f.read(4096)
        pe = struct.unpack_from("<I", h, 0x3C)[0]
        if h[pe:pe + 4] != b"PE\0\0":
            return None
        n, opt = struct.unpack_from("<H", h, pe + 6)[0], struct.unpack_from("<H", h, pe + 20)[0]
        s = pe + 24 + opt
        return any(h[s + 40 * i:s + 40 * i + 8].rstrip(b"\0") == b".bind" for i in range(n))
    except Exception:
        return None


# ------------------------------------------------------------------------------------------------ Authenticode
class Unreadable(Exception):
    """The signature is there but this module cannot read or check it: no proof either way."""


_HASH = {"2b0e03021a": "sha1", "608648016503040201": "sha256", "608648016503040202": "sha384",
         "608648016503040203": "sha512"}
_OID_SPC = "2b0601040182370201" + "04"         # 1.3.6.1.4.1.311.2.1.4 SpcIndirectDataContent
_OID_SIGNED = "2a864886f70d010702"              # 1.2.840.113549.1.7.2 signedData
_OID_MSGDIGEST = "2a864886f70d010904"           # 1.2.840.113549.1.9.4 messageDigest
_OID_RSA = "2a864886f70d010101"                 # rsaEncryption
_OID_O, _OID_CN = "55040a", "550403"


def _der(b, o, end=None):
    """(tag, start of the value, end of the value) of the DER element at o."""
    end = len(b) if end is None else end
    if o + 2 > end:
        raise Unreadable("short")
    t, n = b[o], b[o + 1]
    o += 2
    if n & 0x80:
        k = n & 0x7F
        if not 1 <= k <= 4 or o + k > end:
            raise Unreadable("length")
        n = int.from_bytes(b[o:o + k], "big")
        o += k
    if o + n > end:
        raise Unreadable("short")
    return t, o, o + n


def _kids(b, s, e):
    out, o = [], s
    while o < e:
        t, vs, ve = _der(b, o, e)
        out.append((t, o, vs, ve))
        o = ve
    return out


def _alg(b, el):
    """The hash name of an AlgorithmIdentifier element."""
    k = _kids(b, el[2], el[3])
    if not k or k[0][0] != 0x06:
        raise Unreadable("algorithm")
    oid = b[k[0][2]:k[0][3]].hex()
    if oid not in _HASH:
        raise Unreadable("an unknown hash %s" % oid)
    return _HASH[oid]


def _name(b, el):
    """{"O": ..., "CN": ...} of an X.501 Name element."""
    out = {}
    for rdn in _kids(b, el[2], el[3]):
        for atv in _kids(b, rdn[2], rdn[3]):
            k = _kids(b, atv[2], atv[3])
            if len(k) >= 2 and k[0][0] == 0x06:
                oid = b[k[0][2]:k[0][3]].hex()
                if oid in (_OID_O, _OID_CN):
                    out["O" if oid == _OID_O else "CN"] = b[k[1][2]:k[1][3]].decode("utf-8", "replace")
    return out


def _pe_ranges(data):
    """The PE's checksum field, its certificate directory entry and the certificate table: (checksum, entry, table
    offset, table size)."""
    try:
        if data[:2] != b"MZ":
            raise ValueError("not a PE file")
        pe = struct.unpack_from("<I", data, 0x3C)[0]
        if data[pe:pe + 4] != b"PE\0\0":
            raise ValueError("not a PE file")
        opt = pe + 24
        magic = struct.unpack_from("<H", data, opt)[0]
        if magic not in (0x10B, 0x20B):
            raise ValueError("not a PE file")
        entry = opt + (112 if magic == 0x20B else 96) + 4 * 8   # the data directories, then entry 4 (certificates)
        off, size = struct.unpack_from("<II", data, entry)
        return opt + 64, entry, off, size
    except struct.error:
        raise ValueError("not a PE file (cut short)")


def _pe_digests(data, name, ck, entry, off, size):
    """The Authenticode digest, two ways: of everything but the three ranges (what signing tools hash for a file with
    no gaps), and the way the specification puts it (headers, sections in file order, the data after them)."""
    h = hashlib.new(name)
    h.update(data[:ck]); h.update(data[ck + 4:entry]); h.update(data[entry + 8:off]); h.update(data[off + size:])
    out = [h.digest()]
    try:
        pe = struct.unpack_from("<I", data, 0x3C)[0]
        n, optsize = struct.unpack_from("<H", data, pe + 6)[0], struct.unpack_from("<H", data, pe + 20)[0]
        hdr = struct.unpack_from("<I", data, pe + 24 + 60)[0]
        g = hashlib.new(name)
        g.update(data[:ck]); g.update(data[ck + 4:entry]); g.update(data[entry + 8:hdr])
        secs = []
        for i in range(n):
            s = pe + 24 + optsize + 40 * i
            raw_size, raw = struct.unpack_from("<II", data, s + 16)
            if raw_size:
                secs.append((raw, raw_size))
        last = hdr
        for raw, raw_size in sorted(secs):
            g.update(data[raw:raw + raw_size])
            last = max(last, raw + raw_size)
        g.update(data[last:off] if off >= last else b"")
        g.update(data[max(last, off + size):])
        out.append(g.digest())
    except Exception:
        pass
    return out


def signature(path):
    """Who signed this PE file, and whether the signature holds:
    ("unsigned", None) | ("valid", signer) | ("changed", signer: the file is not what was signed) |
    ("bad", signer: the signature does not verify). Raises Unreadable when it cannot tell, OSError, ValueError."""
    with open(path, "rb") as f:
        data = f.read()
    ck, entry, off, size = _pe_ranges(data)
    if not off or not size:
        return "unsigned", None
    if off + 8 > len(data) or off + size > len(data):
        raise Unreadable("the certificate table is past the end of the file")
    wlen, _rev, wtype = struct.unpack_from("<IHH", data, off)
    if wtype != 2 or wlen < 9 or off + wlen > len(data):
        raise Unreadable("not a PKCS#7 certificate")
    b = data[off + 8:off + wlen]
    try:
        t, s, e = _der(b, 0)
        ci = _kids(b, s, e)
        if b[ci[0][2]:ci[0][3]].hex() != _OID_SIGNED or ci[1][0] != 0xA0:
            raise Unreadable("not signed data")
        t, s, e = _der(b, ci[1][2])
        sd = _kids(b, s, e)
        enc = next(k for k in sd if k[0] == 0x30)
        certs = next((k for k in sd if k[0] == 0xA0), None)
        sis = sd[-1]
        eci = _kids(b, enc[2], enc[3])
        if b[eci[0][2]:eci[0][3]].hex() != _OID_SPC or eci[1][0] != 0xA0:
            raise Unreadable("not Authenticode")
        spc = _der(b, eci[1][2])                     # SpcIndirectDataContent
        spc_value = b[spc[1]:spc[2]]
        dinfo = _kids(b, spc[1], spc[2])[1]          # DigestInfo
        dk = _kids(b, dinfo[2], dinfo[3])
        pe_hash, pe_digest = _alg(b, dk[0]), b[dk[1][2]:dk[1][3]]
        si = _kids(b, sis[2], sis[3])[0]
        sk = _kids(b, si[2], si[3])
        ias = _kids(b, sk[1][2], sk[1][3])           # issuerAndSerialNumber
        issuer, serial = b[ias[0][1]:ias[0][3]], b[ias[1][1]:ias[1][3]]
        si_hash = _alg(b, sk[2])
        attrs = next(k for k in sk if k[0] == 0xA0)
        enc_digest = next(k for k in sk[4:] if k[0] == 0x04)
        signer, key = None, None
        for c in _kids(b, certs[2], certs[3]) if certs else []:
            tbs = _kids(b, *_der(b, c[2])[1:])
            i = 1 if tbs and tbs[0][0] == 0xA0 else 0
            if b[tbs[i][1]:tbs[i][3]] == serial and b[tbs[i + 2][1]:tbs[i + 2][3]] == issuer:
                signer = _name(b, tbs[i + 4])
                spki = _kids(b, tbs[i + 5][2], tbs[i + 5][3])
                ak = _kids(b, spki[0][2], spki[0][3])
                if b[ak[0][2]:ak[0][3]].hex() != _OID_RSA:
                    raise Unreadable("the signer's key is not RSA")
                bits = b[spki[1][2] + 1:spki[1][3]]   # BIT STRING: the unused-bits byte, then RSAPublicKey
                rk = _kids(bits, *_der(bits, 0)[1:])
                key = (int.from_bytes(bits[rk[0][2]:rk[0][3]], "big"), int.from_bytes(bits[rk[1][2]:rk[1][3]], "big"))
                break
        if signer is None:
            raise Unreadable("no certificate of the signer")
        who = signer.get("O") or signer.get("CN") or "?"
        if pe_digest not in _pe_digests(data, pe_hash, ck, entry, off, size):
            return "changed", who
        md = None
        for a in _kids(b, attrs[2], attrs[3]):
            ak = _kids(b, a[2], a[3])
            if b[ak[0][2]:ak[0][3]].hex() == _OID_MSGDIGEST:
                v = _kids(b, ak[1][2], ak[1][3])[0]
                md = b[v[2]:v[3]]
        if md is None:
            raise Unreadable("no message digest")
        if md != hashlib.new(si_hash, spc_value).digest():
            return "changed", who
        n, ex = key
        sig = int.from_bytes(b[enc_digest[2]:enc_digest[3]], "big")
        k = (n.bit_length() + 7) // 8
        em = pow(sig, ex, n).to_bytes(k, "big")
        signed = b"\x31" + b[attrs[1] + 1:attrs[3]]  # the attributes as a SET, as they were signed
        want = hashlib.new(si_hash, signed).digest()
        j = em.find(b"\x00", 2)
        if em[:2] != b"\x00\x01" or j < 10 or set(em[2:j]) != {0xFF}:
            return "bad", who
        di = em[j + 1:]
        dk = _kids(di, *_der(di, 0)[1:])
        if _alg(di, dk[0]) != si_hash or di[dk[1][2]:dk[1][3]] != want:
            return "bad", who
        return "valid", who
    except (IndexError, StopIteration, struct.error) as e:
        raise Unreadable("cannot be read (%s)" % (type(e).__name__,))


def _is_valve(who):
    return bool(who) and re.match(r"(?i)valve(\b|$)", who.strip()) is not None


# ------------------------------------------------------------------------------------------------ the check
def check(game_path, base_dir=None):
    """The facts. Never raises for a missing or unreadable file: they are notes."""
    forced = os.environ.get(OVERRIDE, "").strip().lower()
    if forced in ("unofficial", "older"):
        return {"verdict": forced, "forced": True, "build": 21095206, "game_build": 20000000, "evidence":
                [("steam_api64.dll", "is not Valve's: it has no signature")] if forced == "unofficial" else [],
                "markers": [("steam_settings\\", "a Steam emulator, Goldberg")] if forced == "unofficial" else [],
                "notes": ["(%s=%s: a made-up result)" % (OVERRIDE, forced)], "steam_install": False, "steam_library": False,
                "exe": None, "dll": None}
    builds = known_builds(base_dir)
    newest = max(builds) if builds else None
    r = {"verdict": "official", "build": newest, "game_build": None, "evidence": [], "markers": markers(game_path),
         "notes": [], "steam_install": False, "steam_library": in_steam_library(game_path), "exe": None, "dll": None,
         "exe_skipped": False,
         "build_exe_size": builds[newest]["exe"][0] if newest is not None and "exe" in builds[newest] else None}
    exe, dll = os.path.join(game_path, EXE_NAME), os.path.join(game_path, DLL_NAME)
    steam_build, steam = None, None                                   # the player's own Steam, read once when needed

    def own_steam():
        nonlocal steam_build, steam
        if steam is None:
            steam_build, steam = steam_install(base_dir, game_path)
            r["steam_install"] = bool(steam)
        return steam_build, steam

    # steam_api64.dll
    if not os.path.isfile(dll):
        r["notes"].append("steam_api64.dll is not beside the exe (the game cannot start without it)")
    else:
        try:
            size, sha = os.path.getsize(dll), _sha1(dll, 64 << 20)
            r["dll"] = {"size": size, "sha1": sha}
            ok = {v["dll"][1] for v in builds.values() if "dll" in v}
            if sha in ok:
                r["dll"]["is"] = "Steam's"
            elif sha == own_steam()[1].get("dll"):
                r["dll"]["is"] = "Steam's (this PC's Steam list)"
            else:
                state, who = signature(dll)
                r["dll"]["signature"] = (state, who)
                if state == "valid" and _is_valve(who):
                    r["dll"]["is"] = "Valve's (signed)"
                elif state == "unsigned":
                    r["evidence"].append(("steam_api64.dll", "is not Valve's: it has no signature"))
                elif state == "valid":
                    r["evidence"].append(("steam_api64.dll", "is not Valve's: it is signed by %s" % who))
                elif state == "changed":
                    r["evidence"].append(("steam_api64.dll", "is not Valve's: it was changed after it was signed"))
                else:
                    r["evidence"].append(("steam_api64.dll", "is not Valve's: its signature does not verify"))
        except Unreadable as e:
            r["notes"].append("steam_api64.dll's signature could not be read (%s): not counted" % e)
        except ValueError as e:              # no Windows DLL at all (damaged?): the game cannot load it; no proof of a crack
            r["notes"].append("steam_api64.dll is not a Windows DLL (%s): damaged? Not counted" % e)
        except OSError as e:
            r["notes"].append("steam_api64.dll could not be read (%s)" % e)
    # the exe
    if _patched_exe(game_path):
        r["exe_skipped"] = True
        r["notes"].append("the launcher's own exe patch is on: the exe is not checked")
    elif not os.path.isfile(exe):
        r["notes"].append("%s is not in the game folder" % EXE_NAME)
    else:
        try:
            size, sha = os.path.getsize(exe), _sha1(exe)
            r["exe"] = {"size": size, "sha1": sha}
            hit = [b for b, v in builds.items() if v.get("exe", (0, ""))[1] == sha]
            if hit:
                r["game_build"] = max(hit)
            else:
                sb, own = own_steam()
                if own.get("exe") == sha and sb and str(sb).isdigit():
                    r["game_build"] = int(sb)
                    r["exe"]["is"] = "Steam's (this PC's Steam list)"
            if r["game_build"] is None:
                r["exe"]["bind"] = _has_bind(exe)
        except (OSError, ValueError) as e:
            r["notes"].append("%s could not be read (%s)" % (EXE_NAME, e))
    if r["evidence"] or r["markers"]:
        r["verdict"] = "unofficial"                                    # proof: see the module's docstring
    elif r["dll"] is None or "is" not in r["dll"]:
        r["verdict"] = "unknown"                                       # no steam_api64.dll, or one that cannot be told
    elif r["exe_skipped"]:
        r["verdict"] = "official"
    elif r["exe"] is None or r["game_build"] is None:
        r["verdict"] = "unknown"
    elif newest is not None and r["game_build"] < newest:
        r["verdict"] = "older"
    return r


def _exe_unknown(r):
    return bool(r.get("exe")) and not r.get("game_build")


def lines(r):
    """The result in words, one line each: for the launcher's log and for Save reports."""
    out = []
    v = r.get("verdict")
    if v == "unofficial":
        why = ["%s %s" % e for e in r["evidence"]] + ["%s is there (%s)" % m for m in r["markers"]]
        out.append("NOT the official Steam release of the game: " + "; ".join(why) + "%s. We only support the official "
                   "Steam release of the game." % ("; its exe is no build this launcher knows" if _exe_unknown(r) else ""))
    elif v == "older":
        out.append("An older official build of the game: Steam build %s; the patch is made for build %s. Update the "
                   "game in Steam." % (r.get("game_build"), r.get("build")))
    elif v == "unknown":
        e = r.get("exe")
        if e:
            bind = e.get("bind")
            out.append("The game's exe is no build this launcher knows (%s bytes, SHA-1 %s%s; Steam's build %s is %s): "
                       "a newer Steam update, or an exe changed by something else"
                       % ("{:,}".format(e["size"]), e["sha1"][:12],
                          "" if bind is None else ("; Steam's DRM wrapper is there" if bind else
                                                   "; Steam's DRM wrapper (.bind) is NOT there"),
                          r.get("build") or "?",
                          "{:,} bytes".format(r["build_exe_size"]) if r.get("build_exe_size") else "?"))
        else:
            out.append("The game could not be checked")
    else:
        d = (r.get("dll") or {}).get("is", "")
        out.append("The official Steam release of the game%s (the exe %s; steam_api64.dll %s)" % (
            ", build %s" % r["game_build"] if r.get("game_build") else "",
            "not checked" if r.get("exe_skipped") else "as Steam ships it",
            "signed by Valve" if d.startswith("Valve") else "as Steam ships it"))
    out += ["(%s)" % n for n in r.get("notes", [])]
    return out


# ------------------------------------------------------------------------------------------------ the question
def _wrap(par):
    return textwrap.wrap(par, WIDTH) or [""]


def text_unofficial(r):
    out = _wrap("This copy of BLEACH Rebirth of Souls is not the official Steam release:") + [""]
    items = ["%s %s" % e for e in r["evidence"]] + ["%s (%s)" % m for m in r["markers"]]
    for it in items[:6]:
        w = textwrap.wrap(it, WIDTH - 5)
        out += ["  - " + w[0]] + ["    " + x for x in w[1:]]
    if len(items) > 6:
        out.append("  ... and %d more" % (len(items) - 6))
    out += [""] + _wrap("We only support the official Steam release of the game.%s" % (
        " This copy's exe is not the build the patch is made for, so most of the patch stays off, and the game can "
        "crash." if _exe_unknown(r) or r.get("forced") else "")) + [""]
    if r.get("steam_library") or r.get("steam_install"):
        out += _wrap("To put Steam's own files back: in Steam, right-click the game > Properties > Installed Files > "
                     "Verify integrity of game files, then delete the files named above.")
    else:
        out += _wrap("If you own the game on Steam, install it with Steam and choose that folder in the launcher.")
    out += ["", "Start the game anyway?"]
    return "\n".join(out)


def text_older(r):
    out = _wrap("This is an older version of BLEACH Rebirth of Souls (Steam build %s). The patch is made for build %s, "
                "so most of it stays off on this one." % (r.get("game_build"), r.get("build"))) + [""]
    out += _wrap("Update the game in Steam, then start it here again. The launcher starts the game itself, so Steam "
                 "does not update it on its own then.") + ["", "Start the game anyway?"]
    return "\n".join(out)


def ok_to_start(messagebox, game_path, base_dir=None):
    """Asked by launch_patched before the game starts: True starts it, False does not. Never raises."""
    try:
        r = check(game_path, base_dir)
        for x in lines(r):
            print("[game] " + x)
        if r["verdict"] == "unofficial":
            go = messagebox.askyesno(TITLE_UNOFFICIAL, text_unofficial(r), icon="warning", default="no")
        elif r["verdict"] == "older":
            go = messagebox.askyesno(TITLE_OLDER, text_older(r), icon="warning", default="no")
        else:
            return True
        print("[game] " + ("the player starts the game anyway" if go else "the game was NOT started (the player's "
                                                                          "answer)"))
        return bool(go)
    except Exception as e:
        try:
            print("[game] the check failed (%s): the game starts as before" % e)
        except Exception:
            pass
        return True


# ------------------------------------------------------------------------------------------------ the last start
def plugin_counts(game_path, cap=16 << 20):
    """The last start in patch_ranked.log: {"when", "armed", "declined", "faulted", "not_this_build"} or None."""
    try:
        with open(os.path.join(game_path, "patch_ranked.log"), "rb") as f:
            size = f.seek(0, 2)
            f.seek(max(0, size - cap))
            t = f.read().decode("utf-8", "replace")
    except OSError:
        return None
    i = t.rfind("dinput8 proxy loaded INTO GAME")
    if i < 0:
        return None
    j = t.rfind("\n", 0, i) + 1
    seg = t[j:]
    m = re.match(r"\[([0-9:.]+)\]", seg)
    out = {"when": m.group(1) if m else None, "armed": [], "declined": [], "faulted": [], "not_this_build": 0}
    for line in seg.splitlines():
        if "BROS/plugins:" in line:
            n = re.search(r'"([^"]+\.dll)"', line)
            if n and re.search(r'" armed\b', line):
                out["armed"].append(n.group(1))
            elif n and "declined to arm" in line:
                out["declined"].append(n.group(1))
            elif n and "FAULTED" in line:
                out["faulted"].append(n.group(1))
        elif NOT_THIS_BUILD.search(line):
            out["not_this_build"] += 1
    return out
