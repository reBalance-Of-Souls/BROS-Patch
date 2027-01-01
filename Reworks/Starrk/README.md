# Starrk rework (beta)

Coyote Starrk (pl033) reworked, as a launcher switch the way main ships the Komamura rework: Advanced settings > "Starrk
rework (beta)", ON unless switched off (`launcher/starrk_rework.py`; ON by default since main's maintainer's update of
2026-11-16, the opposite of the Komamura rework). OFF, nothing of this folder reaches the game. ON, on any patched
version (ReBalance of Souls V2.0, V1.6, V1.7; never the Steam game or a vanilla plus version), a launch installs his
files from here, his rows of the shared tables, his new files and names in the game's two registries, and his plugin.

Built from the rework's dev environment -- branch `starrk-rework`, version folder `GameVersions/Bleach Rebalance of
Souls V1.7 Starrk Rework` at `bf9a23c` (change 336) -- on main at `cc06bcf`. That folder's `README.md` and
`Plugin/README.md` say what each of its 336 changes does and why; this folder is its beta copy. Rebuild it from there
rather than editing it here.

## Forms

| Form | Engine form | Tables |
|---|---|---|
| Base, with Lilynette as a summon | 0 | `1_normal`, `combo` |
| Gun Form (Awakening) | 1 | `2_evo`, `evo_combo` |
| Wolf / Sword Form (Reawakening, method 1) | 2 | `3_rev`, `rev_combo` |

## What a launch installs while it is ON

- `Script/`, `Motion/` -> the game's, after the version's (the version's are mirrored at every launch): his action,
  combo and motion packages (`pl033.tadjpkg`, `pl033.tcmbpkg`, `pl033.tactpkg`), his CPU's action list
  (`AiActList_pl033.fsv`), his costume table (`cos_pl033.fsv`: his Awakening and Reawakening forms' rows) and his
  summons' ObjectConfig rows (ten files at new paths).
- `Overlay/` -> the game's root through the launcher's overlay pairs (the stock file backed up the first time, put back
  by the first launch without it): 27 cutscenes (`Demo/`), 44 CPU attack files (`AiAttackData/pl033/`), his effects,
  models and spirit icon in both quality tiers (`00HIGH/`, `01MIDDLE/`), his HUD (`ui/`), his two voice banks and the
  music bank (`Sound/`). 84 of the files here are at paths the Steam game does not have: removed by the first launch
  with the switch OFF.
- `rows.json` -> Starrk's rows of the version's shared tables (`CharaStatus.fsv`, `CharaModelVisible.fsv`,
  `MdlDefaultVisible.fsv`, `WepVisible.fsv`, `additional_status_effect.fsv`, `chara_bgm.tbl`), each table re-encoded
  with its own version, key and tail; nobody else's row.
- `fnames.json` and the manifest's `register` -> `Fnames/filename.bin` (7 names: his Gun Form weapon model, Lilynette's
  costume model, his third spirit icon) and `Fnames/file_exist.htable` (a row for each of his 57 registered new files):
  the game sees no file without its row.
- `Plugin/pl033rw.dll` -> `ReBalanceOfSouls\` once the plugins are in (it is not in Files/Matchmaking/Plugins, so OFF is
  the version exactly; the content pool counts it, so ON players meet ON players). Its source is
  `Plugin/pl033rw_plugin.c`, built by `Plugin/build_pl033rw.sh` (clang + lld-link, or the zig line in it), documented in
  `Plugin/README.md`: 57 exe sites, every one checked against the stock exe before anything is written.

## From main, and not

- Taken: main's cast-wide sonido-out timings (ComboStart and CancelTiming 24, ObjectSpeedChange to 16) in his three
  forms' `syunpo_out_act`; main's CPU combos (every follow-up row's `prob` 1.00) and its typo fix (`sp_overtak01_d1` ->
  `sp_overatk01_d1`); main's one change to the music bank (a playlist's volume).
- Not taken (the owner, 2026-11-15: keep the rework's numbers): main's nerf of old Starrk's wolves' Gun Form follow-up
  (`minion00_sp_atk01_1_wp02`), its nerf of his Awakening SP1 follow-up (the rework made that move lasers), and his Base
  sonido-in's `f0` 18 -> 30.

## Not with

- The Komamura rework's round 2 plugin (`pl023rework.dll` md5 14b2a335...): its stand wraps every fighter's update and
  weapon visibility in the same vtable entries as `pl033rw.dll` (OPlayableBase / OOnlinePlayable slots 37 and 148) and
  the plugin host refuses the second claim; a launch with both switches ON and that build is refused and says why. Its
  round 2c plugin hooks inside those functions and runs beside this one.
- A music bank the version changes later: the rework's `Sound/bgm.bnk` is V1.5's of 2026-11-15 plus his themes; when the
  version's is another, the launch leaves the rework's bank out (and his `chara_bgm` row, so his Awakening theme is the
  version's) and says so. Rebuild it from the version's then.
