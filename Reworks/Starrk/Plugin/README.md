# pl033rw.dll — the Starrk rework's switch-off

Source of `../Overlay/ReBalanceOfSouls/pl033rw.dll`. It is a **version plugin**: the launcher installs it only
when "Bleach Rebalance of Souls V1.7 Starrk Rework" is launched, and removes it on a switch to any other
version. It also refuses to arm when the installed `Script/Action/pl033.tadjpkg` has no `3_rev\ct` actions
(i.e. is not the rework's data). This folder is not installed into the game.

## Why

The rework moves Starrk up one form: form 0 = the new Base, form 1 = Gun Form (`2_evo`, `evo_` names),
form 2 = Wolf/Sword Form (`3_rev`, `rev_` names, reached by Reawakening). Starrk's vanilla rules live in the
exe, in his behaviour block (`.data 0x1418E5050`, copied into each fighter at `+0x13C0`), keyed on form
numbers and exact `evo_` action names, so without this plugin they would fire on the wrong forms (the Gun
Kikon would cost a Konpaku, Gun SP2 would add wolves, entering Gun Form would give 4 wolves, and the SP2
install would not run in Gun Form).

## What it patches (all or nothing; every site checked, then claimed, then written)

| Owner | RVA | Len | What |
|---|---|---|---|
| `pl033rw.dll` | `0x5066DF` | 9 | P1: Starrk's per-action wolf/Konpaku name table never matches (`test rbx,rbx / je` → `jmp`) |
| `pl033rw.dll` | `0x506832` | 13 | P2: SP1-while-installed SP cost, `form == 0` → `form <= 1` |
| `pl033rw.dll` | `0x529718` | 13 | P3: SP2 install start, `form == 0` → `form <= 1` |
| `pl033rw.dll` | `0x5294E3` | 13 | P3: SP2 install per-frame drain, `form == 0` → `form <= 1` |
| `pl033rw.dll` | `0x5291B1` | 20 | P3: SP2 install end, `form == 0` → `form <= 1` |
| `pl033rw.dll` | `0x4225AD` | 9 | P6: Starrk/Aizen SP-cost exemption, form 0 → form 1 |
| `pl033rw.dll` | `0x47562A` | 13 | P6: Starrk/Aizen Ichibe-status exemption, form 0 → form 1 |
| `pl033rw.dll` | `0x4930A3` | 9 | P6: the same, second site, form 0 → form 1 |
| `pl033rw.dll` | `0x18E5110` | 8 | S1: behaviour block slot `+0x0C0` (enter form 1) := the form-0 entry's `_Func_impl` vtable (install off, no wolves) |
| `pl033rw.dll` | `0x18E5190` | 8 | S2: slot `+0x140` (enter form 2) := the same (a Gun Form install ends on Reawakening); since 077 a vtable in the DLL (M1's pattern: the form-0 entry's vtable `0x146AA50`, its complete-object locator and `_Target_type`, but `_Copy` / `_Move` and `_Do_call`) whose `_Do_call` runs the form-0 entry `0x529E60` with every argument and then starts the wolf stock: 4 wolves since 248 (6 before), a fresh burn (W) |
| `pl033rw.dll` | `0x148D878` | 31 | P8: the demo-name special case `pl033_evo_ct_sp_break01_maxout` → `pl033_rev_…` (3 bytes change) |
| `pl033rw.dll` | `0x46C286` | 10 | F1 (003): fighting-spirit meter selector `0x46C230`, `movabs rcx,0x100010000a` → `0x120010000a`: the "form 2 keeps the full meter" set {1, 3, 20, 36} gains Starrk (33) |
| `pl033rw.dll` | `0x46C40F` | 10 | F2 (003): the same mask in the fighting-spirit state machine `0x46C3C0` (form 2 leaves Sublimation/Spirit Drive as they were) |
| `pl033rw.dll` | `0x471CCE` | 10 | F3 (003): the same mask in Transform `0x471160` (entering form 2 fills meter 2) |
| `pl033rw.dll` | `0x491378` | 10 | F4 (003): the same mask, inline selector in the fighting-spirit credit `0x4907B0` |
| `pl033rw.dll` | `0x14BB21` | 1 | H1 (003): the HUD Kikon resolver's case byte for id 33 (table `0x14BB00`): 7 (vanilla Primera: form 1 and own Konpaku ≤ 3 → 2.0) → 10 (the default: the data value of the performable Kikon) |
| `pl033rw.dll` | `0x46C3C0` | 5 | K1 (006): the fighting-spirit state machine's first instruction (`mov [rsp+8],rbx`) → `jmp` to a thunk from `host->alloc_near`; the detour runs the state machine (the instruction is replayed in a trampoline) and, when Starrk's Sublimation byte `+0x11F0` changed, refreshes his healthbar Kikon number |
| `pl033rw.dll` | `0x506FCF` | 10 | W1 (008): Starrk's unique_combo handler `0x140506F90`, its range check (`cmp r9d,0x16 / ja`, r9d = value − 1) → `jmp` to a stub from `host->alloc_near` + 5 NOPs: value 24 = "the current attack neither hit nor was guarded"; since 073, 25 / 26 / 27 / 28 = Motivation (lane `+0x1A14`, truncated) is 0 / 1..49 / 50..99 / 100 (Base's Signature by Motivation); since 079, 29 = Base's SP1: Lilynette gone (lane `+0x1A34`'s low word 0), then the handler's own answer to 20 (`0x507097`, the jump table's entry for 20: the SP gauge covers the node's `reiryoku_cost`), entered as the table enters it -- its bytes, the gauge's name and the table's entry are checked before anything is written; since 090, 30 / 31 = the Wolf Form Signature's left / right wolf armed (K's lane `+0x1A1C` bit 16 / 17: his last wolf command was a light or the dash light / the heavy or the SFA) and able (bit 18 / 19: it can explode now), 32 / 33 = the left / right wolf able (the Signature's chain in 090; since 091 no node asks for them), each with that wolf live this frame or the last (bits 0 / 2, 1 / 3), then the handler's own answer to 5 (`0x50704A`: `movss xmm0,[rbx+0x1A38]` -- the stock -- / `comiss xmm0,[1.0f]` / `jmp` to its `setae bl`, `0x506FFF`), entered as the table enters it -- its bytes, the 1.0f, the `setae` and the table's entry for 5 are checked too; since 235, 34 = his SP2 after the Kikon block: form 2 (`+0x1094`) and X's state done (lane `+0x1A24` bits 0..1 = 3), then the handler's own answer to 20, as 29 -- the combo table's `sp_atk02_x` node (since 237 from neutral only), "Lilinette... I Can Still Fight."; since 237, 35 = form 2 and X's state not done, then the same -- the SP2's node in his combos, so none there after the block; since 239, 34 also needs his rival free: [`+0x5F0`] while its control block [`+0x610`] is alive and its vtable a fighter's, its action's type (`+0xFA0`) not 14 / 16 and its name (`+0x1370`) neither `dam_*` nor `guard_hit*`, one `evo_` / `rev_` off first; no rival to read, no test (`tools/b239/asm/w1_stub.s`: the stub 534 bytes, its block 576, seven slots); since 259 that test is jumped over (`tools/b259/asm/w1_stub.s`: `jne cost` → `nop` / `jmp cost`, two bytes) -- 34 answers by the form, X's state and the gauge alone again, at the neutral node and at the combo node `195`; every other value runs the replayed check and goes on as before |
| `pl033rw.dll` | `0x8F2AD0` | 7 | D1 (010): in the mover `0x1408F24D0` (CModelAnim's update: every model's root motion), `mov rcx,[rax+0x68] / test rcx,rcx` → `jmp` to a thunk from `host->alloc_near` + 2 NOPs: when the model belongs to Starrk (id 33) in one of the four Gun Form Signature actions, the frame's world x/z (xmm8/xmm11) turns to where the analog stick points; then the two instructions are replayed and it returns to `0x8F2AD7`; since 099, for a live Starrk outside those four actions, A4: while his action is a back step marked as a later dodge (lane `+0x1A68`), the frame's world x/z is 0 |
| `pl033rw.dll` | `0x467BB9` | 9 | C1 (027): in the damage applier `0x140467B60` (fighter vtable slot 81: every damage a fighter takes), right after its prologue, `movaps xmm6,xmm2 / mov rax,rdx / mov rsi,rcx` → `jmp` to a thunk from `host->alloc_near` + 4 NOPs: the thunk replays the three, asks `c1_factor` and multiplies xmm6 (the damage the applier goes on with; xmm2 takes the same value, it is dead after the copy), then returns to `0x467BC2`. A hit of one of the four Gun Form Signature actions by a live Starrk, reached from the hit reception: the k-th of one Signature (k = 0, 1, 2 …) × `C1_RATE`^k (0.5 in 027–045, 1.0 since 046: counted and logged only); every other call × 1. Since 070 `c1_factor` also hands Base's counter its rewards (M) |
| `pl033rw.dll` | `0x4A61BB` | 7 | A1 (059; 060): in the action resolver `0x1404A5400`, the step name for direction 3: `lea r10,[rip+"step_b"]` → `jmp` to a thunk from `host->alloc_near` + 2 NOPs; the thunk saves every volatile register, asks `a1_name(r14 = the fighter)` and puts its answer in r10, then returns to `0x4A61C2`: `"step_b2"` (a literal in the DLL) when the fighter is a live Starrk (any form) whose lane `+0x1A64` is ≥ 0.5 (his last back step went left; the back-step actions write it), the exe's `"step_b"` otherwise |
| `pl033rw.dll` | `0x4A6223` | 7 | A1 (059; 060): the same load after the name's buffer grew (`0x14008C790`); a second thunk, back to `0x4A622A` |
| `pl033rw.dll` | `0x53D938` | 5 | A2 (059; 060): in the hit resolution `0x14053D690`, after OnAvoid when the defender's action type is 3, `call 0x140543C80` (the step slow) → `call` a thunk from `host->alloc_near`: it keeps rcx/rdx/r8/r9, asks `a2_slow(rsi = the defender)`, which writes the two step-slow times (CommonParam `dmg_step_slow_time` at `0x18DB8C4`, `atk_step_slow_time` at `0x18EBBA0`, read only by `0x543C80` and its callback `0x5442C0`) as CommonParam's × 4 (since 099; × 2 before) for Starrk's back step (a live Starrk in any form in `step_b` / `step_b2`, with or without `evo_` / `rev_`; since 060, Base only in 059) and × 1 otherwise, then jumps to `0x543C80`, which returns to `0x53D93D` as before. Since 070 `a2_slow` also rewards Base's perfect side step (M) |
| `pl033rw.dll` | `0x53D793` | 6 | A3 (065; 066): in the hit resolution `0x14053D690`, the defender's protect check on list 1 (`call qword ptr [rax+0x390]`: the ヒット判定なし protects; covered → the avoid path) → `call` a thunk from `host->alloc_near` + 1 NOP: the thunk makes the call (through `a3_check` since 066), then lets `a3_decide(rcx = the defender, rbx = the hit event, its answer, 1)` record the dodge of Starrk's back step, and goes back to `0x53D799` with the answer unchanged. Since 070 `a3_decide` also takes the dodge's guard cost and gives its Motivation (M); since 099 it notes for A4 whether the dodged hit came from the move the rival is in (lane `+0x1A68` bit 31); since 111 it notes for R1 his back step's frame at the dodge (bits 18..23); since 124 it records a summon's or a projectile's dodge for R4 (lane `+0x1A68` bit 30, the dodged hit's key in `+0x1A60`), covers only that key while R4's countdown runs (`a3_check`), and restarts the countdown on each frame the dodged swing touches him |
| `pl033rw.dll` | `0x1464300` | 8 | A3 (066; 068): `.rdata`, OPlayableBase vtable (`0x1463F70`) +0x390, the protect check `0x4A2EE0` (fighter, hit record, list, flag → al, 0 = covered; reached only through the three fighter vtables, never called directly) → `a3_check` in the DLL, which calls `0x4A2EE0` and changes the answer only for a live Starrk with a recorded dodge |
| `pl033rw.dll` | `0x142C508` | 8 | A3 (066; 068): the same in OOnlinePlayable's vtable (`0x142C178`) +0x390. OMenuCharacterBase's (`0x1432CA8`) is left alone |
| `pl033rw.dll` | `0x1464278` | 8 | A3 (067): `.rdata`, OPlayableBase vtable (`0x1463F70`) +0x308, the action-start notice `0x433790` (`inc dword ptr [rcx+0x918]` -- the action serial -- then the action's name, passed by value, is destroyed; reached only through the fighter vtables, never called directly) → `a3_acted` in the DLL, which calls `0x433790` with every argument and, when the action that ends is the back step of a live Starrk that dodged, closes the step cancel (`+0x1274` = 0). Since 070 it also sets a live Starrk's Motivation to 0 outside Base (M); since 099 it marks a live Starrk's new action for A4 (lane `+0x1A68`, bits 0..16) |
| `pl033rw.dll` | `0x142C480` | 8 | A3 (067): the same in OOnlinePlayable's vtable (`0x142C178`) +0x308. OMenuCharacterBase's (`0x1432C20`) and the three other classes that share `0x433790` are left alone |
| `pl033rw.dll` | `0x18E50D0` | 8 | M1 (070): `.data`, Starrk's behaviour block (`0x18E5050`) slot `+0x080`, the `std::function` FighterUpdate (`0x4784C0`) calls every frame in form 0: its `_Func_impl` vtable pointer (`0x14648F8`: `_Copy` / `_Move` `0x529E40`, `_Do_call` `0x529C10`, `_Target_type` `0x529C00`, `_Delete_this` `0x98000`, `_Get` `0x98010`) → a vtable in the DLL with the same entries but `_Copy` / `_Move` (they put this vtable in the copy each fighter takes at set-up, `0x466F70`) and `_Do_call` (`m_do_call`: `0x529C10` with every argument, then Motivation's per-frame check). The stock vtable is checked entry by entry, and `0x529C10`, `0x46C230`, `0x46C2E0` by their first bytes, before anything is written |
| `pl033rw.dll` | `0x2142B0` | 5 | U1 (072): Pl33's wolf-icon setter `0x2142B0` (controller, count, flag), which the game calls directly (not through the vtable) for uiId 33's controller from `0x21EC00` and twice from `0x14BB40`: its first instruction (`mov [rsp+0x18],rbx`) → `jmp` to a block from `host->alloc_near`, `jmp [rip]` → `u1_wolves`, which sends the call on (the instruction replayed in a trampoline, then `0x2142B5`) only for an object whose vtable is Pl33's (`0x143F458`, the stock wolf row) and skips it for any other (H's gauge, whose 0x18-byte element vector the setter would read as Pl33's 0x200-byte icon block; since 078 H shows the wolf icons from the stock itself) |
| `pl033rw.dll` | `0x145F878` | 8 | L (076): `.rdata`, OMinionBase's vtable (`0x145F630`) +0x248, a minion's hit reception `0x43D340` (this, the hit record, two more by-value arguments: when the record's hit data `+0x18` has damage it posts `hit_damage` to the minion's behaviour, then it destroys all three; reached only through the vtables, OMenuMinionBase's `0x1432488` left alone) → `l_hit` in the DLL, which reads the stock test first, calls `0x43D340` with every argument, and then, for Starrk's live `minion01` (Lilynette) in `lily_taunt` / `lily_cero` (`lily_sp1` since 079) hit with damage, gives +10 Motivation once per summon and starts `minion01\lily_blown` through her own vtable +0x220 (`0x907080`). `0x907080`'s bytes, the vtable's +0x220 and `0x43D340`'s prologue are checked before anything is written |
| `pl033rw.dll` | `0x145F758` | 8 | L2 (079): `.rdata`, OMinionBase's vtable (`0x145F630`) +0x128, a minion's per-frame update `0x43CA00` (this, dt in xmm1: the minion's behaviour, then OCharacterBase's `0x434CD0`; reached only through the vtables, OMenuMinionBase's `0x14325B0` left alone) → `l_update` in the DLL, which, for Starrk's live `minion01` in one of her actions before its last frame, holds Lilynette's lock (lane `+0x1A34`'s countdown at 2 at least) and, in `lily_sp1` from her cero's frame 536, gives +25 Motivation once a summon, then calls `0x43CA00` with both arguments (the minion is not read after it). `0x43CA00`'s prologue is checked before anything is written |
| `pl033rw.dll` | `0x43D1B1` | 5 | J1 (081): in OMinionBase's "my attack hit" handler `0x43CC80` (its vtable +0x240; r12 = the minion from `0x43CCC0` on), the call of the owner's on-hit `0x4B0430` (owner, hit info, record: the owner's SP-gauge gain) → `call` a thunk from `host->alloc_near` (`tools/b081/asm/j_thunk.s`, 83 bytes): it keeps rcx / rdx / r8 / r9, calls `j_note(owner, the minion, 0)`, then jumps to `0x4B0430` with its own arguments, which returns to `0x43D1B6` as before. `j_note`: for Starrk's live left wolf (`minion02`) in the wolf move he is in, his status block's `+0x704` := 1 and `+0x706` := 0, as his own hit sets them. `0x4B0430`'s, `0x4B0750`'s and GetWorldPos's (`0x8B5B80`) first bytes are checked before anything is written |
| `pl033rw.dll` | `0x43CE65` | 5 | J2 (081): the same handler's call of the owner's on-guard `0x4B0750` (a guarded hit) → `call` its own thunk: `j_note(owner, the minion, 1)` (`+0x708` := 1, `+0x706` := 0), then `0x4B0750`, back to `0x43CE6A` |
| `pl033rw.dll` | `0x18E51D0` | 8 | W2 (077): `.data`, Starrk's behaviour block slot `+0x180`, the `std::function` FighterUpdate (`0x4784C0`) calls every frame in form 2 (`[f+0x1578]`, with the fighter's own handle and `&dt`; the stock callable is a stub, `0x5222A0`, that returns false): its `_Func_impl` vtable pointer (`0x1465260`: `_Copy` / `_Move` `0x5298B0`, `_Do_call` `0x5222A0`, `_Target_type` `0x5298A0`, `_Delete_this` `0x98000`, `_Get` `0x98010`) → a vtable in the DLL with the same entries but `_Copy` / `_Move` and `_Do_call` (`w_do_call`: `0x5222A0` with every argument, then the wolf stock's per-frame call). Both stock vtables (this one and the form-0 entry's, which S2's copies) are checked entry by entry, and the stub's, the form-0 entry's, ApplyWolfDelta's (`0x505460`) and the handle copy's (`0x92790`) first bytes, before anything is written |
| `pl033rw.dll` | `0x43C00B` | 5 | N (095): in the minion set-up `0x43BE20` (this = the minion: its owner's chara id `+0xC00`, name `+0xC08`, owner's slot `+0xC20`, owner `+0xC28` already set), the call of `0x43D460` -- the summon hurtbox table, built in its own code by the owner's chara id (`0x1D` Mayuri, `0x20` Shinji's Hiyori, `0x2A` Nelliel's Pesche and Dondochakka, `0x46`; no row for Starrk's `0x21`) -- → `call` a 12-byte thunk from `host->alloc_near` (`mov rax, n_setup` / `jmp rax`): `n_setup` calls `0x43D460` with the minion, then gives Starrk's `minion01` / `minion02` / `minion03` the receiver the table gives Hiyori (made with the stock functions, see N below) on N's copy of its vtable (slot 71 → `n_can`); it returns to `0x43C010` as before. The table's, the receiver's making's (`0x43FA50`, `0x909B20`, `0x92790`, `0x95EA0`, `0x8B1310`, `0x43F0E0`, `0x97BC0`, `0x440330`) and the stock slot 71's (`0x0FD950`) first bytes, the holder's and its creator's vtables, TamEngine's receiver vtable (81 slots, slot 71) and the receive callback's / hit test's slot reads (`0x9083DF`, `0x90B03F`, `0x90B06E`) are checked before anything is written |
| `pl033rw.dll` | `0x1928EA` | 5 | O1 (161): in a menu's set-up `0x192670` (the MenuCharaLoad job's: its object at `[r15]`, the character `+0x280`, the costume row `+0x2A4`), the call of the minion entry `0x441740` (ret, the object `+0xB0`, the character, the minion's name by value, a fifth by value; it registers the minion's models for the loading and reads its object config through the loader `0x440A90`) → `call` a 12-byte thunk from `host->alloc_near` (`mov rax, o_entry` / `jmp rax`): `o_entry` reads the name, marks its thread with the set-up's answer -- blue when the object is Starrk's (33, the call's too) in his second costume (row 1) and the minion is `minion01`, else white --, calls `0x441740` with the five as they came and frees the mark; it returns to `0x1928EF` with the stock's `rax`. O off: the site keeps its stock call |
| `pl033rw.dll` | `0x194EBB` | 5 | O2 (161): in the menu's minion maker `0x194B50` (its minion an `OMenuMinionBase`; the set-up object in `r15` all through it), the call of the object build `0x4420C0` (the record -- the character `+0`, the name `+8` --, the scene; it builds the minion from its object config, through the loader again) → `call` a 15-byte thunk (`mov r8, r15` / `mov rax, o_make` / `jmp rax`: the build reads `rcx` and `rdx` only): `o_make` marks the thread the same way around the stock call. O off: the site keeps its stock call |
| `pl033rw.dll` | `0x440D06` | 5 | O3 (161): in the minion loader `0x440A90`, the call of the CRT's `fopen` `0x10C0774` (the regist's path `Script\ObjectConfig\` + the minion's `object_config`, `"rb"`) → `call` a 12-byte thunk (`mov rax, o_fopen` / `jmp rax`): `Script\ObjectConfig\pl033_minion01.csv` (either slash, any case) opens as `pl033_minion01_cos01.csv` when the thread's mark says blue (a menu's model) or, with no mark (a battle's load: any action scene), when the scene's global info (`[0x141CFBAB8]`) has a Starrk among its two players and every Starrk there in costume row 1; the stock path when that does not open; every other call goes straight to `fopen`. O off: the site keeps its stock call |
| `pl033rw.dll` | `0x6AE6E4` | 5 | O4 (183): in the battle's minion maker `0x6AE590` (its request in `r13` all through it: the scene `+0`, the summon's copy `+0x40`, whose first int is the summoner's slot into the scene's actors `[scene + 0x3B0]`, 0x48 bytes each, the actor at `+0x20`), the call of the object build `0x4420C0` (the record's copy -- the character `+0`, the name `+8`, the match's files `+0x20` --, the model set; it reads the csv again and looks each row's model up by its path among the match's files, `0x15CA90`) → `call` a 15-byte thunk (`mov r8, r13` / `mov rax, o_summon` / `jmp rax`): for Starrk's `minion01`, `o_summon` reads the summoner (the actor in his slot a Starrk, `+0xC00` 33, in that slot, `+0xC20`) and his costume row (the battle info's, `+0x3C + 0x50p`) and runs the stock call with this thread as the summon's and his answer, which O3 reads; otherwise the stock call alone. O or O4 off: the site keeps its stock call |
| `pl033rw.dll` | `0x1F81C1` | 5 | P (185): in the banner preload `0x1F8040` (its loop over both sides' `pl0NN_pic0` .. `2`), the request of each pic `0x899560` (the loader, a copy of the name and `""` by value: it destroys them) → `call` a 12-byte thunk (`mov rax, p_req_call` / `jmp rax`): the stock request, then -- when the name was `pl033_pic0` and a side's character is Starrk -- `pl043_pic0` requested in the same loader as the stock requests a pic (named by `0x1F7E30`, the registry `0x893D40` asked with the checker the preload made, `0x141CFBD10`). P or 185's checks off: the site keeps its stock call |
| `pl033rw.dll` | `0x6A5181` | 5 | P (185): SetupDynamic's call of the HUD's UI load `0x1F86D0` (the `Action` layout; its last calls the banner fetch `0x1F8220` -- the loaded pics into both sides' slots -- and `0x21DC20`, which leaves them alone) → `call` a 12-byte thunk (`mov rax, p_load_call` / `jmp rax`): the stock UI load, then (185's checks passed) for a Starrk side the fetch again as it was (his three: do the slots hold them?) and with that side's id 43 (`pl043_pic0` into its `+0x918`), the ids and both sides' slots put back; where the slots held his, his written (Base's the secret story's banner, Gun Form's his pic0, Reawakening's his pic1) and kept as P's, Base's banner applied again (`0x1ED8F0`, state 0) when his block already shows it. P off: the site keeps its stock call |
| `pl033rw.dll` | `0x54F469` | 5 | E1 (221; this site since 223): in the laser object's constructor `0x54E480` (OAttackLaserBulletObject; `rdi` the object), the call that sizes its hit shape, a box (`0x909FB0`: the collision component, x y z 1 -- z the length it grows to, `[+0xA50]+0x18C`) → `call` a 15-byte thunk (`mov r8, rdi` / `mov rax, e1_shape` / `jmp rax`): for a laser whose attacker (`+0x398`, its control block `+0x3B8`) is a live Starrk in `evo_sp_atk02` / `_f` / `_b`, `+0x18C` and the box's z = the beam's own length to its wall -- from its place along its front, both read from the sync struct's copy of its world matrix (`+0x5E8`) --, on the opponent, 4 m beyond them, halfway to them; since 233 also, for a laser of his Gun Signature (`evo_atk_ex04` / `_f` / `_l` / `_r`) wider than 0.7 -- a cero's beam (`laser_max_size` 1.0, the box's x and y, `+0x10C`); its hits are 0.45 -- that points down, its length to the ground (y 0); then the stock sizing. Every other laser keeps the data's. E1 off: the site keeps its stock call. 221's site, the constructor's call of the laser's set-up (`0x54E515`), is the game's again |
| `pl033rw.dll` | `0x1464098` | 8 | A4 (108): `.rdata`, OPlayableBase vtable (`0x1463F70`) +0x128 (slot 37), FighterUpdate `0x4784C0` (this in rcx, dt in xmm1: every fighter, every frame; reached only through the fighter vtables, no direct call) → `a4_update` in the DLL, which calls the entry's stock pointer with both arguments (so `pl022.dll`'s 7-byte hook at `0x4784C0` and `whiffrec.dll`'s call site at `0x4784FD` still run) and then, for a live Starrk, takes a frame off A4's summon / projectile window (lane `+0x1A68` bits 24..29); since 111, before that call, it puts a live Starrk's back step chain window in his six back steps' ComboStart defs (R1, below); since 124, after the stock update, a tick of a live Starrk's rival takes a frame off his R4 countdown (below); since 145, before and after the stock update, a live Starrk's Kikon block (X, below); since 146, after X's second tick, his weakened banner kept out of his HUD until the block (P, below). OMenuCharacterBase's (`0x1432A40`) is left alone |
| `pl033rw.dll` | `0x142C2A0` | 8 | A4 (108): the same in OOnlinePlayable's vtable (`0x142C178`) +0x128 |
| `pl033rw.dll` | `0x1464410` | 8 | V1 (130): `.rdata`, OPlayableBase vtable (`0x1463F70`) +0x4A0 (slot 148), the weapon-visibility evaluation `0x4AA2E0` (this, out: a byte per weapon slot, 12 -- the character's `WepVisible` row read against the form `+0x1094`, the unique-technique and reiatsu-action bits and the special-demo byte; reached only through the fighter vtables -- the update `0x4AA970` and `0x474270` ask it --, no direct call) → `v_eval` in the DLL, which calls `0x4AA2E0` with both arguments and then, for a live Starrk in form 2 with a wolf (the stock, lane `+0x1A38`, at least 1: Wolf Form), sets weapon 3's answer (`pl033_wep03`, his swords) to 0 -- since 134 not while he is in one of his sword moves (the act his clock runs in, or his action, starts `rev_sp_step_atk`, `rev_atk_lo03_d01` / `_u01`, `rev_syunpo_out_just` / `_to_ct`, `rev_sp_overatk01` or `rev_sp_break01_`). OMenuCharacterBase's (`0x1432DB8`) is left alone. `0x4AA2E0`'s and `0x4AA970`'s first bytes are checked before anything is written |
| `pl033rw.dll` | `0x142C618` | 8 | V1 (130): the same in OOnlinePlayable's vtable (`0x142C178`) +0x4A0 |
| `pl033rw.dll` | `0x14AD100` | 8 | G1 (139): `.rdata`, CBufferTmd2Instance's vtable (`0x14AD0B0`, RTTI) +0x50 (slot 10), the model instance's matrix update `0xA04DB0` (this: from the local pose -- `+0x78`, else `+0x68`, a 64-byte matrix an entry, `+0x70` a joint's entry -- the joints' world matrices `+0x60`, row-major with the translation in the 4th column, a joint's = its parent's x its local, and their skinning palette; a model component's game instance, `CModel +0x2B0`, is a CTmd2Instance, its render copy at `+0x390` a CBufferTmd2Instance; called by `CModel`'s update `0x8D7090` once or twice a frame) → `g_update` in the DLL, which calls `0xA04DB0` and then, only for Starrk's game instance as W2 last saw it (its model data still that one), draws his fingers (G). `0xA04DB0`'s and the setter `0xA054E0`'s first bytes and both classes' `+0xB8` are checked (G off, logged, when they are not as expected; the slots still lead to the game's update) |
| `pl033rw.dll` | `0x14BB108` | 8 | G1 (139): the same in CTmd2Instance's vtable (`0x14BB0B8`) +0x50 (fxTmd2Instance's, `0x14B7300`, the effects', is left alone) |
| `pl033rw.dll` | `0x1E4ED0` | 5 | Z (220): in the SP menu rows' text lambda `0x1E4D70` (the `_Do_call` of its vtable `0x143B7A8` is `0x1FE090`; its capture, in `r14`, points at the pointer to the HUD's side block), the SP1 row's append of its move's name `0x90080` (text, characters, count) → `call` a 15-byte thunk (`mov r9, r14` / `mov rax, z_append` / `jmp rax`): since 230 his SP1's name by his form (220: `Camarada` in form 2 with a wolf) when the block is one of ActionUICtrl's two, shows character 33 and its fighter is a live Starrk; else the game's characters; the stock append either way. The name's own call `0x1E4E8A` and the SP2 row's `0x1E4F0A` are `pl022.dll`'s (`CLAIMS_rows.md`): not touched, not read. Z off: the site keeps its stock call |
| `pl033rw.dll` | `0x1E4F50` | 5 | Z2 (230): in the same lambda, the SP2 row's append of its move's name `0x90080` (its branch of kind 9 from `0x1E4EE0`; `r14` still the capture) → `call` a 15-byte thunk (`mov r9, r14` / `mov rax, z_append2` / `jmp rax`): his SP2's name by his form when the block is one of ActionUICtrl's two, shows character 33 and its fighter is a live Starrk (after the Kikon block `Lilinette... I Can Still Fight.`); else the game's characters; the stock append either way. The SP2 row's name call `0x1E4F0A` is `pl022.dll`'s planned claim (`CLAIMS_rows.md`): not touched, not read. Z2 off (Z off, or its three ranges not the game's): the site keeps its stock call |
| `pl033rw.dll` | `0x6B2FD7` | 5 | X2 (291): in the battle flow's win step (`0x6B0910`), its one call of the victory's name `0x4B52B0` (the winner `[r15+0xB90]`, the name's place `[rbp+0x598]`: `ct_win_y`, a special name for two other fighters, or `ct_win01` when the demo registry has none -- CanAct `0x4A2D50` asks it for `pl033_` + the form's prefix + the name), which `0x477DB0` then plays (CanAct, then DoAct `0x4A2AE0`: `DEMOPLAY_`) → `call` a 12-byte thunk (`mov rax, x2_name` / `jmp rax`): the stock name; for a live Starrk in form 2 whose X lane is done (the Kikon block happened) and whose stock name is `ct_win_y`, `ct_win_x_y` when CanAct has it -- `Demo/pl033_rev_ct_win_x_y`: his Reawakening victory without the wolf, with his "Lilinette..." --, the stock's string destroyed and made again (`0x8BE40`, `0x8DFE0`). X2 off (its ranges not the game's): the site keeps its stock call |
| `pl033rw.dll` | `0x1EE350` | 7 | Z3 (317; 315 took the function's four calls, `0x479019`, `0x6F93BD`, `0x6FA3F0`, `0x6FA93D`): the battle HUD's SP availability itself (rcx the side block, ActionUICtrl's `+0x218 + 0x1440 x side`; xmm1 the gauge; xmm2 its max), which sets both rows' flags to 2 (grey: `+0x1408` the SP2 row's, `+0x140C` the SP1 row's) and lights each (1) from the first node NAMED `sp_atk01` / `sp_atk02` in the fighter's first combo table whose `reiryoku_cost` x a rate the gauge covers. Its first two instructions (`mov rax, rsp` / `mov [rax+0x18], rbx`) → `jmp` to the Z3 thunk (`mov rax, z3_avail` / `jmp rax`) + 2 NOPs; the two run from a trampoline that jumps on to `0x1EE357`: the stock function `z3_avail` calls, then for a side block showing a live Starrk (`z_starrk`) whose SP1 row is grey and SP2 row lit, SP1 lit and SP2 grey. Every caller passes through it. Z3 off (Z off, or its ranges not the game's): the site keeps its stock bytes |
| `pl033rw.dll` | `0x47FAED` | 5 | R5 (335): in fighter slot 134 (`0x47F3F0`, a case of its jump table), a writer of the Reverse's colour `+0x12FC` (every frame outside a Reverse), its call of the colour `0x470DB0` (the fighter in rcx, his action's type `+0xFA0` in edx) → `call` a 12-byte R5 thunk (`mov rax, r5_write` / `jmp rax`): `r5_write` calls `0x470DB0` (through `yellowrev.dll`'s hook on its entry when it is there) and returns its answer, or white for a live Starrk out of his attacks after a run, a step or a dash (R5's section). R5 off: the site keeps its stock call |
| `pl033rw.dll` | `0x481C95` | 5 | R5 (335): the other writer, in fighter slot 138 (`0x481AB0`; not on type 0x19, a Reverse) → the same, a thunk to `r5_write` |
| `pl033rw.dll` | `0x470622` | 5 | R5 (335): the Reverse gate `0x4705E0`'s call of the colour (it refuses a Reverse while that colour is locked, `+0x1168 + colour x 4`) → a thunk to `r5_gate`, which reads R5's mark and never moves it |
| `pl033rw.dll` | `0x4A01D7` | 16 | C2 (335; 336: moved here from `0x499F9A`, which was the block's chip-damage share, not the blockstun): in the hit reception `0x499C00`, its block path's writes of the victim's second lock and its stun timer from the record's `guard_fix_time` (`mov [r14+0x10F4], edi` / `movss [r14+0x10E0], xmm11`) → `jmp` to the 242-byte C2 thunk + 11 NOPs: the first, then `c2_stun(the victim r14, the record r13, xmm11)` into xmm11 (the registers the call may change saved around it), then the second, then `jmp` back to `0x4A01E7`. C2 off: the site keeps its stock bytes |

None overlaps `CLAIMS.md` or `BERG_CLAIMS.md` (P1–P8 checked against both at `c79875d`; F1–H1 against main at
`e5410d7` and this branch, K1 against main at `bf36b35`, W1 and D1 against main at `87a7470`, C1 against main at
`9838d3e`, with no claim mentioned within 0x40 bytes; main's `hrprobe_plugin.c` hooks the mover at `0x8F288A`, 0x246
bytes before D1; in the damage applier main claims `0x467B60` (`pl022.dll`, 5 bytes: its entry, ending 0x54 bytes
before C1) and `0x468049` (the master), and the V1.3 recipe `0x468AA5`), the shared `pl033.dll` (`0x14B812`..`0x14B83A`;
H1 is the jump-table byte that leads there, outside its range), `pl005.dll`'s `CheckUniqueCombo` entry (`0x4AC280`; W1
is in Starrk's own handler, which that entry reaches by tail-calling the stock function), `rapidreverse.dll`'s slot 81
(C1 is inside the applier, not on the slot: its thunk still jumps to `0x467B60`) or the CP recipe's exe bytes (all
twenty sites hold the stock bytes in the installed exe). A1 and A2 (059) were checked against main at `0d23367`:
nothing in `CLAIMS.md`, `BERG_CLAIMS.md`, `CLAIMS_rows.md` or the master's patch tables (v12, v12o, v13) within
0x80 bytes; in the resolver main's `stepcancel.dll` (a game mode) claims `0x4A60A5`, 0x116 bytes before A1, and
`evobuf.dll` redirects the resolver's call sites, not its body; in the hit resolution `strikeback.dll` claims
`0x53DE1A`, 0x4E2 bytes after A2; the stock bytes are in Clean_EXE and in the installed exe (28,286,024 B), and no
branch in the exe lands inside the replaced bytes.
A3 (065; 066) was checked against main at `0332d61` (066; `0d23367` for 065): nothing in `CLAIMS.md`,
`BERG_CLAIMS.md` or the master's patch tables within 0x80 bytes of any of its sites; in the hit resolution
`strikeback.dll` claims `0x53DE1A`, and A2 (`0x53D938`) lies after `0x53D793`; in the vtables
`rapidreverse.dll` claims slot 81 (`0x14641F8`, `0x142C400`), 0x108 bytes before ours; the stock bytes and
pointers are in Clean_EXE and in the installed exe (staged 2026-10-27 02:59; the launcher's exe recipe
changes nothing in `0x53D690`..`0x53EFD2` or in either vtable), and no branch in either exe lands inside
`0x53D793`'s six bytes.
A3's two action-start entries (067) were checked against main at `f72586b`: nothing in `CLAIMS.md` or
`BERG_CLAIMS.md` on them; `rapidreverse.dll`'s slot 81 (`0x14641F8`, `0x142C400`) ends 0x78 bytes before them (its
own 8-byte entries), and no plugin of main or of this branch writes the fighter's `+0x308`; both exes hold
`0x433790` in both entries, and no instruction calls `0x433790` directly.
M1 (070) was checked against main at `2db8ebf`: nothing in `CLAIMS.md` or `BERG_CLAIMS.md` in Starrk's behaviour
block (`0x18E5050`..`0x18E569F`), where this plugin's own S1 / S2 hold slots `+0x0C0` / `+0x140` (`0x18E5110`,
`0x18E5190`); both exes hold `0x14648F8` at `0x18E50D0`, the same vtable and the same first bytes of `0x529C10`,
`0x46C230` and `0x46C2E0` (the installed exe's V1.7 recipe jumps from `0x46C30E`, inside `0x46C2E0`, to Zangetsu's
fighting-spirit rule and back).
L (076) was checked against main at `a2fc4c4`: nothing in `CLAIMS.md`, `BERG_CLAIMS.md` or `CLAIMS_rows.md` in
OMinionBase's vtable (`0x145F630`..`0x145F8A7`), at `0x43D340` or at `0x907080`; no plugin of main writes a minion's
vtable (main's `studio_plugin.c` names `0x145F630` only to label objects; its `dinput8_proxy.c` reads Yhwach's own
`+0x1A54` in a diagnostic probe, and `demoskip_plugin.c` notes pl039's); both exes hold `0x43D340` at `0x145F878`, the
same `0x907080` (`mov rcx,[rcx+0x448] / mov rax,[rcx] / jmp [rax+0x240]`) at `0x145F850` and the same bytes there.
L2 and W1's 29 (079) were checked against main at `930dfb4`: nothing in `CLAIMS.md`, `BERG_CLAIMS.md` or
`CLAIMS_rows.md` in OMinionBase's or OMenuMinionBase's vtable, at `0x43CA00`, in Starrk's unique_combo handler
(`0x506F90`..`0x5072B3`, its jump table to `0x507310`) or at `"reiryoku_cost"` (`0x143AEE0`). Main's `CLAIMS.md` has
three call sites inside `0x434CD0` (OCharacterBase's update, which `0x43CA00` tail-jumps into: `pl017.dll` `0x434D87`,
`pl006.dll` `0x434EE4`, `pl007.dll` `0x434EF3`), none of them L2's: L2 changes only the vtable slot and runs before
`0x43CA00`. No plugin of main writes a minion's vtable (`studio_plugin.c` names `0x145F630` only to label objects).
Both exes hold `0x43CA00` at `0x145F758` and `0x14325B0` only (no direct call or jump to it), the same bytes there, the
same answer to 20 at `0x507097` and the same jump table.
J1 and J2 (081) were checked against main at `930dfb4`: nothing in `CLAIMS.md`, `BERG_CLAIMS.md` or `CLAIMS_rows.md`
within 0x80 bytes of `0x43D1B1` or `0x43CE65`, in the minion hit handler (`0x43CC80`..`0x43D33B`), at the owner's
on-hit / on-guard (`0x4B0430`..`0x4B0742`, `0x4B0750`..`0x4B07FE`) or at GetWorldPos (`0x8B5B80`..`0x8B5CFA`); main's
code names `0x8B5B80` only to call it (`dinput8_proxy.c`'s position snapshot, `hrprobe_plugin.c`, `pushprobe.c`,
`rsuprobe_plugin.c`) and never the handler or the two callees. Both exes hold the same bytes in all four functions; the
two calls are `E8` calls to `0x4B0430` / `0x4B0750`, and no branch, call or address in either exe lands inside their
last four bytes. The callees take three pointer arguments (neither reads xmm0..5 or r9 before writing it), so the
thunk keeps rcx / rdx / r8 / r9 only.
H's wolf row (078) adds no exe site: it calls the nodes' SetParentJoint (`0x8B6150`) besides the UI functions H already
used. Checked against main at `930dfb4` (2026-10-28 12:00 +0100: Yumichika's alt-kikon art, nothing about pl033 or
V1.7): no row of `CLAIMS.md`, `BERG_CLAIMS.md` or `CLAIMS_rows.md` within 0x80 of `0x8B6150`, the Pl33 controller
(`0x213940`..`0x214654`), the unique UI base, its name mapper and FindNode (`0x205540`..`0x206B34`), the screen's
lookup and node list (`0x2373B0`, `0x2382B0`), IsAnim / AnimDone / PlayAnim / SetFlag, the anim script parser
(`0x3397D0`), the screen loader (`0x21DA20`) or `0x14BB40`; the V1.3 recipe's row for three HUD node vtables (`+0x148`,
Render; CUiBase's among them) is not a slot H uses, and both exes hold the stock entry there. Both exes hold the same
bytes in all of these functions and in CUiBase's, Pl33's and Gauge's vtables.
H's burn (144) adds none either: it calls FindObject (`0x222510`), checked at the start with H's other functions by its
first 24 bytes and the 48 bytes of its walk at `+0x74` (`[[[node+0x2B0]+0x18]+0x8]`, the objects' count at `+0x410` --
the count the node's colour table is made with at `0x22226D` -- and their records at `+0x60`, 0x2C bytes each, the hash
at `+0x24`). Checked against main at `c5675c6` (2026-11-06 04:48 +0100): no row of `CLAIMS.md`, `BERG_CLAIMS.md` or
`CLAIMS_rows.md` patches within 0x80 of it; the master's `rapidreverse.dll` row (`0x1EC36E`) calls it the same way for
its Reverse bar's fill meshes (`[elem+0x19B0]+idx*32+0x10..0x18`, other nodes). Both exes hold the same bytes over its
0xAB.
X (145) adds no site: it runs in `a4_update` (A4's two entries) and in W2's call; it calls the fighters' own `+0x290`,
`+0x378` and `+0x400` (read from their vtables and called only while they hold the stock `0x430BA0` / `0x4358C0` /
`0x477D30`) and Heal (`0x4AFB70`). Checked against main at `a6720d2` (2026-11-06 08:42 +0100): no row of `CLAIMS.md`,
`BERG_CLAIMS.md` or `CLAIMS_rows.md` patches within 0x80 of the seven functions it checks or at the two vtables'
`+0x290` / `+0x378` / `+0x400` (near them: slot 81 at `+0x288`, the damage applier, is `rapidreverse.dll`'s,
`dcbossrush.dll`'s and `tag2v2.dll`'s rows; slot 109 at `+0x368`, the status update, `dcbossrush.dll`'s);
`rapidreverse.dll` (to idle: command 0, an empty name, as X), `pl017.dll` (Soi Fon's `atk_ex02_1`) and the training
plugins call slot 128 (`0x477D30`); `evobuf.dll`, `pl006.dll` and `pl007.dll` call `0x4358C0` (the masks) after their
own Protect writes, as X does; `demoskip.dll` compares the finish test's bytes (it skips a Kikon online only when that
test says it ends the match) and `almighty.dll` patches one byte of Yhwach's trigger (`0x5170E8`), which X does not use.
Both exes hold the same bytes in all seven.
P (146) adds no site: it runs in `a4_update` (A4's entries) and in X's cost, and calls `0x1ED8F0` (only while its bytes
are the stock ones). Checked against main at `a6720d2` (2026-11-06 08:42 +0100): no row of `CLAIMS.md`, `BERG_CLAIMS.md`
or `CLAIMS_rows.md` patches within 0x80 of the byte ranges it checks (near them: `tag2v2.dll`'s calls to the picture
request `0x1F8040` at `0x1F8545` and to the fetch `0x1F8220` at `0x1F8A53`, and its row at the ActionUICtrl vtable's
slot 8, `0x143BAB8` -- P reads slot 9, `0x143BAC0`); `tag2v2.dll` calls `0x1ED8F0` after swapping a block's three
textures, as P does, and `rapidreverse.dll` and `replay_hooks.c` read the same blocks (`0x1CDE748` + `0x218` + side x
`0x1440`). Both exes hold the same bytes in all seven ranges.
P's two sites (185) were checked against main at `82de53b` (2026-11-08 06:56 +0100): no claim row in `CLAIMS.md`,
`BERG_CLAIMS.md`, their `.bak` copies or `CLAIMS_rows.md` within 0x80 bytes of `0x1F81C1` or `0x6A5181` or in 185's
ranges, and none of main's sources names the two sites. The only claim near a range is `tag2v2.dll`'s call of the fetch
(`0x1F8A53`: P reads the UI load's lines on either side of it, not the call); that one and its call of the preload
(`0x1F8545`) are left to it. With tag2v2 the preload and the fetch may run more than once: P requests per `pl033_pic0`
request and fetches again after the whole UI load; on a tag it swaps a side's three slots with the partner's and back,
so Starrk's come back as P put them and a Starrk partner's come in in the game's order, which P takes as his
(`p_fresh`); with a partner in front at a UI load, the slots hold the partner's three, and P writes nothing there.
Main's `Files/Matchmaking/Plugins` and V1.7's DataChakka plugins: no 4- or 8-byte value at the two sites or the 64 bytes
before them; at 185's ranges only calls (the string functions', the preload's and the fetch's starts), tag2v2's own
site, other plugins' reads of the string functions' first bytes and values that are not the exe's addresses. Both exes
hold the same bytes there.
W2 and S2's new vtable (077) were checked against main at `9fe13c9`: nothing in `CLAIMS.md`, `BERG_CLAIMS.md` or
`CLAIMS_rows.md` in Starrk's behaviour block (`0x18E5050`..`0x18E569F`, where M1, S1 and S2 hold slots `+0x080`,
`+0x0C0` and `+0x140`) or at the functions W calls or wraps (`0x5222A0`, `0x529E60`, `0x505460`, `0x92790`, and
ApplyWolfDelta's callees `0x505170` and `0x21EC00`), and no plugin of main names them; of the lanes, main's code reads
other characters' own `+0x1A34` (Aizen's flames, Yhwach's mirror) and `+0x1A54` (Yhwach's), and `pl005_gauge.c` /
`pl022_plugin` their own, never Starrk's. Both exes hold the stock vtables at both slots and the same bytes in both
vtables and in those six functions.
W1's new answers and S (073) add no exe site: the same 10 bytes at `0x506FCF` jump to a bigger stub (131 bytes) in
the plugin's own block, and S runs inside M1's and C1's calls. Checked against main at `a99a185` (2026-10-27 17:1x:
its new claims are the V1.3 recipe's, Yumichika's, nowhere near the 30 sites).
N (095) was checked against main at `65c2af2` (2026-10-30 01:13 +0100, unchanged since 094): nothing in `CLAIMS.md`,
`BERG_CLAIMS.md` or `CLAIMS_rows.md` within 0x80 bytes of `0x43C00B`, in the minion set-up (`0x43BE20`.. `0x43C203`), in
the table (`0x43D460`..`0x43EBF3`) or at any function N calls; main's code names `0x8B1310` only in a comment
(`studio_plugin.c`'s call chain) and none of the others. Both exes hold the same bytes at the site (`E8 50 14 00 00`),
in every checked function and vtable (Clean_EXE and the installed exe, 28,286,024 B, compared address by address);
`0x43D460`'s only caller is this call.
A4's two FighterUpdate entries (108) were checked against main at `1e20ee2`: nothing in `CLAIMS.md`, `BERG_CLAIMS.md` or
`CLAIMS_rows.md` on them or within 0x80 bytes (in the same vtables `rapidreverse.dll` claims slot 81, `0x14641F8` /
`0x142C400`, 0x160 bytes after them); in FighterUpdate itself `pl022.dll` claims its first 7 bytes (`0x4784C0`) and
`whiffrec.dll` its call of UpdateInput (`0x4784FD`) -- code inside the function, which `a4_update` calls through the
stock pointer, so both still run -- and no source of main names either entry. Both exes (Clean_EXE and the installed
one, 28,286,024 B) hold `0x4784C0` in both entries and in OMenuCharacterBase's, the only three.
R1 (111) adds no site: it runs in `a4_update` (A4's two entries) and `a3_decide`. What it writes is action data, not exe
bytes: the ComboStart defs of Starrk's six back steps in his own tadj table (one per fighter), and the status block's
CPU copy of the window. Checked against main at `1e20ee2`: `whiffrec.dll` writes ComboStart / CancelTiming defs of its
listed moves only (one rule: character 19's `evo_atk_da01`), `stepcancel.dll` reads the tadj files on disk and writes
nothing, and no other source of main writes a def or names the table (`+0x7B8`, `+0x418`).
R4 (124) adds no site either: it runs in `a3_check`, `a3_decide` and `a4_update` and writes only Starrk's lanes.
126's appearing puff and leaving fade add no site: they run in L2's per-frame update with K (125's take-over, withdrawn
by 126, added none). 128's Q adds none either: it runs in L2's per-frame update (Starrk's `minion04`) and in J1 / J2's
`j_note`.
V1 (130) was checked against main at `d8c9283` (2026-11-04 22:23 +0000): nothing in `CLAIMS.md`, `BERG_CLAIMS.md` or
`CLAIMS_rows.md` on its two entries, within 0x80 bytes of them, at `0x4AA2E0` or at `0x4AA970` (the nearest, in
OPlayableBase's vtable, `dcbossrush.dll`'s slot 109 at `0x14642D8`, 0x138 bytes before; this plugin's own A3 entries
`0x1464300` / `0x142C508` are 0x110 bytes before); main's code names `0x4AA970` only in a comment (`studio_plugin.c`:
SpTransformChange's end, `0x473010`, calls the fighter's `+0x4A8`, "weapon visibility") and no source writes either
slot. Both exes (Clean_EXE and the installed one, 28,286,024 B) hold `0x4AA2E0` at `+0x4A0` of the two fighter vtables
and of OMenuCharacterBase's (the menu model's; the only three pointers to it) and `0x4AA970` at `+0x4A8` of the two
fighter vtables (OMenuCharacterBase's holds its own, `0x190520`, which may jump to it), and the same bytes in both
functions.
G1 (139) was checked against main at `d8c9283`: no claim in `CLAIMS.md`, `BERG_CLAIMS.md`, the `.bak` copies or
`BalanceLeadTools/senkei_domain/launch/CLAIMS_rows.md` within 0x80 bytes of its two entries, of the two vtables, of
`0xA04DB0` or of `0xA054E0`; main's code names the model component and its instance only in `studio_plugin.c`'s notes
(CModel's vtable `0x14AD1D0`; `8D710A mov rcx,[rsi+0x2B0]` / `call [rax+0x50]`, this update; `+0x2B0` a raw pointer
CModel's rebind swaps), and no source writes either slot. Both exes (Clean_EXE and the installed one) hold `0xA04DB0` at
`+0x50` and `0xA054E0` at `+0xB8` of all three instance classes' vtables (CBufferTmd2Instance, CTmd2Instance,
fxTmd2Instance) and the same first bytes in both functions.
O (161) was checked against main at `2b045ad` (2026-11-07 06:45 +0100): nothing in `CLAIMS.md`, `BERG_CLAIMS.md`, their
`.bak` copies or `CLAIMS_rows.md` within 0x80 bytes of its three sites or of any range it checks or reads (`0x441740`,
`0x4420C0`, `0x440A90`, `0x10C0774`, the set-up `0x192670`, the maker `0x194B50`, the model set `0x195360`, the regist's
builder `0x8441A0`, the fighter loader `0x6A2DA0`'s reads, `0x4C7CA0`, the pointer at `0x1CFBAB8`). Main's sources name
only the scene's global info: `dinput8_proxy.c` (`SceneGlobalInfo`: the intro skip, the room result, the boot
transition) and `cpuai_plugin.c` read `[0x141CFBAB8]`'s other fields; none writes its players' character or costume, and
none names O's other addresses (`layers.py` and `content_pool.py` only say the game loads `Script\ObjectConfig\` csv
files). Clean_EXE and the installed exe (28,286,024 B) hold the same bytes at the three sites and in all nineteen ranges
O checks. The battle's own minion loads -- the LoadMinion job's call of `0x441740` (`0x6A38C7`), the minion maker's
calls of the record load `0x441C50` (`0x6AE33B`; the story events' `0x6AF6B3`) and of `0x4420C0` (`0x6AE6E4`) -- are not
hooked: O3 decides them by the scene's global info (since 183 O4 hooks the last, the summon's build).
O4 (183) was checked against main at `82de53b` (2026-11-08 06:56 +0100): nothing in `CLAIMS.md`, `BERG_CLAIMS.md`, their
`.bak` copies or `CLAIMS_rows.md` within 0x80 bytes of its site (`0x6AE6E4`) or of the seven ranges it checks
(`0x6AE5B7`, `0x6AE6D6`, `0x6AE6FC`, `0x6AE0DD`, `0x6AE233`, `0x6AE265`, `0x6DF070`), and none of main's sources names
them or the minion maker; V1.7's DataChakka plugins neither. Clean_EXE and the installed exe hold the same bytes there.
X's call of `0x467AC0` (162) was checked against main at `2b045ad` (2026-11-07 06:45 +0100, still its head at 19:47
EST): no claim in `CLAIMS.md`, `BERG_CLAIMS.md`, their `.bak` copies or `CLAIMS_rows.md` overlaps `0x467AC0..0x467B54`
(the whole function, which X checks). The nearest, `pl022.dll`'s 5 bytes at `0x467B60` (its hook on the entry of the
next function, the generic damage applier), starts 11 bytes past its end, so that hook leaves the bytes X checks as they
are. None of main's sources names `0x467AC0`; they name the functions around it: the resolver `0x4A5400` (X has sent him
through it since 145, by his `+0x400`; `evobuf.dll` redirects only the player's input's call of it, `0x4228B4`), and
`0x4A2D50` and `0x4A2AE0` (main's `CanAct` and `DoAct`: the set-up's lookup of an action's demo in the registry, and the
demo's post), which `pl005.dll` detours without claiming them -- the block's cinematic goes through them as every demo
of an action does; X calls neither. Clean_EXE, the installed exe and the test copy's hold the same 0x95 bytes at
`0x467AC0`.
O's 163 tolerance: V1.7's own `dcreborn.dll` (DataChakka's, a version plugin on the branch since `e738a43`; main's
ledgers do not list it) hooks `0x4C7CA0` (15 bytes, through its writer `0x2860`: the jump and a nop) and redirects the
call at `0x1953BD` (its table: the site, the stock callee `0x1B57C0`, its own); it names none of O's three sites. Its
`costumefile` rules would also swap a minion's object config by costume (V1.7's only rule: `pl019_minion00.csv` ->
`pl019_minion00_swim.csv`); none is pl033's, so O3 alone opens Lilynette's.
U1 and H (072) were checked against main at `07c8655`: nothing in `CLAIMS.md`, `BERG_CLAIMS.md` or `CLAIMS_rows.md`
within 0x80 bytes of `0x2142B0`, at `0x21EC00` or in `0x14BB40`'s Starrk case; the controller factory's entry
(`0x21EE30`) is the master's one shared detour, and main's code registers uiIds 5 (`pl005_gauge.c`) and 22
(`pl022_gauge.c`) on it, never 33 (the master's factory takes up to four uiIds). Both exes hold the same first bytes at `0x2142B0`, the same
Gauge and Pl33 vtables and the same first bytes of every function H calls; the setter's only callers are the three
direct calls to its entry, and no branch lands inside its first five bytes. `pl022.dll`'s `iconpath` guard
(`0x21E574`: Pl22's stance icon only on a Pl22 controller) answers the same problem for Byakuya's gauge.

### Starrk's dodge: the two sides take turns, and its slow lasts four times as long (A1, A2; changes 059, 060, 099)

The owner, 2026-10-26 22:09: the dodge should play Yoruichi's side steps, "pl007 2_evo_move_r for the second dodge or
back step, and then continue the pattern of alternation for both successful dodges and subsequent back steps", and
"the slow motion effect increased to be twice as long".

The owner, 23:39 (change 060): "Every dodge and back step should alternate the direction, so left then right then left
then right, but should go the same distance back and be the same in properties ... Gun form and Reawakening should
have the same dodge/back step as base. The "slow" effect being doubled should only apply to Starrk's back step
successful dodge, not to the opponent's side step and back steps."

The owner, 2026-11-01 19:20 (change 099, point 5 of his thirteen): "5. Change back step animation to move leg position
to the left and to the right, so that they move with Starrk. Increase screen slow effect, maybe 2x its current amount.
Add more recovery frames. Remove backwards travel distance on subsequent dodges in multi-hit attacks. (All forms)" A2's
x 2 is x 4 since (the slow after each avoid doubles; while a swing still overlaps him each frame's avoid restarts it, as
before); the later dodges' travel is A4 (below); the recovery is data (the six back steps' combo, step-cancel and cancel
windows and their RotateSpeed 10 frames later: 30..38 / 60, 30..60, 60); the legs are the next change.

Steps are not in the combo graph. The action resolver `0x1404A5400` names a step from its direction (0 / 1 / other
`step_f`, 2 `step_r`, 3 `step_b`, 4 `step_l`; `0x4A6116`..`0x4A6312`) and looks it up as `<form prefix><name>_act`,
then `<name>_act` (`0x140434840` → `0x1408E3AD0`). The data (060) gives every form a left back step (`step_b`,
`evo_step_b`, `rev_step_b`: Yoruichi's left side step, travelling straight back) and a right one (`…step_b2`, the
same frame data on her right side step), and each of the six actions writes Starrk's lane `+0x1A64` at its frame 0
(AddUniqueVal `unique_type_idx` 10, `is_val_set` 1: the handler `0x1403B2A00` writes `+0x1A40` + 4 × (idx − 1)):
1.0 after a left one, 0.0 after a right one. The lane is game state: the fighter's set-up `0x140460840` zeroes it
with the other lanes (`0x460A6A`), no other code reads or writes fighter `+0x1A64`, and it is inside the desync
check's `+0x1A10..+0x1A6F`. A1 swaps the literal the resolver copies for direction 3: for a live Starrk (any form)
whose lane is ≥ 0.5 it is `step_b2`, otherwise `step_b`. So every back step takes the other side, pauses or not,
from a left one at the start of a match. A1 only reads the lane (the action that starts writes it), so both of a
resolve's loads get the same answer and a resolve that starts nothing changes nothing. In 059 A1 read the current
action instead (`step_b` → `step_b2`: only dodges chained out of a dodge alternated, Base only).

An action's `_act` / `_snd` / `_eff` blocks are layers. The play function `0x1408DF2A0` finds an action's main
block by the hash of its name (a record's `+0x30` hashes the action, `+0x34` the category, a backslash and the
action; the record builder `0x14095BBF0`), and its gatherer (`CAppActManager` slot `+0x250` = `0x14053A410`) adds
the layers that `0x140538E00` files under the name without the suffix. With no main block the motion plays alone,
without a single component. `plcom.tadjpkg` has the main blocks for `step_b`, `evo_step_b` and `rev_step_b`, not
for the `step_b2` ones, so in 059 and 060 the right side step played bare: no rate (2.2 m), no lane write (every
later back step stayed right), no cancel before `ntrl_in`. Since 061 `pl033.tadjpkg` has `step_b2`, `evo_step_b2`
and `rev_step_b2` main blocks, copies of plcom's three `step_b` ones.

When a step avoids an attack, the hit resolution calls the step slow `0x140543C80`, which slows both fighters:
CommonParam `dmg_step_slow_speed` / `_time` (0.25 / 1) at once, `atk_step_slow_speed` / `_time` (0.25 / 2) through a
callback (`0x1405442C0`) after `atk_step_slow_delay` (0). The two times are floats the CommonParam loader `0x14045B530`
writes and only those two functions read. A2 sets them before every step slow: CommonParam's values (taken at the
first avoid, and again whenever the loader has written them since) × 4 (since 099; × 2 from 059 to 098) when the
defender is Starrk's back step in any
form (a step, type `+0xFA0` = 3, named `step_b` / `step_b2` with or without `evo_` / `rev_` in the game's short string
at `+0x1370`), × 1 for every other avoid (the opponent's steps, Starrk's side steps). The callback reads the time when it fires, and the next avoid sets them again, so each avoid gets
its own defender's rule. Both hooks read only game state that both machines share.

### Starrk's dodge takes one hit (A3; changes 065, 066, 067, 068)

The owner, 2026-10-27 01:06: "it does need a rule to stop the i-frames upon successful dodge and make it immediately
cancellable into the second dodge for a multi-hit. Currently, the dodge will dodge the first 2 hits and sometimes the
full 3 hits of awakened Ichigo's heavy attack. It should slow mo the first hit, then he should be vulnerable to attack
but able to dodge again immediately so he has to time all 3 dodges for the 3 hit attack. This rule should apply to all
multi-hits." His 02:36 test of 065: "The slow motion effect seems to be absent now ... a weird effect when being hit by
the third hit of ichigo's heavy ... fix the bug and add the slow motion effect back to the dodge and all subsequent
dodges on multi-hits". His 03:09 test of 066: "The slow is back, but it looks like I was hit on the second hit of the
second to last dodge interaction of Ichigo's heavy. It still allowed me to dodge the third hit, which shouldn't happen.
If Starrk is hit, he should flinch as if he normally would and be in hitstun." His 03:45 test of 067: "The problem
of dodging one time to dodge the whole heavy is back. So one dodge effectively dodged 3 hits. I think if we take away
Starrk's invincibility after he successfully dodges an active hitbox, then that should fix it. The only way to refresh
the invincibility after the first dodge is to dodge again."

**How the game decides a dodge.** Every hit asks the defender's protect check, the fighter vtable's `+0x390`
(`0x4A2EE0`, ending in `0x140436430`, which tests the hit record's flags against the mask `+0x5B8` + 4 × list;
covered = 0), and it asks it from both sides of the hit:

- the receiver's hit handler `0x14053D690` (`CAppCollisionAttackRecv` slot `+0x250`): list 1 at `0x53D793` (covered →
  the avoid path: OnAvoid `0x4A28F0`, then the step slow when the defender is in a step, out at `0x53D93E`) and list 0
  at `0x53DC51` (covered → the protected path `0x53E928`);
- the attacker's `CAppCollisionAttackSend` slot `+0x238` `0x549950`: lists 1 and 2 (`0x54A0D9`, `0x54A0FA`); covered on
  either, it leaves the hit uncounted (`+0x750` = 0), so the same hit comes again on the next frame;
- the Strike Back level `0x4B11C0` (list 0), and a few others.

A Protect component pushes its type onto list 0 and onto its react's list (SetProtect `+0x298` `0x430BC0`: the
vector at `[f+0x560]` + 0x2A0 + 0x18 × list), and its end erases the first equal entry (RemoveProtect `+0x2A0`
`0x430C10`); the masks are `[f+0x560]` + 0x290 + 4 × list OR the list, recomputed by `+0x378` (`0x4358C0`). The back
step's protects: 完全無敵 (0xFFFFFFFF) 1–20, 崩しに無敵 (2) and リバースに無敵 (32) 0–33, all ヒット判定なし (lists 0
and 1). An avoided hit is never counted, so it comes again on every frame its hitbox overlaps him, and the avoid path
runs again each time, restarting the step slow: one avoid slows the rival for 8 frames (CommonParam's times × 4, since
099; 4 frames, × 2, from 059 to 098), and 064's long slow is that chain, frame after frame, through each swing.

**What went wrong in 065.** 065 answered only the receiver's two calls: it skipped the dodged hit's later frames (so
the slow stopped after 4 frames) and told the receiver a later hit was not covered while the attacker's side still saw
the back step's 完全無敵. That hit was never counted and landed again on every frame (the owner's 02:34 session:
17 frames of it, Ichigo's clock at 0.02 a frame).

**What went wrong in 066.** The step cancel is one byte, fighter `+0x1274`: a StepCancelTiming opens it in its begin
(`0x3B5660`) and closes it in its end (`0x3B5960`), its only two writers, and while it is set the input stage allows a
step (it adds the step category at `0x428244`; `0x1467EB` reads it too). The dodge's opening has no end, so 066 left
it open into the next action. In the owner's 03:07:19 session hit 2 landed on the very first frame of a new back step (before
its 完全無敵, which starts on frame 1), and the open step cancel let him step straight out of the flinch and dodge hit 3.

**What went wrong in 067.** One back step dodged all three hits again. In the owner's 03:39–03:40 session the back
step that dodged hit 1 still avoided hit 2 (no line for it, the slow running on), and hit 3 landed only on its last
frames, once that back step's own 完全無敵 had run out: the masks without one 完全無敵 entry still covered the later
hits. Why is not known yet; the `A3 diag` line (below) will show what covered them.

**What A3 does since 066 (3: since 068; 4: since 067).**

1. **The dodge** (`0x53D793`, recording only): his back step (type `+0xFA0` = 3; `step_b` / `step_b2` with or without
   `evo_` / `rev_`), covered on list 1, not dodged before and not inside a recorded dodge: the lanes get his and the
   rival's action serials (`+0x918`) and the rival clock until which the dodged swing passes through — a one-hit
   component's window end + 1.5 (its hits came up to the end + 1.0 in the logs), the dodge + hit_wait for one that hits
   again (its next hit is a new hit), the dodge + 4 when the source cannot be read or its window is already over — and
   the step cancel opens (fighter `+0x1274` = 1, as StepCancelTiming's begin `0x3B5660` writes it; the input stage
   tests it at `0x428244`). The avoid path then runs as before: OnAvoid and the step slow (× 4 since 099, A2).
   Since 099 it also notes, for A4, whether the dodged hit came from the move the rival is in (below).
2. **The dodged swing passes through** (`a3_check`, both fighter vtables' `+0x390`): while the rival is still in the
   action of the dodge and its clock is short of that end, the check answers covered on every list for every caller.
   So the receiver avoids the swing on every frame of it (the slow plays through it, as in 064) and the attacker never
   counts it, whatever Starrk is doing (the next back step included).
3. **Then the back step is open:** after that, while his action is the back step that dodged (his serial is the
   lane's), the check answers "not covered" on every list for every caller: that back step has no invincibility left
   against hits. The next hit lands once and the attacker counts it, unless a new back step dodges it, which is the
   only way to get invincibility back. 066–067 ran the check on masks without one 完全無敵 entry inside 1–20 instead.
   When the stock check would have covered such a hit on list 1, the plugin logs what covered it (`A3 diag`, at most
   6 lines a session). Throws are tested on the masks at `0x4972A9` and still miss during 崩しに無敵 (0–33).
4. **The step cancel closes with the back step** (`a3_acted`, both fighter vtables' `+0x308`, the action-start notice
   `0x433790` that adds 1 to the action serial `+0x918` at every action start): when the action that ends is the back
   step that dodged (his serial before the notice is the lane's), the step cancel is closed after the stock notice,
   whatever comes next — a new step, or a hit's flinch, which is then a normal hitstun with no step out of it. A new
   back step gets the step cancel again only by dodging. No Starrk action has a StepCancelTiming before its frame 20
   (the back steps' is 30–60 since 099, 20–50 before), so closing it as an action starts takes nothing from the new
   one. Since 099 the same notice marks his new action for A4 (below).

Everyone else, and Starrk without a recorded dodge, gets the stock answer. The lanes are in Starrk's `+0x1A10..+0x1A6F`
(zeroed by the fighter's set-up at `0x460A6A`, inside the desync check's range; AddUniqueVal could reach `+0x1A60` /
`+0x1A68` with idx 9 / 11, but Starrk's data writes only idx 10, A1's `+0x1A64`, and `plcom.tadjpkg` has none):

| Lane | Holds |
|---|---|
| `+0x1A60` | his action serial at the dodge (low 16 bits) \| the rival's (low 16 bits) << 16; since 124, after a summon's or a projectile's dodge (R4, below), bits 16..27 the dodged hit's key, 28..29 a summon's serial (low 2 bits), 30..31 R4's contact countdown |
| `+0x1A68` | since 099 A4's (below): bit 31 the dodged hit came from the move the rival is in (`a3_decide`), bits 0..16 the mark (`a3_acted`); since 108 bit 17 the mark was the window's, bits 24..29 the summon / projectile window; since 111 bits 18..23 R1's: his back step's frame at the dodge, rounded, + 1 (below); since 124 bit 30 R4's: the last dodge's pass-through is R4's (below); until 098 the dodged component's uid, which nothing read |
| `+0x1A6C` | the rival clock until which the dodged swing passes through (0 = no dodge); since 124, after a summon's dodge, the end on the summon's clock; after a projectile's, 2^20 + the rival's frames since the dodge (R4, below) |

The three hooks read and write only game state that both machines share, and the plugin keeps nothing between calls
but its log line counts (since 099 also A4's last logged marks, for the log only).

### Starrk's later dodges of one move stay where they are (A4, with A3 and D1; changes 099, 108)

The owner, 2026-11-01 19:20 (point 5): "Remove backwards travel distance on subsequent dodges in multi-hit attacks. (All
forms)".

A later dodge is a back step that starts while the attacker is still in the move whose hit his last dodge took: A3's
lanes hold that dodge (`+0x1A6C` above 0) and the attacker's action serial at it (M's dodge chain `+0x1A18`'s high
half since 124, which `m_dodge` writes at every dodge; `+0x1A60`'s high half until then, R4's key since), that hit came
from the move the attacker was in, and the attacker's serial (`+0x918`, its low 16 bits) is still that one. The first
back step against a move travels as before; a later one keeps its invincibility, its slow, its timing and its cancels,
only its root motion is gone. One move is one action of the attacker, as for M's 1st / 2nd / 3rd hit of one attack: a
string of separate moves (light 1, light 2, ...) is a new move each time, and its first dodge travels; a back step in
the recovery of a move whose only hit he dodged is a later dodge too (the move is still playing).

- **The dodge's own-move bit** (`a4_dodged`, from `a3_decide` at each dodge it records, before A3 writes its lanes):
  lane `+0x1A68` bit 31 = 1 when the hit record's action (`+0x1EC`, as A3's line names it) is the one the rival's motion
  plays (`[[riv+0x448]+0x3B0]+0x60`, the act name D1 and J read; its copy at `+0x1370`, which A2 and A3 read for Starrk,
  still names the previous action on an action's first frame, so it is used only when the act name cannot be read), else
  0 -- a summon's hit (Hiyori's, Pesche's, Lilynette's) or a projectile's from a move the rival has left is no move the
  rival is still in, so a long idle after it does not hold his back steps; but such a hit while the rival is still in
  the move of the last dodge (the same rival serial, its bit set) keeps the bit. Both cases are logged (`A4 -- P1's
  dodge of P2's …: not the move P2 is in now …` / `… but he dodged that move's hit before …`). A summon's own multi-hit
  attack therefore never holds his back steps.
- **The mark** (`a4_mark`, from `a3_acted`: the action-start notice `0x433790` through both fighter vtables' `+0x308`,
  after the stock notice, so his serial is the new action's; a live Starrk only): bits 0..16 = `0x10000` | that serial
  when bit 31 is set, `+0x1A6C` is above 0 and the rival's serial is `+0x1A18`'s high half (`+0x1A60`'s until 124),
  else 0 (bit 31 kept; written
  only when it changes). Every action of his is marked or cleared as it starts; only a back step is held. An action that
  starts while Starrk's own code holds a copy of his lane block (077's note: it copies `+0x1A10..+0x1A6F` and writes it
  back whole) could lose its mark: that back step travels (fail-safe; M's reset has the same exposure).
- **The hold** (`a4_hold`, from D1's `d1_move`: the mover `0x8F24D0`, every model's root motion, every frame) for a live
  Starrk outside the Gun Form Signature: while his serial (low 16 bits) is the marked one and the action his motion
  plays (`[[f+0x448]+0x3B0]+0x60`, the std::string D1 reads; the motion live, `+0x430`) is a back step (`step_b` /
  `step_b2` with or without `evo_` / `rev_`), the frame's world x and z (xmm8 / xmm11 at `0x8F2AD0`) are 0. Each held
  back step's first frame is logged (the plugin keeps the last logged mark per player, for the log only).

`+0x1A68` is Starrk's lane (zeroed by the fighter's set-up at `0x460A6A`, inside the desync check's `+0x1A10..+0x1A6F`);
until 098 `a3_decide` wrote the dodged component's uid there and nothing read it (its line takes the uid from the hit
itself). A4 adds no site: A3's and D1's call it. It reads and writes only game state that both machines share (it keeps,
for its log only, the last mark it logged per player). The first build marked the back step in A1's resolve with the
serial + 1 and had no own-move bit; the independent review found that a resolve can still start nothing after A1 has run
(`0x46DB30` finding the name in the status block's list, the resolver leaving at `0x4A758E`), which moved the mark off a
held back step, and that a summon's or a projectile's dodge let a long idle hold every back step -- hence the notice and
bit 31; its second pass found `+0x1370`'s one-frame lag -- hence the act name. Known: when a held back step is cut short
(a hit, a side step), the next action's 3-frame blend still carries a little of its root motion (D1's note on the
blend).

**Change 108** (the owner, 2026-11-02 00:10, on 099: "Dodging a summon's hit and projectiles should follow the same rule
of consecutive dodging. First dodge vs summon has the backward distance, and then follows the same rule as any other
attack. Same for projectiles."): a summon's or a projectile's hits come from no move the rival is in, so the rule above
never held a back step against them. Now also:
- **The summon / projectile window** (lane `+0x1A68` bits 24..29): `a4_dodged` sets it to 45 at each dodge of a hit that
  is not from the move the rival is in -- its own-move test fails; also a summon's hit inside the move of the last
  dodge, which keeps bit 31 --, so each such dodge starts it again; the rival's own moves leave it as it is. `a4_update`
  (both fighter vtables' `+0x128`, FighterUpdate `0x4784C0`: each fighter's object tick; the stock update first) takes 1
  off it for a live Starrk on each tick that moves time (dt above 0).
- **The mark** also comes from the window: `a4_mark` marks the action that starts while it is above 0 (bit 17: marked by
  the window, for the hold's line; the own-move rule, when it holds too, marks without it). The first back step against
  a summon or a projectile travels (nothing was dodged when it started); one that starts within 45 frames of the last
  such dodge stays where it is, for its whole length (the window may run out while it plays).
- **The hold's line** for such a back step: `A4 -- P1's back step starts within 45 frames of his dodge of a summon's or
  a projectile's hit: it stays where it is (no backward travel).`
- `+0x1A68` holds: bits 0..16 the mark, 17 the mark was the window's, 24..29 the window, 31 the own-move bit (18..23 and
  30 free; since 111 bits 18..23 are R1's, since 124 bit 30 is R4's, below). A hit whose record's action cannot be read
  starts no window (it only clears bit 31, as in 099: `A4 -- P1's dodge of P2's hit: its record's action cannot be read
  -- his next back steps travel.`).
- The tick: the review found that the object tick `0x8BB590` runs FighterUpdate once a frame (n = 1) for an object
  without the fixed-step flag (`+0x238 & 4`) and n = floor(the accumulated scaled dt) times for one with it, and the
  demo tick `0x8FBC90` up to 4 times a frame, some with dt 0: a tick with dt at or below 0 (or NaN) does not count. The
  window is about 45 of his ticks, the same on both machines.

**Not in 108**, both taken out before any push: the successful dodge's recovery (the owner, 01:52) -- the first build
moved the status block's combo window (`[f+0xBB0]+0x6A4` / `+0x6A8`, which the action setup copies from the action's
first ComboStart at `0x3A08D9`), but only the CPU's route test (`0x125F90`) reads that copy (main's `whiffrec.dll` notes
the same from game tests): a player's chains open with the ComboStart component itself; and a summon's or a projectile's
pass-through on his own clock -- the independent review found it ended as soon as his back step did (a step cancel
straight into the next back step: the same swing landed on its frame 0, or was dodged again on its frame 1), and his
clock is not the swing's. The recovery needs the back step's own ComboStart moved, the pass-through the attacking
object's own clock (the hit's `+0x140` handle, the object the step slow slows); A3's pass-through for those hits is
107's.

### Starrk's back step: his attacks open a fixed time after the dodge (R1, with A3 and A4's update; change 111)

The owner, 2026-11-02 04:30, on 105 (point 2): "Back step is good invincibility wise, but its structure is flawed
currently. An early dodge that uses the last frames of invulnerability currently allows for bigger punishes than
intended. Also, a well timed dodge doesn't cancel early enough into an attack to allow the intended punishes (dodging a
light = punish with light, but not heavy. And dodging a heavy = punishing with heavy or light) the parenthesis should be
the intended goal."; on 108: "It just has the issue of dodging early yields greater punishes".

Every form's back step (`pl033.tadjpkg`'s six `_act` entries: `step_b`, `step_b2`, `evo_step_b`, `evo_step_b2`,
`rev_step_b`, `rev_step_b2`) chains into his attacks in its ComboStart 30..38 (AfterComboReset 1), wherever in its
i-frames (完全無敵 1..15) the dodge fell: a dodge on frame 15 left 15 frames to the window, one on frame 2 left 28. After a
dodge on his back step's frame d the window is d + 21 .. d + 29 instead (the same 8 frames), a fixed time after the
dodge itself.

- **21.** After the last avoid the attacker's slow (8 frames at a quarter speed, A2) outlasts his (4) by 3 of his
  frames; a chained move starts on the frame its window opens and a guard on the frame the cancel opens (main's
  `whiffrec.dll`, tested in game 2026-10-05: chained at the window's first frame, guarded at the cancel's). So his move
  lands before the attacker can guard when 21 + its first hit's frame is at most the attacker's frames from its hit to
  its cancel + 2. The cast (the installed packages, 76 light 1s and 83 heavy 1s of every form) has a median of 28 frames
  from a light's first hit to its cancel (quartiles 26 / 32) and 41 for a heavy (36 / 49): against the median light his
  light 1 (first hit 6 / 8 / 7, Base / Gun / Wolf) lands and his heavy 1 (10 / 22 / 15) does not; against the median
  heavy his heavy 1 lands too. Base's heavy 1 is only 4 frames after its light 1, so against lights that recover later
  than the median (29 frames or more) it lands too; no single delay separates the two for the whole cast.
- **The dodge's frame** (`r1_dodged`, from `a3_decide` at each dodge it records, after A3's lanes): his action clock
  (`[[f+0x448]+0x3B0]+0x230`), rounded, + 1 into lane `+0x1A68` bits 18..23 (1..29) when it is below 28; else 0 -- the
  clock unreadable, or a late dodge (A3 records hits his 崩し / リバース protects cover, up to frame 33) -- and that back step
  keeps the data's window, which may already be open (its line: `R1 -- P1's back step dodged on its frame 30.00, too
  late to move its attack window: it stays 30..38.`). A4's writers keep those bits.
- **The tick** (`r1_tick`, from `a4_update` -- both fighter vtables' `+0x128`, FighterUpdate -- before the stock update,
  for a live Starrk): while his action is the back step that dodged (`+0x1A6C` above 0, `+0x1A60`'s low half his
  serial's, bits 18..23 1..29 -- any other value is none of `r1_dodged`'s) the six back steps' window defs hold d + 21
  .. d + 29, otherwise the data's 30..38; written only when they differ. The engine reads a ComboStart def's start
  (`+0x20`) and end (`+0x24`) as the action's clock reaches them (the component dispatchers `0x3A1060` / `0x3A1220`;
  `whiffrec.dll` moves a running move's window the same way, at the top of the same update), so the window opens and
  closes where the def says. The dodge is noted below frame 28 and the window moves on the next tick, before the clock
  can reach 30 or d + 21: it has not opened. His next action starts with the window back (its own, if it is a back step,
  has not opened either). The status block's copy of the window (`[f+0xBB0]+0x6A4` / `+0x6A8`: the action setup copies
  the action's ComboStart there at `0x3A08D9`; only the CPU's route test `0x125F90` reads it) gets the same while his
  action is a back step, when it holds one of these windows and the six defs are R1's (found).
- **The defs.** The fighter's tadj table (`[f+0x7B8]` once the byte at `f+0x7E0` is set; its entries `[+0x418, +0x420)`,
  0x98 bytes each; an entry's defs `[+0x80, +0x88)`, 0xA0 bytes each: an MSVC std::string name at `+0`, start `+0x20`,
  end `+0x24`) is the one the action setup `0x39EF10` looks the running action's defs up in for a fighter (`0x434840`:
  the act name + `_act`, then the name; `0x8E3AD0` walks the entries). A back step's entry is found by its defs: Protect
  1..15, ComboStart 60..60, CancelTiming 60..-1, StepCancelTiming 30..60 and exactly one ComboStart window (30..38, or 8
  frames from a whole frame in 21..49, a value R1 writes). Six match in `pl033.tadjpkg` -- the six back steps -- and
  none in `plcom.tadjpkg`; any other count and his back steps keep the data's window (`R1 -- P1's tadj table: 5 entries
  read as a back step's (6 wanted) -- his back steps keep the data's attack window (30..38).`). So a change to the back
  steps' components (their i-frames, cancels or windows) needs the same change in R1. The six are kept per player (the
  defs are per fighter: a mirror match holds two tables; `whiffrec.dll` read two copies in memory) with the table, its
  entry range and the six entries they came from, and used only while the live table has that range and each kept entry
  still reads as a back step's with the same def, else looked for again (the review: a later fighter's table can reuse
  the freed blocks of an earlier one's, its entries vector included, with the defs elsewhere).
- **Online.** Game state only (the lanes, his serial and clock); the defs are action data the netcode does not save, so
  each tick writes what that frame's state calls for -- a rolled-back frame finds its own values, on both machines. The
  DLL keeps constant pointers into his table and its log's count.

### A dodged summon's swing or projectile passes through on its own terms (R4, with A3 and A4's update; change 124)

The owner, 2026-11-02 08:52 (his list, after 108's review): R4, "a summon's or a projectile's pass-through on the
attacker's clock", after the others; 2026-11-03 03:45, on 123: "Looks sufficient for now. Lets move on to the next
step."

A3 lets a dodged swing pass through while the rival is still in the action of the dodge and its clock is short of the
swing's end. A summon's swing runs on the summon's own clock (the step slow `0x543C80` slows the owner of the attacking
collision component, the summon), and a projectile flies on its own (no step slow -- its owner is no OCharacterBase --
and no hit stop). So once the rival moved on, A3's pass-through ended at once and the same swing or projectile landed on
him on its next frame (108's independent review, finding 1; finding 2: his clock is not the attacker's either).

The protect check gets only the hit record, and it is asked from both sides of a hit (the sender's lists 1 / 2 at
`0x54A0D9` / `0x54A0FA` run before the receiver's `0x53D793` in one pair step `0x8CDDE0`; the hit counting `0x549090`
after): what it covers must follow from the record and the lanes alone, or the two sides disagree (065's bug). The
record names the action that made the attack (`+0x1EC`, A3's line's name): **R4's key** is that name, hashed to 12 bits.
The receiver's hit handler has the event, which names the attacking character (`+0x48`, from the handle at `+0x28` the
handler itself tests at `0x53D947`; its control block `+0x68`) -- for a projectile, its shooter.

- **A summon's dodge** (`a3_decide`, after A4's `a4_dodged`): the event's attacking character a live OMinionBase (vtable
  `0x145F630`; every fighter's summons are this one class: Hiyori, Pesche, Dondochakka, Lilynette, the wolves), the
  hit's component not a projectile, the record's action and the summon's clock (`[[o+0x448]+0x3B0]+0x230`, as a
  fighter's) readable: the end is reckoned on the summon's clock as A3 reckons it on the rival's -- its window's end +
  1.5, the dodge + hit_wait for a component that hits again (also hit_count 0, which the sender reads as no limit,
  `0x549C7B`), or the dodge + 4. `+0x1A60` = his serial \| the key << 16 \| the summon's serial (low 2 bits) << 28 \|
  the countdown (3) << 30; `+0x1A6C` = that end. Also inside the rival's own move whose hit he dodged before (A4's bit
  31 kept): A4 reads the rival's serial at the last dodge from M's dodge chain (`+0x1A18`) since 124, so `+0x1A60`'s
  high half is free for the key (the review of 124, finding 3).
- **A projectile's dodge**: the hit's component is `Attack_Bullet` and the record's action readable (lasers,
  `Attack_LaserBullet`, stay A3's: their owner is the shooter). `+0x1A60` = his serial \| the key << 16 \| the countdown
  (3) << 30; `+0x1A6C` = 2^20 + the rival's frames since the dodge (0). A clock end is below 110,000, so the two never
  meet, and every value is exact in a float.
- **Everything else is A3's**, and clears `+0x1A68` bit 30; bit 30 set marks R4's.
- **The pass-through** (`a3_check`, both fighter vtables' `+0x390`): while bit 30 is set and the countdown runs, a hit
  **of the key** is covered on every list for every caller (the stock check still runs); any other hit gets A3's second
  rule (the back step that dodged has no invincibility left) or the stock answer: the rival's next move, another
  summon's or projectile's hit lands, or is a new dodge when a new back step's own protects cover it (`a3_decide` goes
  on to record it). The first build covered every hit while the countdown ran; the independent review of 124 (finding 1)
  showed the rival's fresh attack passing through for up to 42 frames.
- **The contact** (`a3_decide`, from the receiver `0x53D793`, before anything that needs the rival): a hit of the key
  the check covered while the countdown runs is part of the pass-through (no new dodge). When it is the dodged swing
  itself, the countdown is 3 again: the same summon's same action (the key, its serial's low 2 bits), short of its end
  on its clock and inside A4's 45-frame summon window (a looping summon action cannot keep it going; on the summon's
  clock alone the third review of 124 found a loop unbounded and the action's later components passing); or a projectile
  of the stream within its cap -- **4 of the rival's frames since the dodge** (`A3_FALLBACK`: A3's own allowance for a
  one-hit swing past its window), or its hit_wait when it hits again (45 at most). Nothing in the hit tells one shot of
  a stream from the next (the review of 124, finding 2: the first build let one dodge pass a whole volley), so the cap
  is what makes a volley's later shots need their own dodge; a projectile that stays on him longer lands when it ends.
- **The countdown** (`a4_update`, both fighter vtables' `+0x128`): each tick of a live Starrk's rival with time takes 1
  off it, after the stock update, and adds 1 to a projectile's frames (up to 255). The rival's ticks, not his: online
  both tick once a frame, but offline a fighter with the fixed step ticks floor(the accumulated scaled dt) times, and
  each avoid slows him to a quarter (A2); R4's avoids never slow the rival (a projectile's avoid slows no one else, a
  summon's the summon), though its own hit stop does, and offline it then holds the countdown (the second review, N7).
  The pass-through ends 2..3 of the rival's ticks after the dodged swing last touched him: 3, so that two ticks between
  collision passes (offline a fixed-step catch-up) do not end it (N8; a demo's tick can run three in a frame, and
  whether collisions run then is not known: the third review). The 3 gives the known limits below one more frame (its
  P4).
- **Its lines** are A3's dodge line: `A3 -- P1 dodges P2's summon's minion00_atk01 (component 4D4D0001, window
  10.00..14.00, hit_count 1, hit_wait 1.00) on the summon's frame 11.00: the step cancel is open; R4: that swing passes
  through while it touches him, until the summon's 15.50, then this back step's invincibility is over.` and `A3 -- P1
  dodges P2's projectile, atk_hi02_1 (component 42420001, hit_count 1, hit_wait 1.00), on P2's frame 30.00: the step
  cancel is open; R4: it passes through while it touches him, for 4.00 of P2's frames at most, then this back step's
  invincibility is over.`
- **Known limits** (the second review of 124's N1..N7, and the first's finding 4):
  - **One record.** When a new back step dodges another attack while a dodged summon's swing or projectile still passes
    through, the new dodge's record replaces the old one, and the old one lands if it still touches him (A3's second
    rule on the new back step; N1). A second record needs lane space the plugin does not have.
  - **A long summon swing online.** A4's window counts his ticks, and online he ticks every frame, slowed or not: a
    dodged summon's swing still on him 45 frames after the dodge (about 11 of the summon's own frames once the avoids
    slow it) lands then, short of its end; offline his ticks slow with him and it passes to its end (N2). A bound on the
    summon's own clock instead let a looping action and the dodged action's later components pass (the third review).
  - **Per action, not per source.** While the dodged swing keeps the countdown up, a hit of the same action from another
    source passes through too: a second summon running that action, that action's projectile, the rival's melee hit of
    it (N5; the protect check sees only the record). The key is a 12-bit hash, so another action of the same hash passes
    too (about 1 in 4,096 pairs). A second summon of the same action whose serial matches in its low 2 bits can also
    restart the countdown, bounded by the dodged swing's end on its clock; and a later component of the dodged action
    whose window starts within that end (A3's 1.5) passes until it.
  - **Projectiles.** One that stays on him for more than 4 of the rival's frames lands then (a slow orb, a wave: N3),
    and a volley of shots that hit again passes on one dodge for their hit_wait, as before 124 (N6): nothing in the hit
    tells one shot from the next.
  - **Offline**, a rival that does not tick (frozen in its own hit stop) holds the countdown and a projectile's frames
    (N7).
  - **The slow.** While a dodged summon's swing or projectile is on him, every frame of it plays the game's avoid on
    him, his dodge slow-motion among it, while the rival is not slowed (finding 4, N4: to be judged in game).
- **Online.** Game state only: the lanes, the record's action, the summon's serial and clock; the attacker's pointer is
  only followed, never kept. The DLL keeps nothing new.

### Motivation, the dodge's guard cost and the counter's rewards (M, M1; change 070)

The spec's Motivation (Base only, 0–100), with the owner's answers of 2026-10-27 04:31: the counter's rewards when its
kick hits; "Let's try 50% of current guard gauge. I prefer that its impossible to have Starrk's guard broken upon
dodging an attack. You should only get guard broken from blocking."; the guard cost in every form; an Awakened opponent
loses 15% of the bar they are filling.

| Source | Motivation | Where |
|---|---|---|
| a dodged hit (A3 records the dodge) | +25 for the first hit of an attack (one rival action) he dodges, +15 for the second, +10 for the third, +5 for each after | `a3_decide` |
| a perfect side step | +15, once per side step (`step_l` / `step_r`) that avoids something | `a2_slow`, before the step slow |
| a perfect hoho | +25 when his action becomes `syunpo_out_just` | M1's per-frame call |
| his counter's kick lands | +50, once per counter (a hit from the hit reception whose record names `sp_atk02_1`, damage > 0) | `c1_factor` |

- Only in Base (form 0), capped at 100. His first action start in another form sets it to 0 (`a3_acted`).
- The counter also takes 15% of the bar's cap from the fighting-spirit bar the opponent is filling now, by the game's
  own pick (`0x46C230`: bar 0, the one to Awakening, for a Base opponent) and add (`0x46C2E0`: clamped at 0, nothing
  while the bar is locked; the V1.7 exe's Zangetsu rule applies as it does to any change). An opponent whose bar 0 was
  full is no longer ready to Awaken (status `+0x9FC`, which the fighting-spirit state machine sets again when the bar
  refills). Any other bar that is already full (an Awakened opponent's) is left alone: what it unlocked stays.
- The guard cost, in every form: the first hit of an attack he dodges halves his guard HP (`+0x10CC`); later dodged
  hits of that attack cost nothing. Halving never empties the gauge, so a dodge never breaks his guard.
- Lilynette struck (+10, change 076) is L's (below); her SP1 cero gave +25 from change 079 to 291 (292 took it out),
  and her summon's cero does again since 307, on Base's SP2 (306's swap). The
  Signature that spends Motivation and the Taunt's +50 are S (change 073, below); the HUD bar is H (change 072, below).

**M1.** Starrk's behaviour block slot `+0x080` is a `std::function` that FighterUpdate (`0x4784C0`) calls every frame
in form 0 (forms 1 and 2 use slots `+0x100` and `+0x180`). Each fighter takes a copy of the block when it is set up
(`0x466F70`: `std::function` copies, through the source's `_Copy`, then `_Move`), and the slot's callable is a lambda
with no captures (its object is only the vtable pointer). M1 points the block's copy in `.data` (`0x18E50D0`) at a
vtable in the DLL: the stock entries and complete-object locator, but `_Copy` / `_Move` (they put this vtable in the
copy, as the stock `0x529E40` puts its own) and `_Do_call` (`m_do_call`: the stock `0x529C10` with every argument,
then the perfect-hoho check for that Starrk). The stock vtable is checked entry by entry, and `0x529C10`, `0x46C230`
and `0x46C2E0` by their first bytes, before anything is written; a mismatch writes nothing.

| Lane | Holds |
|---|---|
| `+0x1A14` | Motivation, a float 0..100 |
| `+0x1A18` | the dodge chain: the rival's action serial (16 bits) << 16 \| the hits of that action he has dodged |
| `+0x1A20` | `0x10000` \| his action serial: the side step last rewarded |
| `+0x1A24` | 1 while his action was `syunpo_out_just` at the last per-frame call |
| `+0x1A2C` | `0x10000` \| his action serial: the counter last rewarded |
| `+0x1A30` | `0x10000` \| his action serial while his counter runs, its start logged (071); 0 outside it (072) |
| `+0x1A3C` | 1.0 while the counter's attacker is more than 3 m away (071): the data's `NOW_UNIQUE_2`; in Reawakening W's since 147 (the wolves his Wolf SP1 sends: the wolf stock's section) |
| `+0x1A28` | the Signature by Motivation (073; `+0x1A50` until 077): bit 31 in one of the four at the last per-frame call, bits 28..29 which, bit 25 the Taunt's +50 given, bit 24 the Cero Without Warning's fighting spirit still due, bits 16..23 the Motivation it spent, bits 0..15 his serial at its start |
| `+0x1A34` | Lilynette (076; `+0x1A54` until 077): see below |

**The counter from a distance (change 071).** The owner, 2026-10-27 04:38: "if Starrk counters an attack from a
distance, he should sonido to their position and kick them." While Base's SP2 stance (`sp_atk02`) runs, M1's
per-frame call sets lane `+0x1A3C` to 1.0 when the opponent is more than 3 m away horizontally (positions `+0xF0` /
`+0xF8`; the counter's kick reaches about 2.83 m), else 0.0; it keeps the value through the counter (`sp_atk02_1`)
and sets 0.0 in any other action. The game hands `+0x1A3C` to every action's conditions as `NOW_UNIQUE_2` each frame
(fighter slot `+0x370`, `0x48F832`; `UNIQUE_2` is the same lane at the action's start). The counter's data carries,
with the condition `NOW_UNIQUE_2>0.0`, the Backward Signature's sonido on frame 10 (hidden 10..15) and a Warp on 14 to
1.5 m in front of the opponent (Base's hoho follow-up's Warp, `is_relative_axis` 1): far, he blocks, vanishes,
reappears in front of them and kicks on 20; near, nothing of it runs. The counter's start is logged with the distance:
since 072 once, when the action name first reads `sp_atk02_1`. The next action's serial (`+0x918`) changes a frame
before its name (`+0x1370`), so 071's once-per-serial check logged some counters a second time on the first frame of
whatever followed them; on that frame lane `+0x1A3C` now drops to 0.0 as well.

No Starrk code of the exe writes these lanes. **Corrected in change 077:** 073 read his code's 16-byte block copies
(`movups` of `+0x1A50`..`+0x1A5F` into a local copy and back) as keeping `+0x1A50`, and 076 took `+0x1A54` the same
way; but some of those copies change an element before they write it back. Followed copy by copy, his code changes
`+0x1A10` (the form entries) and `+0x1A38`..`+0x1A5C`: in Base his per-frame call (`0x529C10`) clears `+0x1A54` on every
frame his action name changes and `+0x1A58` while the action clock is 0, and its EX charge (`0x505CA0`) sets `+0x1A50`
to 0 on every frame outside `atk_ex01_loop`; ApplyWolfDelta (`0x505460`) clears `+0x1A44` on every frame of forms 0
and 1; Gun Form's per-frame call (`0x506B90`) clears `+0x1A54` / `+0x1A5C` on an action change and `+0x1A44`..`+0x1A4C`
/ `+0x1A58` when it is grabbed; StarrkBeforeUpdate clears `+0x1A58` in every form. So since 073 S read 0 on every frame
(every frame of a Signature was taken for its start: the owner's 02:23 session has one `S --` line a frame), and since
076 Lilynette's lock was cleared at his next action. Since 077 S keeps `+0x1A28` and L `+0x1A34`, which no Starrk code
writes (`+0x1A28` is written only by the fighter's set-up, which zeroes the lanes; `+0x1A34` is the data's
`NOW_UNIQUE_0`, which no pl033 data tests). A1 / A3 use `+0x1A60`..`+0x1A6C`; W (077) uses `+0x1A50` / `+0x1A54` in form 2,
where none of that code runs. Everything M reads and writes is game state both
machines share; the plugin keeps nothing between calls but its log line count.

### Base's Signature by Motivation (W1, S; changes 073, 074, 227, 309)

The spec (section 2.1): the Signature is picked by Motivation when it is pressed -- 0: the Taunt, 1..49: the Lilynette
Cero, 50..99: the Cero, 100: the Cero Without Warning -- and "All Motivation is consumed on use".

**The choice (data and W1).** Base's combo table has the four Signatures side by side wherever its Signature was (the
nodes after start_ex and the grab chain; after light 1 / 2 / 3, heavy 1 and the dash light; after heavy 2), each with
`unique_combo` 25 / 26 / 27 / 28. The combo graph asks Starrk's handler about each (`0x140506F90`), and W1's stub
answers "Motivation is in that band": it truncates lane `+0x1A14` (`cvttss2si`) and compares it with 0, 49 and 99.
Exactly one of the four is open when the button is pressed. The stub (131 bytes, assembled with llvm-mc from
`tools/b073/asm/w1_stub.s`; no stack, no calls):

    cmp r9d,23 / jne band                      ; r9d = value − 1; 24: the whiff, as before
    mov rax,[rbx+0xBB0] / xor ecx,ecx
    cmp byte [rax+0x704],0 / jne done          ; hit
    cmp byte [rax+0x708],0 / jne done          ; guarded
    mov cl,1
    done: mov bl,cl / jmp [0x140507002]        ; the handler's own exit: release the handle, return bl
    band: lea eax,[r9-24] / cmp eax,3 / ja orig        ; 25..28 -> 0..3
    cvttss2si ecx,[rbx+0x1A14] / xor edx,edx           ; Motivation; edx = its band
    test ecx,ecx / jle have / inc edx / cmp ecx,49 / jle have / inc edx / cmp ecx,99 / jle have / inc edx
    have: cmp eax,edx / sete cl / jmp done
    orig: cmp r9d,0x16 / ja default / jmp [0x140506FD9]
    default: jmp [0x140507278]                 ; release the handle, return false

**The spending (S, M1's per-frame call).** When his action name (`+0x1370`) turns to one of the four
(`atk_ex02` / `atk_ex03` / `atk_ex04` / `atk_ex05`), the Motivation it was picked with is spent: `+0x1A14` = 0, and
lane `+0x1A28` (`+0x1A50` in 073–076, which his own Base code cleared: see above) keeps the amount for its hits. The name changes a frame after the action serial (`+0x918`), so a start
is the name's edge (or a change from one of the four to another, as a buffered Cero after a Taunt that played out),
never the serial alone -- otherwise the frame after a Taunt that played out would spend its +50 at once.

**The damage (S, C1's `c1_factor`).** A hit from the hit reception whose record names the Lilynette Cero (data 500) or
the Cero (data 2000), by a live Starrk, damage above 0, is × (1 + spent / 100): the spec's 500 + 5 × Motivation and
2000 + 20 × Motivation, on top of whatever the game applied (combo scaling). A hit of one while the lane holds a later
Signature keeps the data's damage. The Cero Without Warning (data 3000 since change 074; 5000 in 073) gives Starrk, on
its first hit, 5% of the
fighting-spirit bar he is filling (the spec's "likely 5% towards awakening": the game's own pick `0x46C230`, bar 0 in
Base, and add `0x46C2E0`, unscaled, clamped at the cap, nothing while the bar is locked), as his counter uses them on
the opponent.

**Change 227: the Cero 1500 + 10 a point above 50; neither Cero scaled by the combo.** The owner, 2026-11-11: "Let's
set the base form full 100 motivation signature to deal 3000 damage, and not be affected by combo scaling. Allow a
hoho follow-up after the full motivation cero as well. The regular signature cero (50-99) should go full screen as
well, and deal 1500 damage + 10 per 1 extra motivation (100 per 10 extra points of motivation) so a maximum of 1990
damage, all of which is also unaffected by combo scaling." The combo's scaling is the game's, in the hit's damage as
its victim's reception computes it (`0x39C520`, called from `0x499EE4` / `0x49A221`): damage × the attacker's combo
rate (the record's `+0x70`, his `+0x11C8` when the attack was made) × the victim's guts rate (`+0x11EC`), but never
under the hit's `damage_guarantee` (`+0x170`) -- which `use_guts_guarantee` (`+0x18C`) 1 lets guts cut too, and 0 does
not. The data now gives both lasers their whole damage as `damage_guarantee` with `use_guts_guarantee` 0 (203 / 204's
recipe, Base's hoho follow-up): the reception hands the applier the full 1500 (the Cero; 2000 before) or 3000 (the
Cero Without Warning) at any point of a combo, times the victim's own defences as for any hit. S's factor for the Cero
is `s_cero_mul`: (1500 + 10 × (spent − 50)) / 1500 with the Motivation it spent held to its band, 50..99 -- 1500 at
50, 1630 at 63, 1990 at 99 (073–226: 1 + spent / 100 on 2000). The quotient is nudged up one unit in the last place
where single precision would leave 1500 × it just under the whole number (nine of the fifty: 1570 would be 1569.9999),
so the applier gets the number or a ten-thousandth over, never under. The Lilynette Cero keeps 1 + spent / 100 on its
500 and the combo's scaling; the Cero Without Warning's hit stays × 1 (its 5% of fighting spirit as before). The hoho
follow-up after the Cero Without Warning and the Cero's longer beam are the data's (the README's "Since change 227").
No new site, the same lane.

**The Taunt's +50 (S).** The Taunt is 600 frames since change 074 (300 in 073) and any action cancels it at once
(data). When its clock (`[[f+0x448]+0x3B0]+0x230`) reaches 596 -- its last frames -- Motivation +50 (capped at 100),
once per Taunt. A Taunt that is cancelled or interrupted gives nothing.

**Change 309: the Lilynette Cero's data is 550.** The owner, 2026-11-15: "Increase Lilynette damage slightly [...] with
both signature lilynette cero and new SP2". The data's cero of `minion01\lily_cero` is 550 (was 500), as her SP2
summon's three hits are 10% stronger (110 / 165 / 330), and each of her hits now leaves the combo at 85%
(`base_damage_rate` 0.85, was 0.8). `s_hit` multiplies the Lilynette Cero by 1 + spent / 100 as before, so it is 550 +
5.5 x Motivation (715 at 30). `S_DATA[1]` (the lines' number) is 550, and the Signature's line for it now gives the real
sum, the data's damage times the multiplier: `the Lilynette Cero (550 x 1.30 = 715)` (073-308: `500 + 5 x 30 = 650`, a
whole 5 a point). No new site, no other code.

### Lilynette (L, L2, L3, L4, W1, S; changes 076, 079, 127, 131, 205, 214, 312)

The owner, 2026-10-27 22:43: "She is essentially a minion that can be hit by the opponent, which has the rule of
granting Starrk 10 motivation when she is hit. This applies to all Lilynette summons." The spec (`mech.lilynette`):
struck by an attack, she is knocked away off-screen and Starrk gains 10; i-frames while she runs off; the Taunt cannot
be repeated until she has run fully off-screen.

**Who she is (data).** Starrk's `minion01` (`Script/Minion.fsv`: `pl033_minion01.csv`, the sp003 model his intro
loads). The Taunt's and the Lilynette Cero's `SummonMinion` (frame 0) post POP_MINION, whose handler makes an
OMinionBase (vtable `0x145F630`; `+0xC00` the owner's chara id, `+0xC08` the minion's name, `+0xC48` the owner,
`+0xC68` its control block) and starts the call_action through the minion's vtable +0x220 (`0x907080`: its action
controller `[this+0x448]`'s +0x240 with (name, 0)). Her actions are `minion01\lily_taunt` / `lily_cero` / `lily_sp1`
(079; a CreateCollision until she turns to run off -- a physics body: it pushes, no hit lands on it, his 076 test; her
hurtbox since 095 is N's) and `lily_blown`; Death ends each (on her frame 507 /
295 / 677 / 133 -- 127: `lily_blown` her story's stagger back, 134 frames; 46 before; 205: `lily_cero` 50 frames
longer, her idle between her stop and her crouch, so her cero leaves on 154, not 104, and she turns to run off on
213, not 163; L's countdown for her 300, not 250).

**Her hits (L).** A minion's hit reception is its vtable +0x248, `0x43D340` (this, the hit record, two more by-value
arguments): when the record's hit data (`+0x18`) has damage (`+0x1C` or `+0x14` above 0, byte `+2` bit 0 clear) it
posts `hit_damage` to the minion's behaviour (the `std::function` at `+0xDA8`; pl033's `minion01` has none), then it
destroys all three arguments. L points OMinionBase's +0x248 at `l_hit`: the stock test is read first (the call
destroys the record), `0x43D340` runs with every argument, then, for Starrk's live `minion01` (owner id 33, name
`minion01`, the owner alive and a live Starrk) in `lily_taunt` / `lily_cero` / `lily_sp1` (`[[m+0x448]+0x3B0]+0x60`, with or
without `minion01\`) hit with damage: +10 Motivation (Base; `m_add`, capped at 100) once per summon, and her action
becomes `minion01\lily_blown` through her own +0x220, as the stock behaviours of other minions change theirs from
`hit_damage`. A hit in `lily_blown`, or one with no damage, changes nothing.

**One at a time (L, W1, S).** Lane `+0x1A34` since 077 (076 had `+0x1A54`, which his Base per-frame call clears
whenever his action changes, so she was never locked: the owner's 02:23 test, and the Motivation section above). No
Starrk code writes `+0x1A34`, and AddUniqueVal cannot reach it (index n writes `+0x1A40` + 4 (n − 1)); the game reads it
only as the data's `NOW_UNIQUE_0` (and copies it as `UNIQUE_0` when an action starts), which no pl033 data tests; its
values stay below 2^22 (2^19 before 079; a denormal float, never a NaN); inside the desync check's range; zeroed when
the fighter is set up:
bits 0..15 the frames until the Lilynette he called last is gone, bits 16..18 her summon (1 the Taunt's, 2 the
Lilynette Cero's, 3 knocked away, 4 SP1's; bits 16..17 before 079), bit 19 her +10 given (bit 18 before 079), bit 20
SP1's cero fired (its +25 given until 292), bit 21 he was in Base's SP1 at the last per-frame call (079). S sets it
when the Taunt (512 = her 509 frames + 3) or the Lilynette Cero (250) starts, L when SP1 starts (40 since 080: her
SummonMinion on his frame 36,
+ 4, held at 2 at least while he is still in his SP1; 718 in 079: her 679 frames on top); L sets it to 137 (127; 50
before) when she is knocked away; M1's per-frame call counts it down, and since 079 L2 holds it at 2 at least while she
is on stage. When
it runs out, bits 19..21 stay (since 080: a second +10 / +25 could not come from a Lilynette still on stage); the next
call clears 19..20. W1's stub answers 25 / 26 false while its low word is not 0 (148 bytes since 076,
`tools/b077/asm/w1_stub.s` since 077: after `have:` it keeps 27 / 28 as they are, then `cmp word [rbx+0x1A34],0 / je
done / xor ecx,ecx`; `+0x1A54` in 076), so the Signature does nothing at Motivation 0..49 while she is out; at 50..100
it plays as before; and since 079 29 the same way (Base's SP1, below).

**Her cero (S).** The Lilynette Cero's cero is hers: its hit records name her action, `lily_cero`, which `s_which`
counts as the Lilynette Cero's, so the spent Motivation scales it as before (500 + 5 × Motivation).

**Base's SP1 (L, L2, W1; change 079).** The spec (`base.sp1`): "Starrk calls for Lilynette, and she is summoned
(similar to Shinji's SP1) and follows up with a kick. She then falls down, and after a delay she gets up and does her
overhead sword swing, and after falling down again she fires a cero"; clarification 6: +25 Motivation when she fires
the cero at the end of her full combo (taken out in change 292: the owner, 2026-11-14 20:5x, "Currently, base form
Starrk gets motivation from SP1 playing its full animation. Let's remove that."). The data: his `sp_atk01` (the
Lilynette Cero's call clip, the freeze 0..40, the
blackout 0..70, free from 55) summons her into `minion01\lily_sp1` on its frame 36; her clip is her story kick
(`sp003_atk_lo01` 0..221: its cancel 222 is the spec's delay), her story swing (`sp003_atk_hi01` 0..299: its cancel
300), then the Lilynette Cero's crouched cero (fired on her frame 536, 300) and run off (from 595, gone on 677). Base's
two `sp_atk01` nodes ask `unique_combo` 29 (20 before), no automatic follow-ups.

- **W1's 29.** The stub (182 bytes, `tools/b079/asm/w1_stub.s`) answers 29 false while lane `+0x1A34`'s low word is not
  0; else it jumps to the handler's own answer to 20 (`0x507097`: the SP gauge `+0x1144` covers the node's
  `reiryoku_cost` times the fighter's rate), entered with the registers the jump table leaves (it reads rbx, rsi, r14
  and rbp), so SP1's gauge check is the vanilla one:

      lily: cmp r9d,28 / jne orig                ; 29
      cmp word [rbx+0x1A34],0 / jne out          ; a Lilynette is out
      jmp [0x140507097]                          ; the handler's answer to 20
      out: xor ecx,ecx / jmp done                ; false

  At arming, the plugin checks that the table's entry for 20 is `0x507097`, its first 12 bytes (`test dl,dl / mov
  rdi,-1 / mov r8,rdi`), and that its `lea rdx,[...]` at `0x5070B3` names `"reiryoku_cost"`; else nothing is written.
- **Her call (L).** M1's per-frame call: when his action name turns to `sp_atk01` (bit 21 keeps "he was in it", so a
  Lilynette knocked away and gone while he is still in his SP1 is not called again) and the countdown is 0, the lane
  becomes SP1's, 40 frames (718 in 079), and while he is still in `sp_atk01` with SP1's phase the countdown is held
  at 2 at least (080): the lock is his SP1, then L2's hold while she is on stage. Cut short before his frame 36 (no
  Lilynette: a reversal SP1 through an attack still active, a time-over), it opens at most 40 frames after the call
  (in 079, 718 frames: about 11.5 s; the independent check of 079). A start with the countdown running (W1 would not
  have opened it) is logged and calls no one.
- **The hold (L2).** OMinionBase's vtable +0x128 is every minion's per-frame update, `0x43CA00` (this, dt in xmm1: the
  behaviour `std::function` at `+0xDE8`, then a tail jump to OCharacterBase's `0x434CD0`); it is reached only through
  OMinionBase's and OMenuMinionBase's vtables. L2 points OMinionBase's at `l_update`: for Starrk's live `minion01` in
  one of her four actions before its last frame (her clock `[[m+0x448]+0x3B0]+0x230` below 507 / 245 / 133 / 677), the
  countdown is held at 2 at least, so the lock lasts as long as she is on stage whatever slows her clip (a world
  freeze, hit stops; with phase 4 when the lane was empty); in `lily_sp1` at or past 536 with the lane SP1's, her
  cero's line once a summon (bit 20) -- no Motivation since 292 (+25 in Base, `m_add`, from 079 to 291). Then
  `0x43CA00` runs with both arguments, and nothing reads the
  minion after it. A minion that is not her (another owner, another minion, a dead owner, not a Starrk, another action,
  no action block) only gets the stock update.
- Her hits (100 and 150) carry the story's shapes and directions with Hiyori's SP1 settings for a minion's hit (fix 40,
  guard fix 30, hit stop 2, guard 120, no spirit or SP for either side); her SP1 cero's records name `lily_sp1`, which
  S leaves alone (300 as the data says). Since 127 (the owner, 2026-11-04 06:21: "doesn't have enough hit stun on her
  attacks in both SP1 and Lilynette cero"; his answer: "Big flinch, ~1.1 s") all four of her hits (the kick, the
  swing, SP1's cero, the Lilynette Cero's) are Starrk's own big flinch: `のけぞり大`, fix 66.
  Since 131 (the owner, 2026-11-05 05:32: "it should just be a regular flinch but with enough hitstun to continue a
  combo") they are the regular flinch again, `のけぞり小(方向参照)`, with 127's fix 66 (the opponent can act about 69 frames
  after her kick or swing, about 73 after a cero -- hit stop 2 / 6; 127's kneel kept them about 93).

**Her tracking (L3, in L2; change 127).** The owner, 2026-11-04 06:21: "Lilynette currently needs to track better on all
of her hits". In `l_update`, before the stock update of Starrk's live `minion01` and after L2's hold, as K steers the
wolves (`k_place`: her vtable's stock SetWorldPosition / SetWorldRotation): in `lily_sp1`, her kick (its hit on her
frame 26) and sword swing (252) turn toward the opponent `L_TURN` (0.35 rad) a frame from the attack's start (0 / 222)
to its hit, and from her take-off (9 / 235: both feet off the floor) her dash is stretched or shrunk along her facing so
that on the hit's first frame she stands `L_REACH` (1 m; their fans reach 2 m) short of them: what her clip still
travels to that frame (`L_KICK_Z` / `L_SWING_Z`, her root's z in the clip on those frames) against their distance less 1
m, each frame's share as her clip's own step that frame (the independent review: an even share slid her planted feet, as
K's heavy found in 088) -- stretched only as far as she faces them (the cosine of the turn still to make) and at most
`L_STRETCH` (0.26 m) a frame, shrunk at most by her clip's own step (never backward): 1 m short for an opponent from
about 1.6 to 7.7 m away when she starts her kick, from about 1.9 to 6.3 m for her swing (nearer, she ends nearer than 1
m: her run-up before she leaves the ground is her clip's; farther, short of the 1 m). Her ceros -- `lily_sp1`'s
(510..536) and `lily_cero`'s (78..154) -- turn toward them `L_AIM_TURN` (0.35 rad) a frame until they fire; the beam
stays where it is fired (`laser_shot_lock` 1, change 025). `lily_sp1`'s own turn (its RotateSpeed on 0..27, 222..242 and
510..536: the engine's, toward her owner's target) is kept, 7.5 to 10 degrees a frame more toward the same opponent.
Knocked away (`lily_blown`, her story's stagger back since 127), she is turned to face them on its first update (her
clock below 1; in a hit stop too), so the stagger carries her away from them. A frame of the game's (dt; nothing in a
freeze but that); without an opponent, on top of them or with her clock unreadable, nothing. Game state only; each of
its lines once a summon (`g_l_trk`, the log only, cleared by her call). L3 takes it that her clip's root carries her
object on along her facing, as the wolves' clips carry theirs (082's bites 1.1 to 1.7 m from them out of the root-keyed
run, 086's steered run): her hit's line gives her distance on the hit's first frame, about 1 m when it holds.

**Change 307: her summon is Base's SP2, and its +25 is back.** Change 306 swapped Base's SP1 and SP2 in the data (the
owner, 2026-11-15: "Switch base form SP1 and SP2"): the combo table's SP2 nodes (Pad_R_Right, 100) play his `sp_atk01`
and carry `unique_combo` 29 (W1: Lilynette gone, then the node's cost), the SP1 nodes (Pad_R_Up, 50) the counter's
`sp_atk02`. The plugin reads both moves by their names, so L, L2, W1 and M work as before. The owner, the same message:
"Give the signature motivation property back to the new SP2 (old sp1)": L2's `l_stage` gives +25 Motivation again
(`L_SP2_GAIN`, `m_add`: Base only, capped at 100) when her `lily_sp1` reaches its cero's frame (536), once a summon
(lane bit 20), as 079-291 did on SP1; outside Base its line says so. Her +10 when she is struck before she runs off (and
then no +25) is as before. The L and L4 lines call her summon SP2 and the M line the counter SP1.

**Her SP1 cero at close range (L4, in L2 with L3; change 131).** The owner, 2026-11-05 05:32: "if she is too close to
the opponent, she can sometimes miss her cero at the end because her head clips through the opponent's body." After her
sword swing's hit (her frame 252), `lily_sp1`'s clip carries her on 3.03 m (`L_DIVE0`..`L_DIVE1`, 252..338: in the air
to about 284, then on her belly) and back about 1 m as she gets up (0.97 m on 408..520), and her beam leaves 0.72 m
ahead of her root: from L3's 1 m short she ended past the opponent (his 130 log: two SP1 ceros aimed 177 degrees off,
one of them hit nothing). So, in `l_track`: on 252..338 her dive is shrunk so that it ends `L_REACH` (1 m) short of them
-- what her clip still travels (`L_DIVE_Z`, her root's z in the clip) against their distance less 1 m along her facing,
each frame's share as her clip's own step that frame (as L3's shrink: she slows, no dead stop), at most her clip's whole
step (never backward), nothing when it takes her away from them or her whole dive keeps 1 m; she keeps her facing (the
swing's hit line, on its first update, still measures her before anything moves). With the usual 1 m after the swing
there is nothing left to share: she drops and slides on her belly where she is. And while either of her ceros aims
(`lily_sp1`'s 510..536, `lily_cero`'s 78..154), with the opponent nearer than `L_ROOM` (1.5 m) she also backs off,
straight away from them, toward 1.5 m, at most `L_BACK` (0.06 m) a frame -- `k_place` (SetWorldPosition) does no
collision, so nothing stops her at a wall, and an opponent who keeps walking into her can still crowd her. A line once a
summon for each. Game state only, as L3's.

**Her sword swing after a knock-away; her ceros' lines (L3; change 214).** The owner, 2026-11-10: "her tracking needs
to be improved a little, she is missing cero sometimes and her sword lunge whiffs after hakugeki sometimes". His log
(00:41-00:57): four swings began 2.41, 2.89, 2.45 and 2.95 m from an opponent who had been blown away -- 4.38 / 4.54 /
6.55 / 4.55 m off at her take-off and still going at 0.08 to 0.19 m a frame; her fan reaches 2 m. L3 shared out what
was missing by her clip's own steps, whose last frame takes the rest, at most `L_STRETCH`: a gap that keeps growing
was never made up. Her swing's dash (235..252, in the air) now takes at least an even share of what is missing over
the frames left to her hit and may be stretched `L_SWING_STRETCH` (0.6 m) a frame: by the same model those four end
1.08 to 1.25 m from them. A standing opponent up to 6 m off gets what they got (the clip's own share is the larger one
there), a farther one is now reached up to about 11 m; her kick is as it was. Her ceros: the one miss his log can show
(00:56:52) left two frames after the opponent had recovered in the air (`return_air`, the combo over) -- no aim
reaches that. What can be helped is height: the data's height homing on both ceros is 15 degrees now (5 before: 0.26 m
a frame, not 0.09, toward the opponent's height while she aims). And the log now tells: each hit's line gives the
opponent's height over her, and a line as each cero leaves gives their distance, how far off her aim they are, their
height over her and their action's type (`+0xFA0`: 14 hit stun, 16 blown, 21 recovering, 0 idle, 12 guarding).

**Her SP1 cero after the hoho follow-up (L3; change 238).** The owner, 2026-11-12: "lilynette's cero at the end of the
sp1 needs its tracking improved so it can land after the last hit of hoho follow up". His log (01:36:45, 01:37:52): the
hoho follow-up's last slash (`sp_step_atk03`) left the opponent 1.38 / 1.41 m from her and behind her as her aim began
(her 510: 178 / 179 degrees off); both ceros left 88 / 89 degrees off her aim (the opponent blown away, type 16, 1.5 m
off) and missed. Every other SP1 cero in his logs left 0 degrees off, one of them from 178 degrees off with the opponent
6 m away. What turned those last frames is not in the log; two things turn her there: L3 (`L_AIM_TURN`, 0.35 rad a
frame) and the data's RotateSpeed on 510..536 (2.0: the engine's turn `0x435560` toward her `+0x5F0` at 5 degrees x the
rate a frame unless locked, change 080's reading). Now only L3: the data's rate there is 0 (`+0x5C8`, the lock, as K's
wolves have while K steers them, change 086), and on the update that takes her clock past 536 -- the one the cero leaves
on -- she turns the whole way onto them (no clamp), so it leaves toward where they are on that update. The line as each
cero leaves now gives how far off they were before that update's turn too. The Lilynette Cero's aim (78..154) is as it
was (its data has no RotateSpeed). Game state only.

**She sonidos away when his Awakening starts (L2; change 312).** The owner, 2026-11-15: "Make a rule that causes
Starrk's Lilynette summon on the field to sonido and leave the screen as soon as Starrk presses the Awakening input."
His Awakening's input starts `ct_evolve` (its cutscene, with its own Lilynette, `minion01\ct_evolve`), then
`ct_evolve_evo` (the Evolve). `l_leave`, first in `l_update`: for Starrk's live `minion01` in one of her four actions
(`lily_taunt`, `lily_cero`, `lily_sp1`, `lily_blown`: the cutscenes' Lilynettes are none of them) while his action is
`ct_evolve` or `ct_evolve_evo`, her action becomes `minion01\lily_leave` through her own `+0x220` (checked to be the
stock `0x907080`, as for her knock-away), the lane phase 5 (`L_PH_LEAVE`, "at his Awakening") with 14 frames
(`L_LEAVE_N`; bits 19..21 kept), one line. While she is on her way (phase 5 with frames left and her old action still
read) L2's hold and L3 are not run for her. The data's `lily_leave` (312) is `lily_blown`'s sonido out at once, on her
act `minion01\lily_blown`: `act_soneed_in` and the seven `COM_tm_Syunpo00` on her body on 0..10, hidden (`Visible`, rend
0) from 0, `Death` on 11 -- hidden from her first frame, so a world stopped for the cutscene (dt 0) cannot leave her
standing in it. Her hurtbox (N) and her physics body (`CreateCollision`) are her four actions' only, so she cannot be
struck or push on her way. No new site.

### The wolf stock (W, S2, W2; change 077)

The spec (sections 2.4 / 3.6, `mech.wolf_stock`): Reawakening starts with 6 wolves (at most 6); one burns every 5
seconds ("6 stocks last 30 seconds with no consumption or restores"); the Wolf Form Signature −1 and the Wolf Form SP1
−2 ("the currently burning stock is consumed first, and the next stock starts a fresh 5-second burn"); SP2 +3 in Wolf
or Sword Form; the Signature in Sword Form sacrifices a Konpaku for +4, not on Starrk's last; at 0 he is in Sword Form,
any restore takes him back to Wolf Form. The owner, 2026-10-27 22:43: no automatic sacrifice ("The sacrifice is only
going to be for Rework Starrk's signature during sword form."), the vanilla wolf moves still in the table cost nothing
until the Wolf Form moveset, and "The wolf stock count will be the vanilla wolf stock count icons" (not in this change:
the Motivation HUD leaves outside Base, as before).

**The stock (the game's).** Lane `+0x1A38`, a float 0..6 (the data's `NOW_UNIQUE_1`), is what his unique_combo answers
read: 4 none (the Sword Form variants), 5 some (the wolf ones), 10 none and his last Konpaku (`atk_ex02_1`). So
`rev_combo` already routes Wolf Form and Sword Form by it (since 080 also the light chain and the dash light: the left
wolf's `atk_lo01w` / `lo02w` / `lo03w` / `da01w` at 5, the vanilla ones at 4; no plugin change). Vanilla changed it through ApplyWolfDelta (`0x505460`, from
the per-frame calls of forms 0 and 1): with lane `+0x1A44` (pending) set it applies `+0x1A4C` (the change) -- out of
wolves with more than one Konpaku it would add 2 and a Konpaku's cost on its own, which W never lets it reach --,
clamps to 0..6 (`+0x1A5C` = what was taken), tells the wolf HUD (`0x21EC00`; U1 keeps that off the Motivation HUD) and
runs KonpakuSacrifice (`0x505170`: `+0x1A48` of his own Konpaku, never the last one, then the HUD's Konpaku and health).
It takes its handle by value and releases it, so W hands it a copy made by the game's own copy (`0x92790`), as his
per-frame calls do. In the rework nothing changed the stock until now: the name table that set the pending lanes is off
(P1), entering a form runs the form-0 entry (S1 / S2: no wolves), and form 2's per-frame slot is a stub.

**Entering Reawakening (S2).** The Transform (`0x471160`) calls block slot `+0x140` when the new form is 2, before it
writes the form (`+0x1094`). S2's vtable runs the form-0 entry (`0x529E60`: the SP2 install off, `+0x1A10` = 0), then
sets 4 wolves (since 248; 6 before -- the cap stays 6), a fresh burn (`+0x1A50` = 0; since 149 -180: its 3 s wait) and
W's edge lane (`+0x1A54`) to 0.

**Change 248: Reawakening starts with 4 wolves.** The owner, 2026-11-12: "5. Change reawakening to start with 4 wolves
instead of 6." `w_enter` (S2's entry call, after the form-0 entry) writes `W_START` = 4 into lane `+0x1A38` where it
wrote `W_MAX` = 6. The cap is still `W_MAX`: `w_count`'s clamp, ApplyWolfDelta's own 0..6, SP2's +3 and the Sword Form
Signature's +4, and the HUD's six places (H shows as many icons as the lane holds, so four on entering). Nothing else
reads the starting number: the burn (300 frames of dt a wolf after the 180-frame wait), the Wolf Signature's -1, the
Wolf SP1 (every wolf he has, 1..6), Sword Form at 0, K's two wolves on screen while the stock is above 0. With no
restore the four last 3 + 20 s of fighting time (six: 3 + 30). Its line: `W -- P1 enters Reawakening: 4 wolves (Wolf
Form; at most 6); after a 3 s wait one burns every 5 s.`; W's start line says `4 on entering it` and a new one follows
149's: `W -- 248: he enters Reawakening with 4 wolves (6 until this change); the most he holds stays 6 (SP2's +3, the
Sword Form Signature's +4).` No new site, no data.

**Every frame in form 2 (W2).** For a live Starrk in form 2, after the stub:
- when his action name (`+0x1370`) turns to one of these five, or from one to another (S's edge: the name changes a
  frame after the action serial), its change goes through ApplyWolfDelta:

  | Action | Wolves | Konpaku |
  |---|---|---|
  | `rev_atk_ex01_r` / `rev_atk_ex01_l` (the Wolf Signature, its right / left wolf) | −1 | |
  | `rev_sp_atk01_1` (the Wolf SP1) | every wolf he has, as he points (since 147; 077..146: −2 at its start) | |
  | `rev_sp_atk02` (SP2, either form) | +3 | |
  | `rev_atk_ex02` (the Sword Form Signature; `atk_ex02_1` on his last Konpaku changes nothing) | +4 | −1, never the last |

  A loss takes at most what is left (no automatic sacrifice) and restarts the burn: the burning wolf goes first, the
  next starts a fresh 5 s (since 149 a wait still running stays). A restore leaves the burn running (from 0 when he
  had none); since 149 one that adds wolves starts the 3 s wait before a fresh burn -- since 297 only one from none:
  SP2 with wolves leaves the burn as it is (the burning wolf burns on). Every other action (the SP1's
  start and its Sword variant, the other vanilla wolf moves, the Kikon) changes nothing. Since change 087 also the
  same one again straight out of itself (his 086 session, 23:06:54: an SP2 out of the SP2 before gave no wolves -- the
  name never changed): its action serial moves on under the same name; as the name follows the serial a frame later,
  it counts when the new serial has held two running frames (dt above 0) under that name (lane `+0x1A54` bit 27 marks
  the first; a frame of it is the name's lag into another action, which clears it).
- the burn: while he has a wolf, the frame's dt (FighterUpdate's, in frames: 1 a frame at full speed, less in a slow,
  0 while he is stopped) adds up in lane `+0x1A50`; at 300 (5 s) one wolf goes (ApplyWolfDelta, −1) and the next starts
  burning. With no wolves nothing burns. No time passes while his action is one of his cutscenes (its name starts
  `ct_`, `evo_ct_` or `rev_ct_`): the Reawakening's own above all -- `evo_ct_revolut`, 720 frames, whose `Revolut`
  component changes the form on its frame 55, so 665 of its frames are in form 2 --, his Kikon, his perfect hoho's,
  the stage breaks.

**The burn's 3 s wait (change 149).** The owner, 2026-11-06 23:06: "If possible, lets add a 3 second delay before wolf
stocks start the countdown/burn when he reawakens, when he uses SP2 to summon wolves, or when he sacrifices konpaku to
summon wolves." The burn lane (`+0x1A50`) has a range below 0: `-W_GRACE_N` (180, 3 s of dt at full speed) .. 0 is the
wait before the burn, counted up as the burn is (the frame's dt; none in his cutscenes nor his Wolf SP1), the burn going
on from 0 (`W -- P1's wolves start burning (the 3 s wait is over): 6 left, one every 5 s.`); a value below -180 or not a
number restarts it at 0, as a value out of range did. Entering Reawakening sets it (`w_enter`: after its cutscene, as
the burn was), and so does a restore that adds wolves (`w_move`: SP2's +3, the Sword Form Signature's +4 -- the top icon
is a new wolf: its 5 s after the wait; the stock full, no wolf added: no wait; since change 297 SP2 only when he had
none -- the owner, 2026-11-14: "Currently, Reawakening's SP2 restores the timer on a burning wolf stock back to full,
remove this. The wolf stock that is burning should continue to burn even when SP2 is activated.": with wolves the
burn lane stays as it is, a running wait included). A loss (the Wolf Signature's -1) keeps a
wait that is running (no wolf burns yet; 077..148 restarted the burn at 0 then too). Sword Form clears it. H's ember
(144) reads a value below 0 as no burn: the top icon whole.

**The Wolf SP1 sends every wolf (change 147).** The owner, 2026-11-05 20:45: "The wolf SP1 will be the same Camarada
like now, but instead of two wolves it will send all of Starrk's remaining wolves (on screen and in his stock) and deal
more or less damage depending on how many wolves he has when activating the ability."; his picks, 2026-11-06: the stock
count, "4000 base, +1000 per extra", "One big hit". Its start (`w_move`) takes nothing: it sets lane `+0x1A3C`
(`W_SENT`) to the wolves he has, 1..6 (1 when a burn took his last on its input's frame), clears Q's mark and says the
count; the data's six summons on Camarada's 24 read it (`NOW_UNIQUE_2`, the k-th asking for more than k − 1), and so
does Q's blast that hits. As he points -- his act's clock at `W_SP1_POINT` (24) or past it, or at once when the clock
cannot be read -- every wolf he has goes through one ApplyWolfDelta (`w_sp1`): Sword Form, so K's two wolves leave by
its rule out of Wolf Form as the first two summons appear on their spots -- once an SP1: the lane then holds the count
less 0.25 (n − 0.25: the summons' conditions and Q read the same n), so a stock put back at once (Training's option
refills it inside ApplyWolfDelta) is not taken again a frame later --, and only while the act his clock runs in is the
SP1's (`w_sp1_act`; a frame of his name's lag after an SP1 cut short takes nothing). Nothing burns while his action or
that act is the Wolf SP1 (`w_burn` gets dt 0; the act starts a frame before the name): the count he set off with is the
count he sends. Every Wolf SP1 now ends in Sword Form: V brings the swords back as it ends, and T's twirl after the Wolf
SP1 (143) follows whenever it ends into the idle. `+0x1A3C` is M's in Base (the counter's distance, written every frame
there); in form 2 it is W's: no stock code writes it (ApplyWolfDelta and KonpakuSacrifice write the `+0x1A30` block back
with `+0x1A3C` as it was), no data writes a unique lane there (pl033's only `AddUniqueVal` are the back steps', index
10; plcom has none), and no form-2 action read `NOW_UNIQUE_2` before 147; zeroed on entering Reawakening (`w_enter`),
inside the desync check's range.

| Lane | Holds (form 2) |
|---|---|
| `+0x1A38` | the stock (the game's), 0..6 |
| `+0x1A3C` | (147) the wolves his Wolf SP1 sends, 1..6 (a float; set at its start, less 0.25 once its wolves are taken, 0 from entering Reawakening): the data's `NOW_UNIQUE_2` |
| `+0x1A50` | the frames the burning wolf has burned, 0..300 (a float); since 149 -180..0 the 3 s wait before the burn |
| `+0x1A54` | bit 31 in one of the five at the last per-frame call, bits 28..30 which (0..4), bit 27 (087) the same one again a running frame ago, bits 16..26 (088) K's right wolf (W keeps them when it writes the lane), bits 0..15 his serial at its start |

In form 2 no stock code reads or writes `+0x1A50` / `+0x1A54` (forms 0 and 1's per-frame calls clear them, form 2's is
the stub, and the name table that set `+0x1A54` is off); AddUniqueVal indexes 5 / 6 would reach them, and neither
pl033's data nor plcom's uses those; zeroed when the fighter is set up; inside the desync check's range. Game state
only, the same on both machines; the plugin keeps nothing but log counts.

**Changes 152 and 154.** 152 (the owner, 2026-11-07 01:27: the howl "should start when the wolves start to run toward
the opponent"; his pick: "Starrk points later") held Camarada 72 frames before his point, so he pointed on his 96:
`W_SP1_POINT` 96 and `G_SP1_PT` 72 frames on with the clip's hold. 154 (his 02:22 test of it: "The hold is awkward. Just
have the howl be timed with the wolves beginning to run, and go back to the old animation. It is fine if the howl is
while Starrk is talking.") undid it: the plugin is 150's again, byte for byte -- `W_SP1_POINT` 24, 139's windows -- and
the howl posts with the six summons on his 24, as they start running (the voice banks keep 152's: no wait, +7 dB).

### Starrk's swords only in Sword Form (V, V1, with W2; changes 130, 131, 134, 136, 137)

The owner, 2026-11-05 02:58: "Remember, the swords are supposed to be removed from wolf form in the final product,
disappearing when wolf stock is active and re-appearing when wolf stock is gone and he is in sword form."

**The game.** A fighter's weapons are its `CModelAnim` children named `weapon0`..`weapon11`, and `WepVisible`'s row says
when each one shows; the rework's pl033 row (since 048): weapon 0 `pl033_wep00` (his sword) in Base or a special demo, 1
`pl033_wep01` (the guns) in form 1, 2 `pl033_wep02` (a wolf) never, 3 `pl033_wep03` (the swords) in form 2. The
evaluation `0x4AA2E0` (both fighter vtables' `+0x4A0`: this, out -- a byte per weapon, 12) answers from that row, the
form (`+0x1094`), the unique-technique and reiatsu-action bits and the special-demo byte (SpTransformChange's); the
update `0x4AA970` (`+0x4A8`) asks it and shows or hides each `weapon<i>` model -- except a model whose action has bound
it a visibility track of its own (a tmv: the action manager, `0x1408DF2A0`, sets the model's `+0x310` and clears it when
the next action binds none), which it shows whatever the answer, the track deciding. The game runs the update when one
of those inputs changes -- the Transform once it has written the new form (`0x4725F1`), SpTransformChange's start and
end (`0x472B30` / `0x473010`), the reiatsu action's start and end (`0x4A75D0`) --, every frame while the fighter's
action type is `0x12` (`0x490436`) and at a reset (`+0x3E8`, which applies the answer); not when an action or a cutscene
ends. Of Starrk's actions only three give the swords a visibility track, all cutscenes: `evo_ct_revolut` (the
Reawakening: `_demo_vis/pl033_ct_evolve_wp03` / `_wp03_1`, the swords from its frame 274 to its end, 720), `ct_evolve`
and `rev_ct_win` (the win). The others give them motions only (the form-2 Break cutscenes, the Sword Form moves), which
do not set `+0x310`.

**V1.** Both fighter vtables' `+0x4A0` → `v_eval`: the stock answer, then weapon 3 off for a live Starrk in form 2 with
a wolf (Wolf Form: the stock, lane `+0x1A38`, at least 1). So every update of the game's leaves his swords off in Wolf
Form -- except while their own visibility track is bound. Entering Reawakening, S2 gives him his wolves before the
Transform writes form 2, but the Transform's update (the cutscene's frame 55) shows the swords through
`evo_ct_revolut`'s track, and they are drawn from its frame 274 to its end; only V's update after the cutscene takes
them off. In Sword Form, Base and Gun Form the answer is the game's.

**V (at the end of W2's per-frame call).** For a live Starrk in form 2, after the moves and the burn, the game's own
update (his vtable's `+0x4A8`, while it holds the game's `0x4AA970`; otherwise one line, once, and nothing) runs:
- when the swords' state changes -- the stock crosses 0: a burn, the Wolf Signature (−1) or the Wolf SP1 (−2) taking the
  last wolves, SP2 (+3) or the Sword Form Signature (+4) from 0, or anything else that moved it since the last call;
- on the first call after one of his cutscenes (an action whose name starts `ct_`, `evo_ct_` or `rev_ct_`, as W's burn
  reads them), when he has a wolf -- the cutscene's track may have left the swords drawn -- or when the swords were off
  before it (the stock reached 0 in it or on that call: a Wolf Signature with his last wolf straight out of it, or the
  last burn, frozen in it, ending then; the review's SF1);
- once more on the call after that, when he has a wolf: by then the next action has unbound the cutscene's track (the
  name V reads follows the action a frame late, change 087; the second call does not depend on it).

Inside his cutscenes nothing is updated: they show what their own tracks show. A cutscene in Sword Form with Sword Form
after it is not followed by an update either (what it leaves is the game's, as before).

Presentation only: the evaluation's answer and the update change what is drawn, nothing the simulation reads (the
update's fader, fighter `+0x998`, brings back only models that were visible). V keeps two bytes per screen side (whether
his last call was in one of his cutscenes or the first after one; the swords' state it last saw outside them) that only
say when to ask for an update -- a missed or an extra one changes no game state, and none of it is in the desync check's
lanes.

**Since 131: the Reawakening.** Its cutscene, when it plays, comes before W2's first per-frame call (the owner's
2026-11-05 05:13 session: `first frame in Reawakening` 11 s after `enters Reawakening`), so V never saw it: its first
call took the swords off as a plain change (`swords go (Wolf Form: he has a wolf)`) and nothing checked them on the next
one. S2's entry call (`w_enter`) now counts as his cutscene (`v_enter`: `g_v_cut` = `V_CUT`), so the first call after
the entry updates the swords and the next one checks once more, as after his other cutscenes -- also when the training
menu switches the form without the cutscene (the first call on the entry's own frame; the lines still say "after his
cutscene").

**Since 134: the sword moves and the cutscenes' tracks.** The owner, 2026-11-05 07:47: "He currently doesn't have swords
in wolf form hoho follow-up, we should fix that to have them appear during it and disappear after if still in wolf form.
Same goes for Perfect Hoho, and his hakugeki animation." -- and at 08:27, on the Wolf Kikon: "Swords are visible in the
kikkon cutscene, but should remain visible in wolf form hakugeki/the attack that lands after hakugeki and triggers the
kikkon animation cutscene". He is in a sword move when the act his clock runs in (`[[f+0x448]+0x3B0]+0x60`, as J reads
it: current on an action's first frame), or else his action's name (`+0x1370`, as `a_act_is` reads it: a frame late),
starts with one of `V_PREFIX`: `rev_sp_step_atk` (the hoho follow-up: `00`, whose act is `rev_syunpo_in`, so by its
name, `01`, `02`, `02_1`), `rev_atk_lo03_d01` / `rev_atk_lo03_u01` (its last hit: `rev_combo` chains `02_1` into them on
a hit, and nothing else reaches them -- the independent review's find; a bare `rev_atk_lo03` would also take the wolf
light `rev_atk_lo03w`), `rev_syunpo_out_just` / `rev_syunpo_out_to_ct` (the Perfect Hoho and its way into its cutscene),
`rev_sp_overatk01` (Hakugeki: `_d`, `_d1`, `_u`, `_u1`, the act `rev_sp_overatk01`) and `rev_sp_break01_` (the Kikon's
attack: `_in`, `_charge`, `_loop`, `_maxout`, `_out`, its chain). V1 keeps the stock answer for weapon 3 in a sword
move; V's state is "off" only with a wolf and no sword move (`g_v_hid`), and a third byte per side (`g_v_mov`) keeps the
move it last saw, so its lines name it: `come out (Wolf Form: a sword move): the hoho follow-up` when one starts, `go
again (Wolf Form: the sword move is over): the hoho follow-up` when it ends with a wolf left. In Sword Form a sword move
changes nothing.

His cutscenes draw a cast of their own -- their `_demo_csv`'s `Cast00` loads his body, face, hair and weapon models, the
swords `pl033_wep03_00_00` among them -- which V1 does not reach: the owner saw the swords in the Wolf Kikon's cutscene
though V1 answers off in Wolf Form. Only a cutscene's own tracks hide its swords. The data now binds them a visibility
track that keeps them off in the Reawakening's cutscene (`evo_ct_revolut`: `pl033_evo_ct_revolut_wp03_off` /
`_wp03_1_off` in place of the Awakening's `pl033_ct_evolve_wp03` / `_1`, which showed them from its frame 270) and in
the Wolf Kikon's (`rev_ct_sp_break01`: none before), in the cutscene packages' own acts and `_demo_vis` and in the
tactpkg's acts. The Kikon's max-charge cut-in (`rev_ct_sp_break01_maxout`, between the charge and the maxout attack)
keeps its swords: it is part of the attack.

A cutscene's track can also leave the fighter's own swords off whatever the stock says -- his last wolf can burn out in
the Kikon's attack, where the swords are out and no update runs, and its cutscene's track then keeps them off: 130's
rule (an update after a cutscene only with a wolf, or when they were off before it) would have left them off in Sword
Form. So the first call after any cutscene of his now updates them in every state (`show (Sword Form) after his
cutscene`, `show (Wolf Form: a sword move) after his cutscene: ...`), and the next call checks once more in every state
too (`show (...): checked once more, the frame after his cutscene`); a cutscene in Sword Form is now followed by those
two updates. V tells his cutscene by the act his clock runs in (`v_cutscene`; `w_cutscene`'s name when that act is not
readable), so it sees one end on the frame the next act starts -- the frame its track is unbound -- and updates then: by
the name, a frame later, that frame drew the swords (the review's second find), and after the max-charge cut-in the
maxout attack's first frame would have hidden them. V logs up to 400 lines a session (130: 200).

**Since 136: the Wolf SP1.** The owner, 2026-11-05 07:47, his test of 129: "The animation looks good. Just needs
adjustment to the hands now that the swords are gone."; his pick at 08:22: a pointing hand where he points. Camarada
(his Wolf SP1, `rev_sp_atk01_1`) now has open hands and points with the index -- no grip --, so the swords must not show
in it: its -2 takes the last wolves on its first frames when he has one or two (W, on the frame his action's name turns
to it; a burn on the frame before, its act's first, can take the last one too -- not later: any loss restarts the burn,
and its 300 frames outlast the SP1); 135's V would bring them back there, into his now-open hands. V1 now answers off
for weapon 3 while a live Starrk in form 2 is in it, whatever the stock, and V's state is off in it too (`v_sp1`: the
act his clock runs in is `rev_sp_atk01_1` -- at once --, or else, unless that act is one of his sword moves, his
action's name is -- a frame late, and through a hit stop, which does not refresh it --; the whole name: `rev_sp_atk01`
and Sword Form's `rev_sp_atk01_2` are others). So they come back when it ends (`come back (Sword Form: no wolf left)`,
with B's burst), a frame after its act ends (the name's lag, as after a sword move; hit out of it, after the hit stop).
A sword move straight out of it shows its swords on its first frame, as in 135 (its act decides: the independent
review). Should the SP1 ever start with no wolf (a burn on its input's frame), they go with it: `go (the Wolf SP1:
Camarada's open hands)` (`V_WHY` 10, with the burst).

**Since 137: a sword move's end.** The owner, 2026-11-05 12:11, his test of 134: "At the end of all of these things,
hoho follow up etc, the swords remain while standing. They don't disappear until you walk." A sword move's clip runs
long past the frame he can act again (Hakugeki 221 frames, its CancelTiming 84; the hoho follow-up's `01` 191 / 40, `02`
131 / 96, its last hit 201 / 75; the Perfect Hoho's attack 191 / 24; the Kikon's maxout 211 / 60), and V kept the swords
while the act his clock runs in, or else his action's name, named the move -- to the clip's end or his next input. A
sword move is now over once its CancelTiming is open (`v_cancel_open`): the status block's byte `[f+0xBB0]+0x6A0`, which
CancelTiming's enter (`0x3A6420`) sets (`0x3A65CC`; under `mind_leep` a job that checks the action serial sets it later,
`0x3E00E6`) and only its exit (`0x3A6770`) clears (`0x3A6816`; the block's constructor zeroes it too) -- main's
`framedata.dll` reads it for Recovery. The action start (`0x1408DF2A0`) ends the old action's components (`0x1408EBDE0`,
CancelTiming's exit among them) and sets the new act's clock to 0 (the independent review), so the byte never carries
into the next move; V reads it from his act's frame `V_CT_FROM` (8) on besides (`a3_clock`): every sword move's
CancelTiming opens on 24 or later. So the swords go (`go again (Wolf Form: the sword move is over)`, with B's burst) on
that frame; a part chained before it (the hoho follow-up's, Hakugeki into the Kikon) keeps them, and the parts with no
CancelTiming (`rev_sp_step_atk00`, `02_1`, the Kikon's `_in` / `_charge` / `_loop` / `_out`) keep them to their act's
end, as before. His action's name a frame late now counts only under the hoho's act (`rev_syunpo_in`) and only as
`rev_sp_step_atk00` (`v_is`: the whole name), the follow-up's flash step, which plays the hoho's act: any other name
would find the move again on the next action's first frame -- after its CancelTiming had taken them away, or in the hoho
he cancelled it into (until 136 the swords stayed a frame into it).

**Since 137: his cutscenes keep the swords.** "Swords aren't present in the perfect hoho animation." / "Wolf kikon can
keep the swords, so revert that change." / "Those animations, perfect hoho stage break win pose etc. can keep the
swords." 134 took his cutscenes for a cast of their own that V1 does not reach (above); the Perfect Hoho's counter
(`rev_ct_syunpo_out_just`) drew no swords in his test though its package's cast loads them, so V1's answer reaches that
one at least. V1 now keeps the stock answer in his own cutscenes (`v_keeps`: the act his clock runs in -- his action's
name when it is not readable -- starts `rev_ct_`, but not `rev_ct_guard*`, guarding another's Break, nor one holding
`_dam`, another's Perfect Hoho or a stage break he takes: the independent review; for a live Starrk in form 2 only, the
SP1's rule included), and V's state is never off in one: a call in it while they are off updates them -- `show (his
cutscene keeps them)` (`V_WHY` 11, no burst), as a rule on its first frame; while his `+0x4A8` is another's, on the
first call after it is the game's again --, and after it the two updates as before (`go again (Wolf Form) after his
cutscene` and once more; into the Perfect Hoho's attack `show (Wolf Form: a sword move) after his cutscene: the Perfect
Hoho`). In the cutscenes where he takes another's nothing changes (as 136: off in Wolf Form, the two updates after
them). The Reawakening's is not one of his own either: `evo_ct_revolut` keeps them off through its own track (the track
deciding whatever the answer), and its `evo_ct_revolut_rev`, which binds none, keeps V1's off answer (the review); the
Wolf Kikon's binds none again (the data).

### The swords' blue burst (B, with V; change 135)

The owner, 2026-11-05 07:47 (his test of 130): "We need to add in a disappear and reappear effect to the swords"; his
pick at 08:22: the wolves' blue burst (`P033_Wolf_00`, the puff his wolves vanish in) on each sword. B writes no exe
site. When V updates the swords outside his cutscenes -- `come back` (no wolf left), `go` (a wolf), `come out` (a sword
move in Wolf Form), `go again` (it is over; `V_WHY` 0, 1, 4, 5; since 136 also `go` for the Wolf SP1, 10) -- and the
update ran (`v_apply` now answers 1 when it did), `b_burst` plays the data's `rev_sword_burst` (`3_rev_rev_sword_burst`,
which no combo node or action plays; its motion names no act, as the stock `dam_neckbind_*` entries do): two
`Effect_OneShot` defs, the struck wolf's puff (`start_trigger` `4:T04_Ev_Appear`, its draw settings) with `bind_comp`
`weapon3_0` / `weapon3_1`, `bind_joint` `blade02` (the sword's middle: the model's joints run from `bottom`, -0.24 m,
through the grip to `blade05` at 1.10 m; `blade02` at 0.45 m), `scl` 0.7, `bind_follow_scl` 0. V's updates after his
cutscenes (`V_WHY` 2, 3, 6..9) play none, nor does 137's update in one (`show (his cutscene keeps them)`, 11).

A def is played exactly as the engine plays one -- its Effect_OneShot handler, CAppActionEvent slot 77 (`0x3A2D60`) --
and as main's `rapidreverse.dll` plays the Reverse's pop: the def's owner alive (the event's owner handle at `+0x1D0`:
its control, `+0x210`, a use count at `+8` above 0), then slot 97 (`+0x308`, `0x3A3610`, the effect request: `eff_name`,
the triggers, `bind_comp` / `bind_joint`, `pos` / `rot` / `scl`, the follow flags, through `0x973A30`) with (event, out,
def, 0: a one-shot, start); the weak reference it hands back (`out+0x40`) is let go at once, as the handler does, and
the effect system keeps the effect to its end. The start is the handler's: the def's own start (`+0x20`, 0 here) plus
the owner's offset (`[[+0x1F0]+0x258]+0x30`) when the action clock (`[[event+0x368]+0x3B0]+0x230`) reads exactly 0 --
the effect's instance time, which the effect system's time sync fast-forwards to (the independent review's find: passing
the clock itself could skip the puff). The defs come from the engine's own lookup by action name (`0x434840`:
`rev_sword_burst_act`, then `rev_sword_burst`, the name as the engine's short string), only once his action table is
made (`+0x7E0`, R1's test: the lookup would make it), every def of the entry (`[+0x80, +0x88)`, `0xA0` bytes each, R1's
layout) named `Effect_OneShot`. His action event is kept by the fighter set-up (`0x461DE0` -> `0x4396D0`) in his holder
at `+0x618`; B reads it as the engine's own accessor (`0x4AB550`) does -- made (`+0x678`), alive (its control `+0x670`,
a use count at `+8` above 0) -- and uses it only when the pointer's three copies agree (`+0x620`, `+0x628`, `+0x650`),
its vtable is CAppActionEvent's (`0x1459FE8`) and its fighter (`+0x500`) is him.

Presentation only: an effect request draws, nothing the simulation reads, and B keeps no state but its log's count and
which warnings it said. V's bytes are DLL state, so a frame the game played twice (a rollback re-run; the stock netcode
plays each frame once, in lockstep) could burst twice: cosmetic. B's checks at start -- the vtable's slot 97 the spawn,
the lookup's 17 and the spawn's 21 first bytes -- are optional: when they fail B is off (logged) and everything else
goes on; at each burst slot 97 must still be the spawn. Slot 77, the handler B imitates, is not checked: B never calls
it, and another plugin may hook it.

### His hands open while his swords are off (G, G1, with V and W2; change 139)

The owner, 2026-11-05 12:11, answering 135's question whether his other Wolf Form moves -- whose hands still grip the
hidden swords -- should open them too: "Yes, open hands there too." His Wolf Form moves play Sword Form's clips (the
idle, the walk and run, the dash, the steps, the guard, the hits he takes ...), so the hands open at run time, not in
the clips.

**Where.** A model component (`CModel`, vtable `0x14AD1D0`; a fighter's at `+0x370`, its ComponentPtr at `+0x350`, as
N's minions have it) updates once a frame (`0x8D7090`, from CModelAnim's `0x8F24D0`): the animation's local pose, then
its game instance's (`+0x2B0`, a CTmd2Instance) matrix update -- vtable `+0x50`, `0xA04DB0`, which its render copy
(`+0x390`, a CBufferTmd2Instance filled from the game instance's palette) shares --, then its pose post-processors, and
the update again when one changed the pose. The update composes, from the local pose (`+0x78`, else `+0x68`: a 64-byte
matrix an entry; `+0x70`: a joint's entry, none when below 0 or not below the count), each joint's world matrix
(`+0x60`, 64 bytes a joint, row-major with the translation in the 4th column) as its parent's x its local -- the local's
translation plus the joint's bind translation, a pre-matrix first for the joints the model data names (`+0x188`, indexed
by `+0x180`) --, and the skinning palette from them. The model data (the instance's `+0x18`, its `+0x08`) holds the
joint count (`+0x414`) and table (`+0xB8`, 24 bytes a joint: `+0` the name's hash, the engine's length-seeded CRC-32;
`+4` the bind translation; `+0x10` the parent). The instance's setter (vtable `+0xB8`, `0xA054E0`) writes one joint's
world matrix and its palette entry, as the game sets a joint. An act's animation starts by cross-fading from the pose
the last one left, over the act's `fusion_frame` (the Wolf SP1's 5, the idle's 30): the local pose the update reads is
that blend.

**What.** G1 puts `g_update` in both classes' `+0x50`: every model's update passes through it, the game's own first.
Then, only for the instance W2 saw as his (G: after V at the end of W2's per-frame call, his model component's `+0x2B0`,
of a class G knows, and its model data; let go when its model data is no longer that one -- another model at that
address --, when the other side's record takes the instance, or after `G_AGE_MAX` (8) of its updates without W2 seeing
him), it draws his two hands' 17 joints again (the 15 finger joints and the palm's two helpers, `hand_?_AS00` / `AS01`;
by their name hashes in the joint table, the hands too, the 36 found again whenever a cached one's index or hash no
longer fits): each joint's local from the local pose exactly as the update composes it -- checked, for all 34, against
the update's own world matrix before anything is written (any element off by more than `G_TOL`, 0.002, a parent not the
one G expects, or a joint the update gives a pre-matrix: G writes nothing and says why once) --, its turn drawn toward
the open hand's by the hand's weight (the nlerp of the two quaternions, the open hand's sign taken toward the clip's;
the lengths and translation kept), its world matrix from its parent's (the hand's as the update left it, or the joint G
just drew), written through the setter. The open hand (`G_J`'s quaternions, `scripts/g139_targets.py`): the Wolf idle's
grip -- most of his Wolf clips'; the Wolf lights, heavy, SFA and dash light play the story idle, whose hands are looser,
and take the same open hand -- brought toward the straight hand by the nlerp from the identity until 136's part is left
(the thumb 0.35, the index 0.22, the middle 0.28, the ring 0.34, the little finger 0.40, the helpers 0.30); at weight 1
it is drawn whatever the clip holds, so no cross-fade between his clips shows. The weight: up by 1/6 a frame while V has
his swords off (`g_v_hid`), down by 1/3 while they show; each hand's the same, but 0 in his Wolf SP1 (its act
`rev_sp_atk01_1`) while Camarada points (`G_SP1_PT`, by the act's frame: the left from 5 to 44, the right from 46 to 126
-- hands139's windows, inside which the clip takes the hand from G's open hand into the point and back), and rising by
at most 0.2 a frame (`G_HW_RISE`), so a point cut short (hit out of the SP1) opens over 5 frames, as the next act's
cross-fade does. G covers the act's cross-fade in and its end, whose clip holds the grip for the Sword Form exit. G
draws nothing in a cutscene (V's `V_CUT`: its own hands), while the weight goes on following the swords. Nothing of the
simulation reads a finger: G changes only the look, keeps nothing in the lanes, and calls nothing but the game's update
and setter.

### The twirl: his swords come back while he stands idle (T, with W2, V and B; change 140)

The owner, 2026-11-05, on the swords' reappear animation: at 08:22 only from neutral (a flourish when he stands idle,
none in a move); at 12:11 "either b or c, depending on the soul resurreccion gifs you send"; at 15:27 "lets try c1's
twirl first".

**What.** When his last wolf burns out (W's burn takes the stock from 1 to 0) while he stands in the Sword idle's loop,
W2 -- at the end of its per-frame call, after V has brought the swords back with B's burst and after G -- plays the
data's `rev_ntrl_twirl`: the act `3_rev\ntrl\rev_ntrl_twirl`, clip `pl033_evo_ntrl_twirl` (97 frames: the idle loop's
last 97, `pl033_evo_ntrl00`'s 354..450, with his right arm and sword in Soul Resurrección's idle twirl, its motion 0's
frames 52..100), cross-faded in over 8 frames; on its end the act's own next plays `rev_ntrl_loop`, as `rev_ntrl_in`'s
does (its frame 450 is the loop's first pose, 100).

**How.** The game's own play: his vtable's `+0x220` (`0x907080`, L's thunk: his act manager's `+0x240`,
CAppActManager::Play `0x539490`), as an act's next plays on its end and as the game plays actions on a fighter inside
FighterUpdate. W2 runs after his inputs (ThinkAndAct) in the same FighterUpdate, so an action his input started on this
frame has already changed the act and no twirl plays. Play does what every play in the idle's chain does (`rev_ntrl_in`
-> `rev_ntrl_loop`): it counts the play (his action serial `+0x918`, the act manager's own count `+0x594`), changes the
act and its components (the twirl's entry has none) and runs the post-play notice -- his model parts, head and weapons'
update (V1 answers swords on at stock 0) --, which changes his type (`+0xFA0`) only for its own table's names
(`ntrl_in`, `ntrl_loop`, `landing`, the damage loops; the name with its form's prefix off, `ntrl_twirl`) and the names
an extra action package added: neither, so his type stays the idle's 0. On the twirl's end `rev_ntrl_loop`'s play runs
the type setter's 0 -> 0 path again (`+0x1350` 0, the input-buffer arm cleared, the turn rates 0), as from
`rev_ntrl_in`.

**As the idle for the game** (the engine research in `tools/b140/review/`): what he may do is chosen by his type (0:
every idle command, from the twirl's first frame), the CancelTiming bytes and the combo graph's node -- the twirl
changes none of them. Every test of his action's or act's name found answers for `rev_ntrl_twirl` as for `rev_ntrl_loop`
(the review's list: Play's `sp_over` / `sp_break` / `boost` / `evolve_start`, the post-play notice's `atk` / `guard` /
`dash` / `step` / `dodge` / `return` / `fall` and damage names, `ct_start_out`, `sp_break02`, the guard path's
`guard_in` / `return`, the walk and run gate's `_out` / `_turn`, the counter's `atk`, the idle branch's `ntrl`; the
`_loop` tests sit in attack, charge, dash or AI contexts); the CPU's idle test (`ntrl`, and the act's clock above 10)
sees its first 10 frames as the idle starting, as at every start of the idle and every wrap of its loop. A counter hit
by one grab reads his previous type (`+0x1350`): the burn-out's twirl plays only with it 0, as the loop has it, so the
loop again on its end leaves it as it was. (143's twirl, after the Wolf SP1, does not ask it: below.) Its tadj entry has
no component (plcom's `rev_ntrl_loop` has none); its clip moves no root (the body is the idle loop's, but for the right
arm and the sword). His one hurt volume is a capsule on his root joint `ido` -- per the census of the shipped
CharaAttackHitColl (`chara_attack_hit`: every pl row `ido`; the file is not in the branch), built once by
CharaStatusInit (`0x462E50`, through `0x464920`) --, and the arm and the sword hang under `thorax`; the idle's body
turns only as its type gives (slot 108's rate `+0x904`: 0 for type 0; only the head looks round) -- the twirl moves
neither (`tools/b140/review/re140b_report.md`).

**When** (all game state, the same on both machines: the stock netcode is input lockstep, and the action is in Online
Training's desync check): the stock reached 0 in this call (it was 1 or more as the call began); the act his clock runs
in is `rev_ntrl_loop` (v_act -- `rev_ntrl_in`, the idle's first 100 frames after a move or a walk, holds the previous
type: no burn-out twirl there); dt above 0; his type and the type before it 0; FighterUpdate's stop bytes (`+0x9A8`,
`+0x9A9`) 0; the input consumer's own gates open (his Konpaku `+0x10C0` above 0, `+0x1128` 0, the scene's input byte
`[+0x560]+0x132` set); his vtable's `+0x220` the game's thunk, his act manager (`[+0x448]`) a CAppActManager whose
`+0x240` is the game's Play; his action table made (`+0x7E0`) and holding `rev_ntrl_twirl` (the game's lookup
`0x434840`, as B uses it: an unknown name would leave the act but still count a play). T keeps no state but its log's
counts; its log-only notes (which warnings were said; since 143, the SP1 end whose reason was said) decide nothing; at
run time a play slot or act manager not the game's skips the twirl, as L skips a wolf's play.

**The checks at the start** -- all or nothing, with the rest (T plays an action, the simulation: a machine with the
rework but not T would play another game; the review's M4): L's thunk (L's own check); Play's first bytes and
CAppActManager's vtable (`0x14709F0`) `+0x240`; both fighter vtables' `+0x220` (the thunk) and `+0x2E0` (`0x4312C0`, the
scene byte's accessor, by its bytes); the action lookup's first bytes (B's signature; T keeps its own pointer, so B's
optional state decides nothing); the input consumer's three gates (`0x421984`) and the type setter's write of the
previous type (`0x4A9A42`), by their bytes: the offsets T reads. Both exes (Clean_EXE and the installed one) hold the
same bytes there. T writes no byte of the exe, so it has no site and no claim; checked against main at `d8c9283`: no
claim covers Play, the slots or the bytes T reads -- main's `rapidreverse_plugin.c` reads the same gates
(`0x421984..0x4219AA`), `studio_plugin.c` names Play (`0x539490`) for the Studio, `pl017_plugin.c` measured `+0x2E0` =
`0x4312C0`.

**After the Wolf SP1** (change 143; the owner, 2026-11-05 21:35, testing 140: "The twirl should appear after Wolf SP1
wolf stock runs out but it doesnt, so that would be a good addition."). When his Wolf SP1 has taken his last wolves (its
-2, or a wolf burning out in it), V keeps the swords off through it and brings them back as it ends; its act's next is
`rev_ntrl_in` (the tact's `next_name`), and a twirl now plays there, in `rev_ntrl_in`'s place: the data's
`rev_ntrl_twirl2` -- the act `3_rev\ntrl\rev_ntrl_twirl2` (clip `pl033_evo_ntrl_twirl2`: 141's twirl over the idle's
settling-in, `pl033_evo_ntrl00`'s frames 0..96, the body `rev_ntrl_in` shows; fusion 8; next `rev_ntrl_loop`) and the
action `3_rev_ntrl_rev_ntrl_twirl2` (`rev_ntrl_in`'s two sounds: the cloth foley on 1.7, the settling footstep on 51.8).
Why a second act (the independent review of 143's first build, which played 140's): Camarada's last frame is exactly the
idle's frame 0, where `rev_ntrl_in` starts, and its clip steps the right foot about 20 cm into the stance over its
frames 10..40; 140's twirl starts on the loop's frame 354, up to 21 cm away, and its 8-frame fade would have done that
settling-in in 8 frames. The second act starts on the pose he stands in and steps as `rev_ntrl_in` does; the twirling
sword stays at least 9.5 cm clear of his body. When: a W2 call with no wolf as it begins and as it ends (the burn-out
rule wants the stock to go in the call); the act his clock runs in exactly `rev_ntrl_in`, on its frames 1..3
(`T_IN_FIRST`..`T_IN_LATE`: past its RotateLock, 0..0.42 -- a no-op after the SP1, which locks nothing --, and early
enough that the loop -- the twirl's next, 96 frames on: its act ends on its clip's last frame -- plays 1..3 frames
before `rev_ntrl_in`'s own 100 would have it); the action right after the Wolf SP1 -- W's lane `+0x1A54` names the Wolf
SP1 as the last of the five he was in (bits 28..30, kept when he leaves it: W clears only `W_IN` / `W_AGAIN`), `W_IN`
clear (W and V, earlier in the call, have seen his name leave the SP1, and V has brought the swords back), and the
serial it recorded at its start (bits 0..15) is one below his own now, so a hit, a move or a step in between (each one
more play) gives none --; then the gates above (`t_gates`) but for the type before it, the table asked for
`rev_ntrl_twirl2` (reason 9): `rev_ntrl_in`'s play set his type to the idle's (0) and kept the SP1's as the type before
it (`+0x1350`), which only the loop's play turns to 0 -- 1..3 frames sooner than after `rev_ntrl_in`: the one grab's
counter-hit test that reads it sees the same type until then. What `rev_ntrl_in` would have done and the twirl does not:
its RotateLock (above); its two sounds are the twirl's own, from the twirl's start (when T plays it past `rev_ntrl_in`'s
1.69 -- a dt below 1, a stop that clears, his name a frame late -- the twirl's cloth foley follows `rev_ntrl_in`'s own,
a frame or two apart: cosmetic and rare); the CPU's idle test (`ntrl`, its clock above 10) starts again, 1..3 frames
later. All game state, as before (`t_sp1_end` reads W's lane, the serial, the act and its clock). A reason not to (his
type, a stop, dt 0, the gates; T_WHY 7 for the type, 9 for the table) is said once per SP1 end, as "no twirl yet" (a
stop or dt 0 may still let it play within the window; a log-only note of its serial, cleared on entering Reawakening);
the once-a-session reasons (5, 6, 9) are marked only as their line is said; the stock going in his Wolf SP1 itself now
says the twirl may come as it ends (T_WHY 8) instead of "he was not standing in the idle's loop". The Wolf Signature
taking his last wolf still gives no twirl (not asked). The lines: `T -- P1's Wolf SP1 took his last wolves: the twirl as
it ends into the idle (his act rev_ntrl_twirl2, serial ..., type 0, the type before it ...).`, or `... and ends into
rev_ntrl_in: no twirl yet (...)`; at the start `T -- 143: also as his Wolf SP1 ends into the idle ...`.

**Why no twirl came (change 144, log only).** The owner, 2026-11-06 01:42, testing 143: no twirl after the Wolf SP1 --
in his log the SP1's line said it may come (`T_WHY` 8), and nothing followed as it ended -- and "We can worry about
twirl later in animation pass." So T now says what `t_sp1_end` looked at when it said no: in a W2 call with no wolf as
it began and as it ends, W's lane naming the Wolf SP1 as the last of the five and his act no longer the SP1's (nor
`rev_ntrl_in` before its frame 1: the window not open yet), the first 4 such frames of each SP1 (keyed by the serial it
started with) give his act and its clock, dt, `W_IN`, the SP1's serial (+1) and his own, his type and the type before it
-- while his serial is at most 8 plays past the SP1's start. None once the SP1's twirl played; at most 40 such lines a
session, their own count, so T's 200 stay for its own lines (the review's N2). After an SP1 that left him wolves the
frames are those after his last wolf went later (the lines say only what is so: no wolf, out of the SP1). Its notes (the
SP1 looked at, the frames said) are log only, cleared on entering Reawakening; they decide nothing.

### The Kikon block: Lilynette steps in (X, with A4's update, W2, W and T; changes 145 and 326)

The owner, 2026-11-05 20:35: "I also want to add a "kikon" block/denial to reawakening, much like Yhwach's almighty.";
20:45: "For the kikon block, the idea is that if Starrk has 2 or more konpaku in Reawakening and an opponent lands a
kikon move that will kill him, Lilynette sacrifices herself to protect him, leaving him with 1 konpaku and no ability to
summon wolves any more. Similar to a "weakened" state, Starrk will be only in sword form, and his SP2 will change after
the kikon block so he can no longer go into wolf form."; 20:55: "After the block, SP2 will become a different move."
(which move: his call, later -- until then SP2 is the move it is, with no wolves).

**The Almighty.** The game's own denial is Yhwach's (`tools/b145/research145.md`): his poll (`0x537990`) asks `0x516CE0`
-- form 2, the Almighty unused, the rival stopped (`+0x9A8`: the rival's Kikon cutscene plays) in an act whose key
(`0x8E1330`: the act manager's act's `+0x60`) has `sp_break` and none of `maxout`, `in`, `charge`, `loop` (the
cinematic, not the flash, start, charge or loop); then a task writes his protect bases -1 on lists 1 and 0 every frame
(both fighter vtables' `+0x290`, `0x430BA0`): list 1 covered, a hit takes the avoid path and its attacker does not count
it; list 0 covered, the protected path. A hit checks his masks (`+0x5B8`: each list's base OR its Protect entries),
which his vtable's `+0x378` (`0x4358C0`) rebuilds -- the game calls it in UpdateInput on a moving tick (or a demo's),
after a Protect component and right after its own base write (`0x47A1E9`). When the rival's stop byte clears while his
key still has `sp_break` -- the cinematic over, its soul hit 0..15 frames on -- it cuts the rival and then him to
neutral through their vtables' `+0x400` (`0x477D30`, the action resolver's entry: type 0 and an empty name resolve to
the form's `ntrl_in`) and sends him into `rev_ct_reset` the same way with its name (its ComboStart 600 and CancelTiming
600..-1 keep his input out); 5 s on, both bases 0 and Heal (`0x4AFB70`) to his maximum. If the rival leaves the Kikon
another way, both bases 0 and nothing is spent. The stop setter (`0x4312E0`) writes list 0's base -9 as a fighter stops
and 0 as he resumes; in a match only the Kikon counters write list 1. The game's finish test (`0x6C735F`, the
cinematic's `KikonAftrAtt_Finish`): the attacker's Kikon number (`+0x1320`) not below the victim's Konpaku (`+0x10C0`).
Online, main's `almighty.dll` (2026-10-24) fixed a second task that released the protection in the cut frame -- a soul
hit already open in it landed: the protection must outlast the cut.

**X.** The same, with the owner's conditions, from A4's update (both fighter vtables' `+0x128`, FighterUpdate: every
tick, the cutscene's too at dt 0) and W2's call (form 2's per-frame slot), for a live Starrk in form 2:
- **Armed** (`x_tick`, before his FighterUpdate): X not used yet, his Konpaku 2 or more, his rival stopped in a Kikon's
  cinematic (0x516CE0's test; an SP move's cutscene destroys no Konpaku) while his own act is not one of his own Kikon's
  (a `3_rev\` key with `sp_break`: then the rival is its victim -- a victim's act such as plcom's
  `pl029_ct_sp_break01_en` passes the cinematic's test), and the finish test true. From then on, while X holds them, his
  protect bases are -1 on lists 1 and 0 and his masks rebuilt from them (his `+0x378`, when it is the stock `0x4358C0`),
  before and after each of his FighterUpdates (the stop setter's 0 on list 0 as he resumes comes inside it). A lethal
  Kikon it does not deny (fewer than 2 Konpaku, X spent) and a Kikon that is not his last are said once.
- **The block** (`x_tick`): when the rival's stop byte clears while his key still has `sp_break`, the rival and he go to
  neutral as the Almighty cuts them, then he is sent into the data's `rev_kikon_block` the way the Almighty sends Yhwach
  into `rev_ct_reset` (his `+0x400` with its name, when his table has it): `rev_ntrl_in`'s act, whose SummonMinion (its
  frame 1) brings Lilynette (`minion01`) 1.2 m in front of him into `minion01\lily_gone` -- `lily_blown`'s stagger, gone
  on its 40 in the wolves' blue fade -- and whose ComboStart and CancelTiming on 45 (`atk_dx01`'s pair, as
  `rev_ct_reset`'s 600) keep his input out until she is gone (placeholders for the animation pass). If his `+0x400` or
  the table is not the game's he is cut all the same, without it (one line says so; it also gives his type after the
  request). When the rival leaves the Kikon another way (his own stop byte clear too), or is gone, X lets go: both bases
  0, X not spent.
- **Its cost** (`x_apply`, W2's next call, before W's own): Heal to his maximum (as the Almighty's last task; Heal
  refuses at 0 Konpaku or with `+0x1128` set), then one ApplyWolfDelta takes every wolf and all his Konpaku but one
  (KonpakuSacrifice: the HUD's Konpaku) -- 1 Konpaku, no wolves: Sword Form by the data's wolf-count routes; the wolves
  leave (K), the swords come in their burst (V, B). T's burn-out rule is not asked on that call.
- **The hold**: the protection holds 60 moving ticks after the cut (`X_HOLD_N`; a soul hit lands within 15 of the
  cinematic's end, a projectile already in flight within a second), whatever he does -- his own input can end
  `rev_kikon_block` only from its 45 -- and while he is stopped; then both bases 0, as the Almighty's last task. (145's
  first build let go as `rev_kikon_block` ended, which a held direction could make the cut frame itself: the independent
  review's S1.) Since 164 a tick while his act is the block's cinematic (`rev_ct_block`: `x_in_cine`, the act's name
  after its key's last backslash, as the log reads it) is not counted: the hold is the cinematic (5.8 s since 164) and
  60 moving ticks after it. Game state only, the same on both machines.
- **Weakened** from then on: W gives no wolves for SP2 (+3) or the Sword Form Signature (+4 and a Konpaku) -- no wolf
  comes back; their lines say so.

**Change 235: his SP2 after the block.** The owner, 2026-11-11 (his list of six): "5. Starrk's SP2 after a kikon block
will become a new move called "Lilinette... I Can Still Fight." [...]" The move is data -- the action
`3_rev_attack_rev_sp_atk02_x`, its act and clip `pl033_rev_sp_atk02_x`: the Wolf SP2's first 30 frames with the game's
unblockable cue, Base's SFA's sonido and warp (1.7 m in front of the opponent, no distance limit), Sword heavy 2's
frames 20..30 with one hit of 2000, unblockable (`add_element` `ガード無効`), Gun Form's full-charge SFA's kneel (`のけぞり大`,
push 0.1) for 80 frames, `base_damage_rate` 1.0 and `damage_guarantee` 1000, then heavy 2's frames 31..44 (the spin's
end, no hit); the README's "Since change 235". It is reached through two new nodes of `rev_combo`, `sp_atk02_x`
(`194`, `195`): the two SP2 nodes (109 from neutral, 179 after a hit or a block) copied with `unique_combo` 34 and
listed before them in their parents' nexts. W1's stub answers 34 true when he is in form 2 and X's state is done --
lane `+0x1A24`'s bits 0..1 are 3, which only the block sets and only W's entry into Reawakening clears -- and then as
the handler answers 20 (the SP gauge covers the node's `reiryoku_cost`, 100: two bars, as the SP2's own), the path 29
takes; else false, and the graph goes on to the SP2's own node, as before the block. 34 reads the lane and the form
and writes nothing: game state only, the same on both machines. The SP menu's name for it is Z2's (230).

**Change 237: no SP2 in his combos after the block.** The owner, 2026-11-12: "[...] Also, SP2 should not be usable
mid-combo, only to start a combo. [...]" 235's combo copy of the SP2 (node 195, `sp_atk02_x` after a hit or a block)
is gone from `rev_combo`, its parents' nexts as before 235; the SP2's own node there (179) now asks `unique_combo` 35,
which W1's stub answers true when he is in form 2 and X's state is NOT done (lane `+0x1A24`'s bits 0..1 not 3: before
the block), and then as for 20 (the SP gauge) -- the same code as 34's with the one test turned (`xor cl,al`: al is 0
for 34, 1 for 35); else false, and with nothing after it in the graph, no SP2. Before the block his SP2 in combos is
as it was; from neutral, 194 (34) before 109 as 235 made them. 35 reads the lane and the form and writes nothing (cl,
eax and ecx only; dl as the handler left it). The move itself (10 frames more of startup, the cue between the SP2's
sounds and the sonido, its last frame held and a turn back to idle) is data: the README's "Since change 237".

**Change 239: his SP2 after the block only starts a combo.** The owner, 2026-11-12, his test of 237: "2. The post-kikon
block SP2 looks better, but can still be used mid-combo. Revert the combo fix from last change, and maybe trying to
treat it similar to Yhwach's SFA will fix this." His log of 237 (01:44 to 02:09): the move never came from a combo node
-- 237's table has none after the block -- but on the very frame the move before it ended (heavy 2, the Signature, the
Reverse, a blocked light: its CancelTiming, where `ComboStart`'s AfterComboReset puts the start nodes back), with the
opponent still in its hit or block stun (`rev_dam_parry`, `rev_dam_parry_blown_in`, `rev_guard_hit`); its opening slows
them, so it connected. Yhwach's SFA is set the same way in the data (its `start_hi03` and the grab chain only;
`unique_combo` 2, his Kaiser level) -- it does not slow the opponent, so it never links. W1's 34, the neutral node's
(194), now also asks for his rival free: [`+0x5F0`] while its control block [`+0x610`] is alive ([`+8`] not 0) and its
vtable is a fighter's (slots VT1 / VT2, as `a3_rival` tests), its action's type (`+0xFA0`) neither 14 (hit stun) nor 16
(blown away) and its action's name (`+0x1370`, the game's string: inline when byte 0 is even, its length byte 0 >> 1
from `+1`; else its length at `+8`, its characters at [`+0x10`]) neither `dam_*` nor `guard_hit*` once an `evo_` /
`rev_` is off -- C's `c_dam` and Rapide Reverse's combo, plus block stun; no rival to read: no test. Else false, and
with nothing after 194 that answers, no SP2 then. 35 (the combo node 179) as 237 made it: kept, since the plain SP2
without wolves after the block would only slow the opponent. rax and rcx only, dl as the handler left it; reads only,
game state only.

**Change 259: his SP2 after the block is the new move in his combos too.** The owner, 2026-11-13 (point 4 of his ten):
"After kikon block, if you sp2 mid combo, you get the old sp2 animation and no unblockable. Lets fix that. Revert the
change that tried to fix using it mid combo, it is fine if it can extend a combo now." What he saw is 239's test at
work: with the opponent in a hit reaction or block stun, 34 answered false at the neutral node (194), and the graph went
on to the node after it -- the SP2's own start node (109), which asks nothing: the old SP2. 239's test is taken back: in
the stub `test al,al / jne cost` is now `test al,al / nop / jmp cost` (0F 85 -> 90 E9, the same rel32), so 34 goes to
the cost as 35 does, with the form and X's state tested before it as 235 wrote them; the test's code stays in the stub,
never reached, and the two vtable slots are still filled -- the stub's size (534), its block (576), its slots and the
patch are as they were. In the data 235's combo copy is back: `rev_combo` node `195` (`sp_atk02_x`, 34) before the SP2's
own node `179` in its five parents' nexts; 179 keeps 237's 35 (before the block), so after the block a combo's SP2 can
only be the new move, and before it only the SP2. 34 reads the lane and the form and writes nothing: game state only,
the same on both machines. The move itself (the left sword laid parallel to the right at its last frame, a longer turn
back to idle) is data: the README's "Since change 259".

**Change 260: after the block the two face each other.** The owner, 2026-11-13 (point 7 of his ten): "After the kikon
block, the enemy is facing away from Starrk. Lets fix it to be facing him (true neutral)." The cut sends both to the
idle where the Kikon's cinematic left them -- in his test a Starrk's own Reawakening Kikon (`rev_ct_sp_break01`), whose
attacker stood with his back to him [corrected in change 261, below: what stood him so was the block's own cinematic]
--, and a fighter standing in the idle does not turn. The fighters' own turn (`0x4852A0`, their vtables' slot 108 at
`+0x360`; the base class's `0x435560`, which the minions keep, aims and writes the same way) steps his yaw toward his
rival (`[f+0x5F0]`; `atan2(dx, dz)` of GetWorldPos's difference, by his rate `+0x904` times `+0x908` degrees a tick,
written through his vtable's `+0x30`) while its mode `+0x5C4` is set, `+0x5C8` clear and the rate above 0; the type
setter (`0x4A9A10`) writes the rate 0 for the idle's type 0 (its mask `0x193FD001`: types 0, 12, 14..21, 24, 27, 28; 1
for the others, where an action's `RotateSpeed` then writes its own `speed_rate`, `0x3A2BF0`) -- 140's research found
the same from the other side: in the idle only the head looks round. So X turns them, once and on the spot, the way that
turn writes a yaw (`x_turn`): GetWorldRot's three angles with y = `atan2(dx, dz)`, through the fighter's own vtable
`+0x30` when it is the game's SetWorldRotation (`0x8B45B0`: both fighter vtables carry it, as OMinionBase's does -- K's
pointer, checked at the start by its bytes); his place and his other two angles stay. When: **at the cut** the fighter
whose Kikon it was, toward him (the camera cuts there too; he is not turned there when his cinematic follows -- it plays
from where he stands); **when the block's cinematic is over** -- the first moving tick his act is not `rev_ct_block`
with neither of them stopped -- both, each toward the other; **with no cinematic** (`rev_kikon_block`) both at the cut.
Bit 16 of his lane (`X_FACE`) is the turn still owed and bit 17 (`X_FSEEN`) the cinematic seen since the cut; should it
never be seen, both are turned once the hold has counted 30 moving ticks, and a turn that cannot be made (no rival left)
is dropped as the hold ends. Nobody is moved: the Almighty's `RESET_CHARA_POSITION` (`0x4AAE80`, a message to the
battle; its handler `0x6C48B0` -> `0x6D61E0` -> `0x6D6B70` sets the two apart again about their midpoint, on their own
line, by the area's distance) turns nobody either and is still not done (since 261 the block's cinematic stands the
opponent at the Almighty's distance by its own row). Game state only -- their places, his act, the stop bytes, his lane
--, the same on both machines; no new site, no claim (`tools/b260/research/`).

**Change 261: the block's cinematic ends as the Almighty's does -- the opponent 8 m in front of him, facing him (data),
and 260's turn waits for it (X).** The owner, 2026-11-13 08:04, asked whether to set the two apart as after Yhwach's
Almighty: "Yes, add the fixed distance like yhwachs almighty". Looking for where the Almighty's distance comes from
showed what 260 had missed. A cinematic's table can carry an `EndDemoPosition` row; its reader (`0x584850`) takes
`base_cast`'s joint (`Cast00`, `ido`), its place and its facing flattened to the ground, and writes a record on the
fighter it is for -- with `use_lockon_cast` 1 the base cast's lock-on target (the weak reference at `+0x5D0`: the
opponent, whether a cast of the cinematic or not): the place before (`+0xA30`, kept), `use_bef_pos` (`+0xA40`), the end
place = the joint's place + `offset_pos` turned by that facing (`+0xA50`), the end angles = the base cast's own world
angles (GetWorldRot) + `offset_rot` as the table gives it -- radians (`+0xA60`), `move_time` and `move` (`+0xA70`,
`+0xA80`), and a flag (`+0xAB0`). The battle applies the record as the cinematic ends (`0x6CB0C0`, called for each of
its fighters from its vtable's `+0x170`, `0x6CBBB0`): SetWorldRotation with the end angles when the fighter's `+0x1060`
is 0 (a number the game looks up by character as the fighter is made, `0x140E10`: 0 for one not in its list), and
SetWorldPosition with the end place when the stage's test between the place before and it (`[battle+0x318]+0x90`, its
`+0x220`) finds nothing -- else he is set at the place before and moved by the difference through his own `+0x70`. Every
such row in the game's cinematics read (ten) has `offset_rot` 0: Yhwach's Almighty (`pl052` / `pl015` /
`pl009_rev_ct_reset`) `offset_pos` 0 0 8 on its last frame 600, the Kikons 1.5 to 7 m. The block's cinematic
(`Demo\pl033_rev_ct_block`, 224's) kept its template's row, the Wolf Kikon's: 0 0 6.5 with `offset_rot` 0 on its last
frame 443 -- the opponent 6.5 m in front of him with his own facing: his back to him. That, not the Kikon's cinematic,
is what the owner saw, and the two already stood a fixed distance apart. 261 changes the row in the data: `offset_pos` 0
0 8 (the Almighty's) and `offset_rot` 0 3.141593 0 (half a turn: he faces him; the game's own turn takes a yaw anywhere
between -2 pi and 3 pi, `0x88CD00`). `RESET_CHARA_POSITION` is not sent: the Almighty sends it 300 frames into a
cinematic of 600 whose own row then says where the two stand, and its handler turns nobody. 260's turn after the
cinematic stays as the net under the row -- it stands in when the opponent could not be put in front of him (the stage
in the way) or is of a kind the battle does not turn -- and 261 puts it after the row for certain. 260 made it on the
first moving tick his act was no longer `rev_ct_block`; whether the battle has then already applied the record is not
known, and if it has not, the turn aims him at the opponent's old place and the row then moves the opponent. The battle
marks its fighters: as a cinematic starts (its vtable's `+0x130`, `0x6C56F0`) it writes each one's place before, clears
the record's flag and clears his `+0xAB1` (`0x6C622C`); as it ends, the routine that applies the record sets `+0xAB1` as
its last step (`0x6CB869`), record or none. X reads the byte of both (`X_PLACED`): with the cinematic seen, the turn is
made on the first moving tick his act is over, neither is stopped and both bytes are set -- after the row, whichever the
game does first. Should the bytes not come, both are turned once the hold has counted 30 moving ticks outside the
cinematic, as when no cinematic is seen. With the row applied the turn's two lines read the same yaw before and after
and `the two 8.00 m apart`. The source's comment on 260 is corrected (`tools/b261/`).

Lane `+0x1A24` in form 2 (M's hoho edge in Base, which `m_frame` writes in form 0 only; no exe code writes it,
AddUniqueVal cannot reach it; zeroed when the fighter is set up, inside the desync check's range; W's entry into
Reawakening clears it): bits 0..1 the state -- 0 not yet, 1 armed, 2 cut (W2 takes the cost on its next call), 3 done
(weakened) --, bit 2 X's hold on the bases, bits 8..15 the moving ticks the hold has left, bits 16 and 17 (since 260)
the turn still owed after the block's cinematic and that cinematic seen. Game state only (the rival's act, stop byte and
Kikon number, his act, Konpaku, form and lane), the same on both machines; nothing published (the Almighty's
`KIKON_COUNTER` is its own online path); the plugin keeps nothing but log notes. Its checks at the start are all or
nothing with the rest (X changes the simulation): T's (the lookup); both fighter vtables' `+0x290`, `+0x378` and
`+0x400` the stock functions, and their first bytes (19, 36 and 32); Heal's first 32; the stop setter's writes (25 at
`0x431303`); the act key getter's first 40; the finish test's 22. Not done (the review's notes): the Almighty's
`RESET_CHARA_POSITION` 5 s on (since 260 the two are turned to each other; since 261 the block's cinematic stands the
opponent 8 m in front of him, facing him, as the Almighty's own cinematic ends); `+0x1320` is the game's own finish
test, not the hits' `soul_damage`.

**Dangai Ichigo (change 326).** The owner, 2026-11-16, from the beta's testers: "Kikon block shouldnt pop on dangai
kikon move. It's fine to have it function like yhwach almighty on mugetsu, but not on kikon moves prior." Ichigo
Kurosaki (The Final Getsugatensho), pl002, picks his Kikon by his Conclusion count (his combo table's `unique_combo`):
level 1, Absolute Declaration (`sp_break01`), and level 2, Unknown Manifestation (`sp_break02`), destroy no Konpaku;
level 3, Mugetsu (`sp_break03`), destroys them all. His Kikon number (`+0x1320`, the HUD's resolver `0x14ABD0`) is 20
once his count (his unique lane `+0x1A40`) is 2 or more and 0 below (`0x14B583`..`0x14B5AA`), so the finish test X arms
on also passed for his level 2. Against him X arms only when the act's name has `sp_break03` (`ct_sp_break03` and its
second part `ct_sp_break03_evo`); a level 1 or 2 gets a line (`x_ich_low`). Mugetsu Evolves him in its cinematic
(`ct_sp_break03`'s `Evolve` on 338: Transform(f, 1, 0, 0), `0x3A6DB7`). When the Almighty takes a Kikon, the game
undoes that as Yhwach starts `rev_ct_reset`: the action's play notice (`0x523B50` -> `0x517860`, which goes on only for
that name) has, for a pl002 rival (`0x5179E7`..`0x517B1D`), his unique bank kept (`+0x1A10`, 0x60 bytes), Transform(r,
0, 0, 0) when his form (`+0x1094`) is not 0, the bank put back with lane 0 = lane 1 (2.0 at most), and his side's
unique-gauge UI (`[0x141CDE758 + side x 8]`, ActionUICtrl's `+0x2C98` / `+0x2EA0`, vtable `0x143F9A0`), when in use (its
slot 9, `0x98260`: `+0xE0`) and a count (`+0x1F8` 2), showing that count less 1 (`[[+0x200]+0x10]+0xD8`). X's block
plays no `rev_ct_reset`, so none of that ran after it. At X's cut, after he is sent into his block's action,
`x_ich_undo` does the same for a pl002 rival, in the same order with the same values; the UI is written only when it is
that class and its two pointers are pointers, and a count outside the ints is put in lane 0 as it is with nothing shown.
Optional, together: Transform's first 40 bytes, the game's own undo (310 bytes: the compare, the bank kept, the call,
the two lanes, the UI's write) and the class's slot 9 at `0x98260`; without them X arms as above and undoes nothing.
Main's `pl023rework.dll` patches four compares inside Transform (`0x47196A`, `0x471BFB`, `0x471DA6`, `0x472A51`:
Komamura's id) and none of its first 40 bytes; no row of main's ledgers is within 0x80 of the undo or slot 9.

### The block's cinematic (X; change 162)

The owner, 2026-11-06 23:06 (with his test of 145 / 146): "Also, keep in mind that for the cinematic, it should not be
skippable and Lilynette should appear as a wolf, because Starrk is in Resurreccion. A voice line should play of
Lilynette saying "Starrk" as she is blocking the attack. Can use the voice lines from Soul Resurreccion."

**How the game plays an action's cinematic.** When a fighter is set up (`0x461DE0`), every action of his whose demo
`pl0NN_<action>` is loaded (`0x4A2D50`, the demo registry `[0x141CE1D68]`; the name built by `0x4AE510`) goes into his
status block's list (`[f+0xBB0]+0x890..+0x898`, 8-byte entries, the name's length-seeded CRC-32 `0x1400909E0` at `+4`).
`0x467AC0` (the fighter and the name, the game's short string, which it destroys on both returns) says whether an action
is in it; the action resolver (`0x4A5400`) asks it and posts the demo for such an action (`0x4A2AE0`, `DEMOPLAY_`). The
Almighty's cut asks `0x467AC0` of `rev_ct_reset` before it sends Yhwach into it. A demo is loaded only when
`Fnames\file_exist.htable` lists it. The skips: the game's (`0x6CDD70`) knows only `ct_start` and `_VDEMO`, main's
`demoskip.dll` only `ct_evolve` / `ct_revolut`, `ct_win` and `ct_sp_break` -- none `rev_ct_block`.

**X's cut** (`x_block`): after the rival and he go to neutral (as in 145), `x_cine_why` asks for the block's cinematic
-- his `+0x400` the game's, `0x467AC0` checked at the start, his table with `3_rev_ct_rev_ct_block` (T's lookup) and
`0x467AC0`'s yes for `rev_ct_block` -- and he is sent into `rev_ct_block` through his `+0x400`: the resolver posts
`Demo\pl033_rev_ct_block` (the data's: one of his wolves, Lilynette, drops in ahead of him and takes the blow with her
"Starrk!", then leaves in the blue puff; 140 frames; the action's ComboStart and CancelTiming on 135 keep his input out
until then; since 164 the owner's seven shots, 350 frames, his input out until 345; since 224 rebuilt on the
owner's reference video, 443 frames ending on the explosion, his input out until 438). Otherwise he goes into
`rev_kikon_block` as before (145's), and the cut line says why there is no cinematic. The cost (W2's next call) is as
before; the hold after the cut does not count his ticks in the cinematic since 164 (the hold above). `0x467AC0` reads
only his status block's list, built at his set-up from the version's files: the same on both machines.

Its check at the start is optional: `0x467AC0`'s 0x95 bytes (the whole function). Without them X is on with 145's
placeholder, and its start line says so. No new site, no claim.

**His own Kikon (145's test fixed; the review of 162).** The act's `+0x60` holds its name only (`rev_ct_sp_break01`;
`0x8DD4B0`, called at `0x8E0D12`, keeps its folder at `+0x80`), so 145's test of a `3_rev\` key with `sp_break` never
matched: the rival stopped as the victim of his own Kikon was told apart only because no victim act of his Kikons is
known to pass the cinematic's test (plcom's `_en` acts are for pl000's and pl029's Kikons; the owner's 147 mirror match
armed nothing false). Since a false arming would now also play the cinematic, `x_own_kikon` reads the name after the
key's last backslash, if it has one, and asks for `rev_` with `sp_break`. The Kikon names in X's lines are these names
(145's examples below show keys with folders).

**Change 181: the guard break ends with the block's cost.** The owner, 2026-11-06 23:06 (his test of 145 / 146): "And
weirdly, the chains on Starrk's eye patch glow red after." (after the block, 2026-11-07 01:15); 2026-11-07 20:59 (his
test of 160-162): "The red eyepatch chain is still occurring, and it seems to occur on a kikon move. I think it is the
red hakugeki glow staying for some reason." The red is the game's guard break: when a guarded hit empties a fighter's
defense gauge (`+0x10CC`, the damage code's `defense_gauge_damage`) he gets status 3 (bit `0x8` of `+0xFA4`, set at
`0x49FD5D`) and with it the action rim's request 100 of type 4 (`0x473340`; the type's preset 3, a red pulse: base
1, 0, 0, out 1, 0.5, 0.4), which his eye patch's chains show most. The status ends after `guard_break_frame` (600) of
his ticks (`0x4931A7`; none at dt 0, so none in a cinematic) or when the Kikon's soul hit lands on him (`0x468C3D`: a
hit with `0x1000000` and status 3 set) -- both through the status end `0x475D50` (the fighter, the bits): for bit 3 his
defense gauge full again (`0x475EC8`), the HUD's, the request 100 removed (`0x476131`, RemoveRim: type 4's flag 2 makes
it state 3, gone on the next rim update, no fade), the bit and its timer 0 (`0x476233`). X cuts the Kikon as its
cinematic ends, before that hit, so he came out of the block guard-broken -- red, and open -- for what was left of the
600. `x_apply` (the block's cost, W2's call after the cut) now ends status 3 when he has it, through `0x475D50` itself:
what the soul hit would have done, and nothing else. Its check at the start is optional: `0x475D50`'s dispatch to bit
3's case (0x7F bytes), bit 3's case (0xB6), the request's removal (0x10) and the bit's clear (0x0A); without them the
cost goes on as before and its line says the guard break was not ended. Log only: his status bits and his action-rim
requests (the status block's list, `[f+0xBB0]+0x560..+0x568`, 0x30 bytes each: type `+0`, id `+0xC`, state `+0x10`)
in the cost's line and in the line as his protection ends, and a line each for the first three requests. Game state
only, the same on both machines; no exe byte (no site, no claim).

**Change 229: the rims the Kikon leaves, on both fighters.** The owner, 2026-11-11 (his list of eight, after his test
of 219-222): "7. The red chain on Starrk's eyepatch during/after the kikon block is still an issue that needs to be
resolved."; asked which Starrk, in a mirror: "It appears on both Starrks, regardless of who blocked." 181's guard
break was not it: his log of four blocks in a mirror (06:37-06:46) has status bits 0 and no action-rim request on the
blocker at the cost and as his protection ends. The action rim (`CActionRim`, through its getter `0x10F160` (the
fighter, an out of 0x48 bytes: `+0x20` the component, `+0x40` its control block -- `+8` alive, its count `+0xC`
raised)) keeps two layers of 0x70 bytes, the battle layer at `+0x2B0` and the cinematic layer at `+0x320` (each: two
intensities at `+0x20` / `+0x24`; base, out and third colours at `+0x40` / `+0x50` / `+0x60`), and at `+0x390` the
layer drawn (1 from a demo's start, `0x5B0AD0`; 0 again at its `ResetToDefaultPostSettings`, `0x5B1650`). The battle
layer is the requests' -- the update `0x473590`, every tick from FighterUpdate: the request with the highest id gives
its preset's colours (`0x372F20`) and its fade; a fighter stopped with requests has it 0; an empty list returns at
once and leaves the layer as it is -- and the atmosphere's (the status block's `+0x578`, set by CHANGE_ATMOSPHERE
`0x494230` -- an awakening's -- and cleared by its BUCK_ATMOSPHERE: FighterUpdate holds the second intensity at 1 on
preset 6, `0x4785F0`). The Kikon's charge (plcom's `sp_break01_charge` and its `evo_` / `rev_` / `02` twins) carries
the game's PowerCharge event (`0x3B0E70`): request 103 of type 5 -- preset 0, the Hakugeki's red (out 1, 0.2, 0.3) --,
faded out over 30 frames by the event's end (`0x3B1170`); the Hakugeki (an act with `sp_over`, `0x539ACD`) lights
request 1000 on the same preset for 25 frames. In a match the Kikon ends the round: what it leaves on either fighter's
rims is never seen; the block lets the fight go on. X now, at the cut, once both are in neutral and before his
cinematic is asked for, runs the game's ClearAllRim (`0x473500` -- what the game runs as a fighter leaves an action of
type 0xA, `0x480329`: request 100's fade asked, the list emptied, the battle layer's intensities 0) on both fighters.
At the protection's end and 300 / 1200 moving ticks after it (5 s, 20 s), a fighter whose battle layer is drawn and
lit with no request and no atmosphere -- lit for good, as the update leaves an empty list's layer -- is cleared the
same way (his list empty: the look only). Log only, its own budget (160 lines a session): both fighters' action rims
(the layer drawn, both layers' intensities, the battle layer's out and third colours and the cinematic layer's out
colour, the atmosphere byte, the requests and a line each for the first three) at the cut before the clear, in his
cinematic (its song's cue, his 164), at the protection's end and the two later points. Its checks at the start are
optional, all together: the getter's start (0x40 bytes), ClearAllRim (0x8A) and the RemoveRim it calls (`0x473430`,
0xCC) whole, the update's start to its empty list's return (0x57) and FighterUpdate's test of the atmosphere byte
(0x10); without them X is 228's. The clear at the cut is X's own (its cut: game state, the same tick on both
machines); the later ones only with an empty list, which changes nothing but the look. No exe byte (no site, no
claim).

**Change 239: a red rim left lit is cleared whenever it shows.** The owner, 2026-11-12: "3. The red chain bug is back.";
"Red chain is same cause as always, the kikon block. And it randomly happens in starrk mirror. Either both starrk's get
it, or one or the other. It doesnt stay forever." His logs of 229 on (four blocks) have both fighters' battle layers
unlit at every look (the cut, his cinematic, the protection's end, 5 s and 20 s on), preset 0's red in their colours.
`x_red`, from `x_tick` (A4's update) on every moving tick of his in Reawakening outside X's protection: his own battle
layer drawn (`+0x390` 0), lit (either intensity above 0) in preset 0's red (out red at least 0.9, green at most 0.3,
blue at most 0.4), no atmosphere and no request -- lit for good -- is cleared by the game's ClearAllRim, a line each
time (`X -- 239: P1's battle rim was lit red (0.80 / 0.80) with no request behind it -- cleared (the game's
ClearAllRim); his act rev_ntrl_loop.`). Log only: the same red with requests while his act's key has neither `sp_break`
nor `sp_over` gets a line with them, once until it goes. This tick's state alone (no count kept), the look only; the
getter's count given back each time.

### The block's song (Y, with X; change 153)

The owner, 2026-11-07 01:27 (with his test of 148): "Also, as the block is occurring and for the rest of the match
after the block, I'd like to have the file i attached be the song that plays in place of his awakening theme." 01:30,
his answer: it loops for the rest of the match.

**The game's music.** The battle's music is the game's BgmManager (its singleton `0x141CFBC18`, made by its getter
`0x8388D0`). Its Play (`0x838E70`: the manager and the name, by value -- the game's short string, which Play destroys at
its end, `0x83931F`) does nothing when that name already plays; otherwise it sets the Wwise State Group `bgm` to the
name (`0x838720`), posting `bgm_Play` first when no music plays. `bgm.bnk`'s music switch container (`245752614`)
follows `bgm`: a playlist for each name. The manager's `+8` block starts with the class of the music playing (0..5, its
priority in the table at `0x141416F68`: 0, 10, 20, 20, 50, 99). An awakening's theme (the `chara_bgm` table's:
Starrk's Awakening has `bgm_rev_0290`, his Reawakening none) plays only while that priority is at most 20, and leaves
class 2 (a Reawakening's 3: `0x6BE178` and its twins); the stages' and the menus' music plays at 0. pl002's theme
(Final Getsuga Ichigo's Crimson Sky) plays while it is at most 99 and leaves class 5 (`0x6BE0A2`), so no awakening after
it takes the music over. Stop (`0x838CB0`) writes class 0 again (`0x838E3E`), as a match ends.

**Y.** At X's cut (`x_block`, once a block, on both machines at the same tick: X decides from game state only), Y does
what the game does for pl002's theme: Play with `bgm_pl033_block`, then class 5. The music becomes the owner's song --
the rework's `Overlay/Sound/bgm.bnk`: his WAV as the `bgm` state `bgm_pl033_block`, in a copy of Starrk's awakening
theme's playlist, looped for good -- with the old music fading out over 1 s (the container's any-to-any rule), and no
awakening after it changes it (pl002's own theme still would, as it would over any music). It touches the music only,
nothing of the simulation, and keeps nothing; it writes no exe byte (no site, no claim).

Its checks at the start are optional (Y off, logged; the rest goes on): the getter's first 22 bytes, Play's first 27
and its last 8 (the name's destruction), Stop's class write (10), the priority table (24), pl002's theme's Play-then-
class-5 (33 at `0x6BE0A2`), an awakening's test at 20 (21 at `0x6BE178`), the state's FNV-1 (`536112920`), and the
installed `Sound\bgm.bnk` beside the exe has the song's decision-tree leaf (`bgm_pl033_block` → its playlist
`2594784031`, weight 50, probability 100: 12 bytes V1.7's bank does not have) -- without the rework's bank the state
would leave the music silent.

**Change 177: the music out for the cinematic.** The owner's test of 171 (2026-11-08): "Also, we should try muting the
music in game when the animation triggers, and then playing the song after the explosion or after the cutscene ends."
When X's cut sends him into the block's cinematic (`rev_ct_block`), Y plays the `bgm` state `None` instead
(`y_hush`: Play with `None`, then class 5, as for the song): the rework's `bgm.bnk` has no leaf for `None` (its music
switch's 137 leaves are named states; no default), so no music plays -- the old music fades out over 1 s (the any-to-any
rule) -- and class 5 keeps an awakening's theme from coming in. The song waits in two bits of X's lane (`Y_PEND` bit 3,
`Y_SEEN` bit 4: none of X's own): on each of his ticks before his update `x_tick` sets `Y_SEEN` while his act is
`rev_ct_block`, and plays the song (`y_play`, as at 153's cut) on the first tick his act is another; should the
cinematic never be seen, once the hold after the cut has counted `Y_WAIT` (30) moving ticks. Without the cinematic
(`rev_kikon_block`) the song starts at the cut as before. Game state only (his act and lane), the same on both
machines; the music only; no exe byte (no site, no claim).

**Change 217: the song on his second call.** The owner, 2026-11-10: "it should start playing during the cinematic, as
Starrk begins to say Lilynette a second time in Japanese." The cinematic is 470 frames; his line ("Lilynette?
LILYNETTE?!", one clip a language) is its sound row on 250, and in the Japanese clip the second call is voiced from
the clip's frame 95: the cinematic's 345 (`Y_CALL`; English: 359). His act `rev_ct_block` runs along the cinematic
(its clip is the cinematic's own, 470 frames at one a frame, and an action's clock is its clip's time; his log has the
act ending 472 frames after the cut), so with the song waiting (`Y_PEND`) `x_tick` now also plays it, in the
cinematic, on the first of his ticks that finds his clock at `Y_CUE` (337) or past it, and clears the two bits.
`Y_CUE` is `Y_CALL` less `Y_LEAD`: 8 frames allowed for the music to be heard once it is asked for (the sound engine
takes the state up on its next pass, and the song's track asks for 100 ms of look-ahead) -- an estimate, not measured
in game, and one constant to move. Should his clock not be readable, or the cinematic end before the cue, the song
starts as the cinematic ends, as since 177; never seen at all, after `Y_WAIT` ticks. Nothing new is kept. With 217's
`bgm.bnk` (the owner's push: the track skips the file's 0.75 s of silence) the first note falls on the call; with
153's it comes 0.75 s later.

**Change 218: four frames ahead, not eight.** A correction of 217's estimate before it was tried in game. 217 counted
the song's track's 100 ms of look-ahead in the time the music takes to be heard. That look-ahead is for streamed
media, and the song's media is in the bank: by an answer in Audiokinetic's Community Q&A (4237, 2018), look-ahead is
set in a music track's properties for streaming tracks, and tracks that are not streamed are in memory and can play
right away. What is left is the sound engine taking the new state up on its next pass and the tick the cue is read on
(`x_tick` reads his clock before his update, so a frame after it is reached): a frame or two. `Y_LEAD` is now 4, so
`Y_CUE` is 341: between the two readings, at most about three frames from the call either way. Still not measured in
game, and still the one constant to move; the lines print the numbers in use.

**Change 224: the song after her "Starrk!".** The owner, 2026-11-11, with a reference video for the cinematic: "Lets
try starting the block's song after Lilynette says "Starrk", just like how the song in the reference video starts."
The cinematic is rebuilt on that video in the data (443 frames; Lilynette's line its sound row on 91, voiced to the
cinematic's 132 in Japanese and 162 in English, where his "What?" follows hers), and the reference's music comes in at
2.8 s: frame 168. So the frame the song is to be heard from is 168 (`Y_SONG`; 217's `Y_CALL`, 345, is gone with his
call) and `Y_CUE` is 164, `Y_LEAD` still 4. The rule is 217's and nothing else moves: his act runs along the cinematic
as before (its clip is the cinematic's own, 444 frames at one a frame), the song is played on the first of his ticks
that finds his clock at the cue or past it, and should the cinematic end first it starts as it ends. His "Lilynette?
LILYNETTE?!" is no cue any more: its sound row is on the cinematic's last frame, so it is voiced as the fight resumes
(the owner: "Starrk will call out for her as a voice line after the cutscene."). The three lines that named his second
call name her line. No new site, nothing new kept; not measured in game.

### His banners (P, with A4's update and X; changes 146, 150)

The owner, 2026-11-05 21:45: "I would like to use this image for the health bar portrait for Starrk specifically after
the Lilynette kikon block, in his "weakened" state." -- the Soul Resurrección loading art (`loadingCharaSutarkuImg`),
for the banner beside his health bar once Lilynette is gone (145).

The banner is ActionUICtrl's (the singleton at `0x1CDE748`, vtable `0x143BA78`). Per side a block at `+0x218 + 0x1440 x
side` holds, at `+0x918` / `+0x920` / `+0x928`, the textures of `spirit_chara_icon/pl0NN_pic0` / `_pic1` / `_pic2`,
fetched as the battle loads (`0x1F8220`) for each one `file_exist.htable` lists (the request `0x1F8040` checks the
registry); `+0x98` is the character shown, `+0x9C` the state requested, `+0xA0` the state applied, `+0xA5` the block set
up. The state is the fighter's form (`+0x1094`): the Transform (`0x471160`) and CharaStatusInit (`0x462E50`; its second
call passes the fighter's `+0xC00`, which sets `+0x98`) call `0x1ED8F0` (block, character, state), which writes the
character, the state requested and `+0xA0` one below and runs the face's update `0x1E96F0`: state 0 shows pic0 at once;
states 1 and 2 bring pic1 / pic2 in through the face layout's own change (`cha_change`, then its loop) once the layout
is ready, FighterUpdate retrying every frame (`0x1EDB00`) -- and form 2 with no pic2 (stock Starrk has none) marks
itself applied and keeps the banner (`0x1E99B6`).

146 ships `pl033_pic2` (both tiers, registered) and P keeps it back: `p_tick` (from `a4_update`, after X's second tick,
and from S2's entry `w_enter`, which the Transform calls before it writes the form and before its `0x1ED8F0` call -- on
every way into form 2, a battle's start form too; for a live Starrk not weakened -- X_DONE in form 2) takes his side's
`+0x928` out when it holds a texture and the block shows him (`+0x98` his `+0xC00`, not a tag partner), keeping it with
the `+0x918` / `+0x920` beside it, so the Transform into Reawakening finds no pic2 and keeps his banner as in vanilla
(an empty `+0x928` beside another pic0 / pic1 -- another battle's -- drops what it kept). `p_show` (from X's cost, as
X_DONE is set) puts it back -- when the block still shows him and its `+0x918` / `+0x920` are the ones it was taken
beside, the same battle's -- and calls `0x1ED8F0` with state 2 as the Transform does: his banner becomes the weakened
one with the game's own change (which, for form 2, starts from his pic1). The textures are the UI's and are never read;
main's `tag2v2.dll` swaps the same three pointers and redraws with the same call for its tag partners.

UI only: P reads his form, lane, side and character and writes nothing of the simulation's. Its checks at the start are
optional (P off, logged, the rest goes on): ActionUICtrl's vtable slot `+0x48` (`0x98260`, the in-use byte `+0xE0`) and
its bytes; the bytes of `0x1ED8F0`'s first 47, of the face's reads (`0x1E98E2`, 35) and its no-pic2 branch (`0x1E99B6`,
22), of `0x1F8220`'s write (`0x1F83D5`, 31) and side step (`0x1F8432`, 10), and of the Transform's call (`0x47181A`, 61)
-- the displacements in them name the singleton. With P off, or the plugin not armed at all, the game shows `pl033_pic2`
in Reawakening, as it shows any fighter's pic2. Not tested: tag battles (`tag2v2.dll`; P acts only while the block shows
him), replays, a mode that starts him in Reawakening. P puts the banner back once, as the block's cost is taken.

**Since change 150** (the owner, 2026-11-06 23:06: "the portrait on the health bar doesn't change to the right portrait,
it becomes gun starrk for some reason. Also, gun Starrk currently has his sword portrait which needs to be fixed"):
- **Why pic2 never showed.** The banner loader (`0x1F8040`) asks `0x893D40` for each of a fighter's `pl0NN_pic0` / `1` /
  `2`, and `0x893D40` looks the name up in the logical-name map `Fnames/filename.bin` fills (`0x699FB0` -> `0x6984B0`:
  the `std::map` at `0x141CF2B68`, keyed by `0x8A4F40`'s hash) before it asks the htable (`0x893EF0`). 146 added the
  htable's two rows but no `filename.bin` row (stock Starrk has no pic2), so the game never fetched it: both blocks in
  his 147 session logged `was not loaded in this battle`. The data now ships V1.7's `filename.bin` + `('pl033_pic2',
  '.lds', 'pl033_pic2')` in `00HIGH/ui/swap/spirit_chara_icon\` (one node for both tiers). After the block his banner
  showed the gun art because the Kikon's flow re-inits him (`0x6A5A70` -> CharaStatusInit `0x462E50`: state 0, pic0 at
  once, then state 2 with no pic2: kept).
- **The slots.** A state's banner is its slot's texture (+0x918 / +0x920 / +0x928: pic0 / 1 / 2, put there by the
  battle's fetch `0x1F8220`; the face reads them when a state is applied, `0x1E98E2`), and the rework's forms are one up
  on the stock's (Base 0, Gun Form 1, Reawakening 2): Gun Form showed the stock pic1 (the sword art). P (on A4's update
  and S2's entry, as 146's) keeps the three a fresh fetch put there (+0x920 not +0x918: P writes them equal; `g_p_tex`,
  UI only) and writes Gun Form's slot (+0x920) = his pic0 (the gun art) and Reawakening's (+0x928) = his pic1 (the sword
  art) -- his pic2 once weakened (X_DONE in form 2) when one was fetched. X's cost (`p_show`) puts pic2 in Reawakening's
  slot and calls `0x1ED8F0` with state 2, as 146 did. Base keeps pic0: the secret story's art the owner wants there
  would be a fourth texture, which the loader does not fetch (its loop is pic0..2).
- **The art.** `pl033_pic2` redrawn (`banner150`): 8 streaks instead of 20, 4 displaced slices instead of 6, none over
  his face; black and white as every stock banner -- the HUD colours the slots itself (pink in state 1, red in state 2:
  the owner's "red is ... reawakening"), and the weakened one shows in state 2.

**Since change 185** (the owner, 2026-11-06 23:06: "we should change base Starrk's to the one used in the secret story
to remain accurate"; 2026-11-07 01:15: "the base secret story is already in the game"; 2026-11-08: "You can attempt to
add the base banner, if we run into problems again then I can give you some balance changes"):
- **A fourth texture.** Base's banner is the secret story's, `pl043_pic0` (the story Starrk's, pl043: the game ships it,
  and `filename.bin` and the htable list it), where the loader takes three a side. The preload (`0x1F8040`, called once
  by LoadUI_Action at `0x1F8545`) names each of both sides' `pl0NN_pic0` .. `2` (`0x1F7E30`), asks the registry
  (`0x893D40`, with the checker it makes at `0x141CFBD10`) and requests it (`0x899560` at `0x1F81C1`: the loader, a copy
  of the name and `""` by value). The UI load (`0x1F86D0`, called once by SetupDynamic at `0x6A5181` for the `Action`
  layout) ends with the fetch (`0x1F8220`: for each side and k, the loaded `pl0NN_pick` into its slot; one not loaded:
  its slot left) and `0x21DC20` (another UI set-up; it does not touch the slots). The banner's state is applied later
  (the face reads the slots then, `0x1E98E2`).
- **P's two sites (kind 25).** 151's draft hooked the preload's and the fetch's calls (`0x1F8545`, `0x1F8A53`), which
  main's `tag2v2.dll` claims; 185 hooks the preload's own request (`p_req_call`: the stock request, then, after
  `pl033_pic0`, `pl043_pic0` requested the same way -- not when a side is pl043, whose pics the preload requests) and
  SetupDynamic's call of the UI load (`p_load_call`: the stock UI load, then 151's fetch-again -- for a Starrk side the
  stock fetch again as it was, his three, which the slots hold unless something put another's there (main's tag2v2 with
  a partner in front at the load), then with that side's id 43, the ids and all six slots put back -- his three and the
  secret story's kept, and where the slots held his, his written and kept as P's: Base's `pl043_pic0` (his pic0 when it
  was not loaded), Gun Form's his pic0, Reawakening's his pic1; `0x1ED8F0` with state 0 when his block already shows
  Base's banner). `p_tick` writes the slots while they hold what P put there (`g_p_put`) or his three in the game's
  order -- 185's checks off, or a tag partner's, which main's tag2v2 swaps in (`p_fresh`: kept as that side's, Base's
  the secret story's when a record of this battle has the same pic0; 150 kept such a set as a fresh fetch) --, with his
  pic2 in Reawakening's once weakened. Every fetch is the UI load's (the fetch's only call is `0x1F8A53`, the UI load's
  `0x6A5181`), and each UI load drops every side's record. `p_show` as 150's, with Base's slot.
- **Checks.** The two sites' bytes are checked with every site's (a call of `0x899560`, a call of `0x1F86D0`). 185's 17
  ranges are optional (`p_check185`, after `p_check`): the preload's start, its reads of the ids and the checker, its
  name, registry and request lines; the fetch's start and its read of the ids; the name's, the registry's, the request's
  and the string's three starts; the UI load's lines before and after its fetch's call (the call itself not read: tag2v2
  claims it); SetupDynamic's line before the site. Off: the request's site keeps its stock call and the UI load's call
  adds nothing; p_tick keeps his three from the slots as 150 did (Base his pic0). UI only: P reads and writes
  ActionUICtrl's ids (put back) and blocks and asks the game's loader for one more banner; nothing of a match's state.

### The SP menu names his moves (Z, Z2; changes 220, 230)

The owner, 2026-11-10: "Reduce the damage of Wolf form SP1 "Camarada" to 1000 per wolf spent. Change the in-game name
on the SP menu to "Camarada"." (The damage is 219's.)

**Where the names come from.** The SP menu's four rows (Spiritual Pressure Move 1 / 2, Reverse Action, Hoho) take
their text from a lambda, `0x1E4D70` (the `_Do_call` of its vtable `0x143B7A8` is `0x1FE090`: `add rcx, 8` / `jmp`).
Its capture, kept in `r14`, points at the pointer to the HUD's side block -- ActionUICtrl's `+0x218 + 0x1440 x side`,
P's block: the fighter's handle at its start (object `+0x20`, control block `+0x40`), the character shown `+0x98`, the
state requested `+0x9C`. For the row of kind 8 (SP1) it asks `0x204320` for the move's name (out, the block's
character and state, 1, slot 0, flags: the call at `0x1E4E8A`) and appends that name to the row's text (`0x1E4ED0`:
`0x90080` (text, the name's characters, their count)). `0x204320` builds a key -- `pl0NN`, `_nml` / `_tra` / `_ura` by
the state (`_htr` by a flag), `_spc_`, the slot, a variant -- and looks it up in a table the exe fills from a list of
its own (`0x201220`: CommonText's `SKILL_SPECIAL_ACT<n>` and a few `skillNamePl...` ids); a key that is not there
leaves the default, CommonText's `BASE_ACT_SPI_UNIQUE1` ("Spiritual Pressure Move 1"). Vanilla Starrk has no
Reawakening, so the exe's list has no `pl033_ura_*` key: in the rework's form 2 both SP rows read the default. (Base
and Gun Form read vanilla's names for states 0 and 1: `Cero Automático` / `The Two of Us Make One` and `Solo
Combinación` / `The Two of Us Make One`. Not changed here.)

**Z.** One site, the append's call: a thunk passes the lambda's `r14` as a fourth argument (the append takes three) to
`z_append`, which hands the stock append `Camarada` (8 characters) in place of the game's when `z_wolf` finds the
row's fighter a live Starrk in Wolf Form: the capture is a pointer (`c1_ptr`), its side block one of ActionUICtrl's
two (the singleton's vtable the stock one, in use: `z_side`), the block shows character 33, its handle's control block
is live (the use count at `+8`), and the object is a Starrk in form 2 with at least one wolf (`v_wolf`: the SP1 his
combo table then plays is `rev_sp_atk01_1`). Otherwise the game's characters go through untouched: Sword Form's SP1
(`rev_sp_atk01`), the other three rows (other branches of the lambda), every other fighter. The text is the same in
every language. A line the first 8 times it is set (`Z_LOG_MAX`).

**Why this call.** The name's own call (`0x1E4E8A`) is where a name would be swapped most simply, but main's
senkei_domain work claims it, the SP2 row's `0x1E4F0A` and `0x2047D9` for `pl022.dll` (Byakuya's rows by his stance;
`BalanceLeadTools/senkei_domain/launch/CLAIMS_rows.md`, to be added to `CLAIMS.md` when it ships). Two plugins on one
call cannot both find stock bytes. The append 0x46 bytes later is free, runs only for the SP1 row, and still has the
capture in `r14`; Z neither writes nor checks the claimed five bytes, so both can be installed.

**Checks (optional).** At the start `z_check` compares eight ranges with the stock bytes: the lambda's `_Do_call`
(`0x1FE090`, 9) and start (`0x1E4D70`, 48: `r14` = the capture), its read of the block's handle through `r14`
(`0x1E4DFE`, 13), the row's kind and the block's state and character up to the name's call (`0x1E4E53`, 55), what
follows that call up to the site (`0x1E4E8F`, 65) and after it (`0x1E4ED5`, 11), the append's start (`0x90080`, 24)
and the start of ComponentPtr's assignment, with which the lambda copies the block's handle (`0x95EA0`, 45: the
control block `+0x40`, its count `+8`). One that differs: Z is off with a line naming the first, the site keeps its
stock call (no thunk), the rest goes on. (`0x95EA0`'s first 17 bytes are a required check of N's too, `RVA_N_PASSIGN`,
since 095: a change in those stops the whole start-up at N's line, as before; the 28 after them are Z's alone.) UI
only: Z reads the block and, of the simulation, his form and wolf stock -- as the exe's own flag reader (`0x204050`)
reads a fighter's lanes at the same point --, and writes nothing; what it keeps is a log count.

**Change 230: both SP rows, in every form (Z2).** The owner, 2026-11-11 (his list of six): "6. SP menu names:" --
(Base) SP1 "Lilinette", SP2 "I Envy Your Weakness"; (Gun/Awakening) "Cero Automático", "A Thousand Shots";
(Wolf/Reawakening) "Camarada", "The Two of Us Make One"; (Sword/Reawakening) "Solo Combinación", "The Two of Us Make
One"; (Post-Kikon Block/Reawakening) "Solo Combinación", "Lilinette... I Can Still Fight." (each name on a line of its
own in his message). The SP2 row (kind 9) is the lambda's next branch (`0x1E4EE0`: `cmp ecx, 9` / `jne`): the same
name's call with slot 1 (`0x1E4F0A`, `pl022.dll`'s planned claim: not touched, not read) and the same append of its
characters (`0x1E4F50`, Z2's site; the branch writes `r14` nowhere, so it is still the capture). Z2's thunk is Z's
with `z_append2`. Both rows now go through `z_do`: when the row's fighter is a live Starrk in any form (`z_starrk`:
220's `z_wolf` without its Wolf Form test), his name for the row (`z_pick`) by his form -- 0 Base: `Lilinette` / `I
Envy Your Weakness`; 1 Gun Form: `Cero Automático` / `A Thousand Shots`; 2: SP1 by his wolves, as his combo table
plays it (`rev_sp_atk01_1` with a whole wolf: `Camarada`; `rev_sp_atk01` without: `Solo Combinación` -- after the
Kikon block he has none: X's cost takes them all and none comes back), SP2 by X's lane (the block done, `X_DONE`:
`Lilinette... I Can Still Fight.`, a move that comes with its own change; else `The Two of Us Make One`). Any other
form, fighter or row: the game's characters, as given. The names are UTF-8, as the game's own text is (its en_US
CommonText has `Cero Automático` and `Solo Combinación`): the same in every language. A line each time the name a
side's row gets changes (`Z_LOG_MAX`, 24 in all; 220-229: the first 8 times). **Checks (optional, after Z's: Z off is
Z2 off).** `z2_check` compares three ranges with the stock bytes: the SP2 branch's kind and the block's state and
character up to its name's call (`0x1E4EE0`, 42 -- Z's tail range ends there), what follows that call up to the site
(`0x1E4F0F`, 65) and after it (`0x1E4F55`, 11). One that differs: Z2 off with a line naming it, its site keeps its
stock call (still claimed), Z and the rest go on. UI only, as Z: of the simulation his form, wolf stock and X's lane
are read; a log count and, per side and row, the name last logged are kept.

**Change 307: Base's two names swapped.** After 306's swap of Base's SP1 and SP2, `Z_NAMES` gives Base's SP1 row `I Envy
Your Weakness` (the counter) and its SP2 row `Lilinette` (her summon); 230-306 had them the other way round. Every other
form's names and every check as before.

### The SP menu's rows lit by his costs (Z3; changes 315 and 317)

The owner, 2026-11-15 03:2x: "Also, SP1 is now grayed out when I have 50 EX, as if it were unavailable, but it is
available. And the opposite for SP2, it appears as available at 50 EX but it isnt. Make sure SP menu reflects SP1 and
SP2 availability properly (50+ EX for SP1, 100+ EX for SP2)"

**How the HUD lights the rows.** The battle HUD's SP availability (`0x1EE350`: the side block, the gauge, its max; its
four callers `0x479019`, `0x6F93BD`, `0x6FA3F0`, `0x6FA93D`) works again when the gauge differs from the one it saw last
(`+0x1410`; the block in use, `+0xA5`): both rows' flags 2 (grey: `+0x1408` the SP2 row's, `+0x140C` the SP1 row's,
`0x1EE9F6`), then in the fighter's first combo table the first node NAMED `sp_atk01` and the first NAMED `sp_atk02`
(`0x1EEA7E`: the two names) light their row (1) when the gauge covers the node's `reiryoku_cost` times a rate:
`sp_atk01` → `+0x140C` (`0x1EEB68`), `sp_atk02` → `+0x1408` (`0x1EEC54`). Characters 20 and 52 have tests of their own,
and the CP recipe's cave (`0x1EEB36` → `0x13A3180`) adds one for character 5; Starrk goes the plain way. The rows read
the flags as `[block + 4 x row + 0x1408]` (`0x1DC390`: row 1 SP1, row 0 SP2).

**What 306 did to it.** Since 306 Base's table (`combo`) plays the counter from the SP1 nodes (`Pad_R_Up`, 50), named
`sp_atk02`, and Lilynette from the SP2 nodes (`Pad_R_Right`, 100), named `sp_atk01` (a node plays the action it is named
after). Its first `sp_atk01` is SP2's (node 13, uid 117) and its first `sp_atk02` SP1's (node 14, uid 116), so each row
read the other's cost: at 50 SP1 grey and SP2 lit, as the owner saw. The moves themselves always went by their nodes'
own costs; only the menu was wrong.

**Z3.** Since 317 the function's entry → a `jmp` to the Z3 thunk (kind 30; 315 took the four calls, kind 29) →
`z3_avail`: the stock function (its trampoline: the two replaced instructions, then on at `0x1EE357`), then `z3_fix` --
for a side block of ActionUICtrl's showing a live Starrk (Z's `z_starrk`, so Z3 needs Z on) whose SP1 row is grey and
SP2 row lit, SP1's lit and SP2's grey. In every form his SP1 costs 50 and his SP2 100 (`combo`, `evo_combo`,
`rev_combo`), so one row lit means SP1's; both lit, or neither, stay as the game has them -- whichever of his tables the
HUD reads. A line when a side's rows are set so, and again after they were anything else (16 a session, `Z3_LOG_MAX`).
UI only: Z3 reads the block and writes the two flags its rows read; nothing else, and not his form.

**Why at the entry (317).** On main (2026-11-15) Yumichika's `pl015.dll` -- its mod E, the alt Kikon's SP-bar lock, on
in main's V1.7 -- takes the first of the four calls (`0x479019`, its rel32 `0x47901A`, 4 bytes) for its gauge stub
`0x13A3A00`, which calls `0x1EE350` itself; the host refuses one of two claims on the same bytes, and with 315's four
call sites the whole plugin would have declined there. At the entry every caller passes through Z3, that stub's call
too, and no claim on main names `0x1EE350`..`0x1EE356`. The two instructions are whole, neither has a rip-relative
operand, and no branch of the function leads back into them, so they run as well from the trampoline. Nothing else
changes.

**Overlaps.** Checked against main at the branch's base (315) and again on 2026-11-15 (317): no row of `CLAIMS.md` or
`BERG_CLAIMS.md` names `0x1EE350`..`0x1EE356`; on main `CLAIMS.md`'s row for `0x479019` (`V1.3 exe recipe` (pl015),
today `pl015.dll`'s mod E) is the reason 317 left the call sites. `CLAIMS_rows.md` has the CP recipe's 15 bytes at
`0x1EEB36` inside the function, which Z3 neither reads nor writes; `rapidreverse.dll`'s two sites (`0x1EF34E`,
`0x1EF470`) are in the next function, the Reverse bar's (`0x1EED50`). Clean_EXE and the installed exe hold the same
bytes at the site and in the eight ranges.

**Checks (optional).** At the start `z3_check` wants Z on, then compares eight ranges with the stock bytes: the
function's start up to its block test (`0x1EE350`, 116), its reset of the two flags (`0x1EE9F6`, 20), the two names
(`0x1EEA7E`, 20), the `sp_atk01` branch's two pieces up to its `+0x140C` (`0x1EEB45`, 45; `0x1EEB83`, 23), the
`sp_atk02` branch's two up to its `+0x1408` (`0x1EEC17`, 71; `0x1EECE9`, 19) and the rows' read (`0x1DC43C`, 8). One
that differs (or Z off): Z3 is off with a line naming the first (0 for Z), its site keeps its stock bytes (still
claimed), the rest goes on.

### His victory after the Kikon block (X2, with X; change 291)

The owner, 2026-11-14 19:3x: "I need you to add a victory screen for Starrk post-kikon block. Use the exact same
animation/cutscene as he has for his current reawakening victory screen, but remove the wolf from the screen. For his
voice line, have it be "Lilinette..." which I believe can be both his english and japanese signature move with no
konpaku voice line."

**How the game picks a victory.** The battle flow's win step (`0x6B0910`) names the winner's victory with `0x4B52B0`
(the fighter, the name's place): `ct_win_y` (`.rdata` `0x1463838`), a special name for two other fighters (`ct_win_1_y`
for character 20 with a flag, `ct_win01` for character 0 in form 1), or `ct_win01` when the demo registry has none of
them for him. CanAct (`0x4A2D50`) is that test: it builds the full name (`0x4AE510`: `pl033_`, the form's prefix --
`rev_` in form 2 --, the name) and looks for it among the demos the battle loaded (the registry `[0x141CE1D68]`; the
battle's set-up loads every `Demo/pl033_*` package the file registry lists, as 162's `pl033_rev_ct_block`). The flow
then plays it (`0x477DB0`: CanAct again, then DoAct `0x4A2AE0`, which posts `DEMOPLAY_` and the name); when that fails,
`ct_win01` the same way. For Starrk in form 2 the victory is `Demo/pl033_rev_ct_win_y`: two casts, him (`Cast00`) and
the wolf (`Minion00_00`, `pl033_wep02_00_00`, whose act `minion00_evo_ct_win_wp02` carries its `P033_Wolf_00`). Nothing
in the data tells the weakened state from the rest of his Reawakening (the demo rows' `syntax` variables are about
costumes, transformations and the opponent; DemoSwap's conditions about the opponent), so the plugin names another
package.

**X2.** One site, the call of `0x4B52B0` (`0x6B2FD7`, its only caller): a 12-byte thunk to `x2_name`, which runs the
stock call and then, when the winner is a live Starrk (`a_starrk`) in form 2 whose X lane is `X_DONE` (the Kikon block
happened: weakened until a new Reawakening zeroes the lane) and the stock's name is `ct_win_y`, asks CanAct about
`ct_win_x_y` (a string made for it with the game's constructor `0x8DFE0`, then `1, 1`, as the game and main's
`pl005_gauge.c` call it; CanAct destroys its argument). When the registry has `pl033_rev_ct_win_x_y`, the stock's string
is destroyed (`0x8BE40`) and made again with `ct_win_x_y`: the flow plays the new victory. Otherwise -- another fighter,
Base, Gun Form, before the block, a name not `ct_win_y`, the package not installed -- the name is the stock's. A line
each time it is asked for a Starrk (16 a session, `X2_LOG_MAX`).

**The package.** `Overlay/Demo/pl033_rev_ct_win_x_y.tdemopkg` is `pl033_rev_ct_win_y` without the wolf: its cast line
(`access1`), its CastUpdate (`evt5`), its act slot (`demo_act1`, empty) and its list event (`demo_listevt1`) out -- the
one-cast shape of 31 shipped packages (287's rule: an act slot per cast, every list event below the cast count) --, and
one Voice row: `pl033act00143_1` on frame 110, a copy of the stock intro's Voice row (target player 0). That event is in
his voice banks in both languages, the stock ones and this folder's: his Sword Signature without a Konpaku
(`3_rev_attack_rev_atk_ex02_1`) plays a random container of two lines, and this is the one that says "Lilinette..." (the
other is `pl033act00144_1`). Frame 110 is in the camera's close-up of his face (about 70 to 205: one continuous move, no
cut), where his jaw parts slightly (110 to 185: the face clip has no speech, a slow open and close). His Reawakening
victory had no line (291 took the game's victory voice for it to be `pl033_win_rev`, not in his banks; 314 found it:
after the cutscene the game asks for `pl033sys0020N_2`, which 314's banks add: the version README's 314).
`Overlay/Fnames/file_exist.htable` has the package's row.

**Why this call.** `0x4B52B0` decides the name, so its one call is the narrowest place: nothing else calls it, and the
play (`0x477DB0`), CanAct and DoAct stay as they are. `pl005.dll` detours CanAct and DoAct without claiming them (main's
`CLAIMS.md`, "Hooked but not declared"), so X2 neither hooks them nor reads their bytes; it calls CanAct as the game
does.

**Overlaps.** Checked against main at `fae3a5b` (2026-11-14 21:31 +0100): no row of `CLAIMS.md`, `BERG_CLAIMS.md` or
`CLAIMS_rows.md` and no source of main names `0x6B2FD7`, `0x4B52B0`, `0x477DB0` or `0x1463838`, and nothing is claimed
or hooked within 0x80 bytes of X2's ranges but `dinput8.dll`'s ROOM3 diagnostic hook at `0x6B3026` (7 bytes, the win
step's default tail: `CLAIMS.md`'s "Code, not declared by the master"), 0xC bytes after X2's last range
(`0x6B2FDC`..`0x6B3019`), which X2 does not read. Main's `demoskip.dll` skips a victory online by its demo's name
(`ct_win` in it): `ct_win_x_y` is skipped as `ct_win_y` is. Clean_EXE and the installed exe hold the same bytes at the
site and in the five ranges.

**Checks (optional).** At the start `x2_check` compares seven ranges with the stock bytes: the battle flow's lines
before the site (`0x6B2FC6`, 17: the winner `[r15+0xB90]`, the name's place `[rbp+0x598]`) and after it (`0x6B2FDC`, 62:
its play of the name, the fallback `ct_win01`'s), `0x4B52B0`'s start (63: its `ct_win_y`, the constructor), `0x477DB0`
up to its destruction of the name (104: copy, CanAct, copy, DoAct, destructor), the `ct_win_y` string (9), and the
constructor's and the destructor's starts (24 each: P's 185 arrays). One that differs: X2 is off with a line naming the
first, its site keeps its stock call (still claimed), the rest goes on. Looks only: X2 reads his form and X's lane, and
writes the name the flow plays and a log count.

### Starrk's left wolf (J1, J2, J3; change 081)

The owner, 2026-10-29 09:14 (his test of 080): "It is only light 1"; lights 1-2-3 should be the wolf of the vanilla
heavy string's Signature follow-up (`rev_atk_ex03`: "a 3 part animation for the move, where there wolf dashes through
the opponent 3 times"), with its timing; the dash light "does not lead into anything. It also does not track. It should
run and track to the opponent, like vanilla Starrk wolf Signature move does".

**Why only light 1 (080).** Every follow-up of a wolf move in `rev_combo` has `hit_combo_stop` = `guard_combo_stop` =
1, so the node gate `0x140423090` (`0x423CE2`..`0x423DC0`) lets it start only when Starrk's status block (`+0xBB0`)
holds his current action's hit byte `+0x704` or guarded byte `+0x708`. Only the fighter's own "my attack hit"
(OPlayableBase +0x240, `0x496DE0`: `0x498528` / `0x4990A2`, which also clear `+0x706`, "neither hit nor guarded") sets
them, and the action change (`0x46D370`) clears them. A minion's attack runs OMinionBase +0x240, `0x43CC80`, which calls
its owner's on-hit `0x4B0430` (at `0x43D1B1`; the owner's SP-gauge gain, `reiryoku_add_attack`) or on-guard `0x4B0750`
(at `0x43CE65`) with (owner, hit info, record) and never touches his bytes.

**J1 / J2.** Each call goes through its own thunk (`tools/b081/asm/j_thunk.s`; entered with rsp = 8 mod 16 and the
handler's return address on top): `sub rsp,0x48`, rcx / rdx / r8 / r9 kept at `[rsp+0x20..0x3F]`, `j_note(rcx = the
owner, rdx = r12 = the minion, r8d = 0 a hit / 1 guarded)`, the four reloaded, `add rsp,0x48`, `jmp` to the stock
callee, which returns to the handler with its own answer. `j_note`, for Starrk's live left wolf (`minion02`: owner id
33, the owner alive and a live Starrk, the call's owner) whose action belongs to the wolf move he is in -- `wolf_p1` in
`rev_atk_lo01w`, `wolf_p2` / `wolf_p2b` in `lo02w`, `wolf_p3` in `lo03w`, `wolf_bite` in `da01w` --: `+0x704` (a hit)
or `+0x708` (guarded) := 1 and `+0x706` := 0, the bytes his own hit writes, so his follow-ups open as after his own.
Any other wolf hit (a wolf from a move he has left, a hit while he is hit) is logged and counts for nothing.

**Since change 086** each wolf move of his is a command the left wolf takes when it is free (K, below), so its attack
may come in a later move of his, or after he has left his (his moves can be left from their frame 3): a hit or guarded
hit of any of the left wolf's attacks (`wolf_a1`..`a4`, `wolf_a1b`, `wolf_bite`; since 090 `wolf_x` / `wolf_xr`, its
explosion, which counts only for his Signature that set it off -- and his Signature only that) counts for whichever
wolf move he is
in, and `j_note` also marks the wolf's attack as connected for K (lane `+0x1A1C` bit 8, `K_HIT`), whatever he is doing.
083's own wolves (`wolf_p1` / `p2` / `p2b` / `p3`) keep their pairs; the run (`wolf_ar`) and the run off (`wolf_aw`) have
no hit. `wolf_a2b` gave way to `wolf_a1b` (the dash light leads into light 1).

**Since change 088** `j_note` takes Starrk's live right wolf (`minion03`) too: a hit or guarded hit of its attacks (the
spin `wolf_h`, the bites `wolf_bite` / `wolf_bite2`; since 090 its explosion `wolf_x`) counts for whichever wolf move
he is in -- now also his heavy and SFA (`rev_atk_hi01w` / `rev_atk_hi03w`, wolf moves 6 / 7; since 090 his Signature,
`rev_atk_ex01_l` / `_r`, 8 / 9, which counts only its own wolf's blast, and a blast counts only for it) --
and marks its attack as connected for K (lane `+0x1A54`
bit 17, `R_HIT`); the spin hits nine times and logs once an attack (`J -- P1's right wolf (wolf_h) hits: it counts for
his rev_atk_hi01w ...`). The left wolf's hits count for his heavy and SFA as for his other wolf moves.

**Since change 085** the left wolf that stays out (K, below) makes every wolf move itself, and the moves' own wolves
below leave at once (or, with no left wolf out, become it): J3's chain described here is 081..084's. J1 / J2 count the
new attacks the same way: `wolf_a1` in `rev_atk_lo01w`, `wolf_a2` in `lo02w`, `wolf_a3` in `lo03w`, `wolf_a4` (and
`wolf_a1`, light 4's dash when the wolf was not in light 3's hover) in `lo04w`, `wolf_bite` in `da01w`; the run
(`wolf_ar`, as `wolf_run`) has no hit. The run's bite (within 1.7 m from its frame 2, or on 45) is K's now.

**J3 (in L2's per-frame update; 081..084).** For Starrk's live `minion02`, before the stock update (game state only: his move and
his move before, the two clocks, the two positions; nothing kept between frames). His move is the act his clock runs in
(`[[f+0x448]+0x3B0]+0x60`, as D1 reads it), not the name at `+0x1370`: FighterUpdate refreshes that name before its
combo step plays the next act, so on an action's first frame it still names the one before (then that is his move
before; else `+0x1388` is, which the action change copies from `+0x1370` at `0x48C538`). Since change 082 (the
independent review of 081: 081 read `+0x1370`, and on light 2's first frame -- his clock 0, the name still light 1 --
sent light 1's wolf away as an older one); J1 / J2 take his move the same way, so a wolf's late hit on that frame no
longer counts for the new move (whose bytes `0x46D370` has just reset):
- light 2's own summon (`wolf_new2`: hidden, gone on its frame 6) leaves (`wolf_off`) when his move before is light 1,
  whose wolf goes on; else it becomes `wolf_p2b` (the dash with the appear burst: light 2 after heavy 1 or after the
  dash light). Light 3's (`wolf_new3`) the same with light 2 and `wolf_p3`. When he is no longer in that light (hit at
  once), it stays hidden and is gone on its frame 6;
- light 1's wolf plays `wolf_p2` when he is in light 2 coming from light 1, and light 2's (`wolf_p2` / `wolf_p2b`) plays
  `wolf_p3` in light 3 coming from light 2: one wolf through the chain, its acts blending (fusion 3);
- the dash light's wolf (`wolf_run` / `wolf_bite`) leaves with its burst (`wolf_out`) when light 2 starts;
- in a wolf move, a wolf of another move leaves at once (`wolf_out`): light 1's wolf when light 2 comes after heavy 1,
  the last chain's on a new light 1; a wolf of his move leaves when its clock runs 12 frames past his (summoned on his
  frame 1, its clock is about his - 1; the minion hit handler gives him the hit's stop too -- `0x43CF67`..`0x43D09C`
  add the record's `hit_stop_time` to his `+0x11E0` --, so 12 leaves room for the bite's 10; 081 had + 1; since 083:
  the owner's 082 log shows the wolf's hit does not stop his action clock -- a bite at the dash light's +11 was
  followed by light 2 at +12 --, so that write is not his hit stop, and 12 stays as a margin);
- `wolf_run` plays `wolf_bite` from its frame 2 when its object is within 1.7 m of his rival's (horizontal; both by
  GetWorldPos `0x8B5B80`, the getter the stock wolves and main's netcode use; 16-aligned buffers), or on its frame 45
  wherever it is (also when he has left the dash light).
The actions play through the minion's own vtable +0x220 when it is the stock `0x907080` (L's check; every battle
minion is an OMinionBase, OMenuMinionBase is the menus'); J logs only what it played.

**The data (081).** The left wolf's (`minion02`) actions: `wolf_p1` / `wolf_p2` / `wolf_p3`, the vanilla `rev_atk_ex03`
wolf (`pl033_evo_atk_ex03_wp02`) mirrored to start at his left and cut at its dashes (ex03 frames 8..26, 26..44,
44..58; `p2` / `p3` start on the pose the part before ends on; since 083 they hold it 13 / 8 frames before the dash, so
-- played on his frame 1 -- the dash back lands on light 2's frame 14 and the leap on light 3's 10, the vanilla lights'
hits, and `p1` / `p2` wait 14 / 8 frames on their last pose, gone on 33 / 39 (`p3` on 21); 081: 3 / 3, 8 / 8, gone on
27 / 29 / 16), each with ex03's hit (350, fix 40 / guard fix 40, hit
stop 2, a 90° fan of 4 / 4.5 / 5 m on the spawn, its direction mirrored), sounds and effects on ex03's frames;
`wolf_p2b` = `wolf_p2` with the appear burst; `wolf_new2` / `wolf_new3` hidden, gone on frame 6; `wolf_run` = the
vanilla Signature's run (`pl033_evo_atk_ex01_loop_wp02`) carried forward at 0.33 m / frame, turning toward the
opponent (RotateSpeed 3), with the afterimage, smoke and sparks; `wolf_bite` = the vanilla pounce
(`pl033_evo_atk_ex01_out_r_wp02`) turned so its snap lands straight ahead, 150 on a 1.1 m sphere on its head with the
vanilla dash light's hit settings; `wolf_off` hidden at once, `wolf_out` the burst, then hidden. Starrk's
`rev_atk_lo01w` / `lo02w` / `lo03w` / `da01w` summon `wolf_p1` / `wolf_new2` / `wolf_new3` (at ex03's spawn, 0.5 m
ahead of him) / `wolf_run` (1 m to his left, 0.5 m ahead) on his frame 1; the next press is taken on 20..28 / 26..34 /
28..36 / 12..40, each ends on 46 / 56 / 50 / 44 (since 083: lights 1 / 2 the vanilla lights' windows and ends delayed by
the hit stop his own vanilla hit puts on him (8 / 6), which the wolf's doesn't; light 3's placed as long after its one
wolf hit (10) as vanilla's after its last (22, stop 10); 081: 12..17 / 13..18 / 16..26, ends 38 / 40 / 36); lights 2 and 3 keep his facing. `rev_combo` node 89 (`atk_hi01`) gets
181 (`atk_lo02w`) before the Sword Form light 2 (the review of 080: Wolf Form had lost heavy 1 -> light 2).

### Starrk's two wolves stay on screen; both are commanded attackers (K, with L2 and W2; changes 084, 085, 086, 087, 088, 089, 090, 092, 094, 095, 096, 126, 128, 263, 273, 282, 299, 300)

The owner, 2026-10-29 12:39 (his test of 082): "the goal is that in wolf form: the wolves stay on screen, Starrk won't
fight with swords while wolves are active". The spec: "two wolves (one on his right, one on his left) do the fighting
while wolf stock is active"; "Wolves will disappear upon being struck by an enemy and re-materialize by Starrk's side"
(V of DMC5). 15:55 (his test of 084, change 085): lights 1 / 2 / 3 / 4 on the vanilla ex03 wolf's four hits, landing in
the idle instead of bursting; the dash light's wolf "should stay at the opponent"; from a distance "It should stay
tracking the opponent". 18:29 and 18:46 (his test of 085, change 086): the dash light "should always run to the
opponent ... It should run directly to them"; "Dash light should lead into Light 1"; "Light 4 should bite through the
opponent and land back on the ground"; the wolves "should still face the opponent when Starrk is back stepping or
walking backwards ... slowly back up naturally"; "If Light 1 whiffs when used next to Starrk, it should return to
Starrk ... The only way it should chase or "lock on" to the opponent from a distance is with dash light"; "if dash light
whiffs use the animation for vanilla Starrk whiffing signature Wolf, where the wolf runs upward and reappears next to
him"; a locked wolf "should chase them and stay locked onto them"; "Starrk should also be fully actionable and not have
to stop while commanding the wolves".

No new site. In L2's per-frame update (before the stock update), for Starrk's live `minion02` (the left wolf) and
`minion03` (the right wolf), K keeps two persistent wolves while he is in Wolf Form (form 2 with wolves in stock, lane
`+0x1A38`):
- **Their points**: 1.8 m to his left / right and 0.3 m ahead, in his own frame (his world yaw y from GetWorldRot
  `0x8B5D00`, Euler, radians: forward (sin y, cos y), his left (cos y, -sin y)).
- **Summons** ("heartbeats", the data): his walk, run_in and step actions, the Reawakening cutscene's end
  (`evo_ct_revolut` frame 712), SP2's (75) and the Sword Form Signature's (50) summon `minion02` / `minion03`
  `wolf_k_in` at the points, his five wolf moves the right one; each conditioned `NOW_UNIQUE_1>0.0` (wolves in stock).
  `wolf_k_in` is hidden and gone on its frame 6 unless K keeps it: it becomes `wolf_k_up` (the burst, then the idle;
  since 126 the struck wolf's puff on its 1 and the wolf in it from its 11) when no live wolf of its side was seen this
  frame or the last, else it leaves (`wolf_off`). His wolf moves also summon
  their own left wolf (083's: light 1 `wolf_p1`, lights 2 / 3 / 4 `wolf_new2` / `new3` / `new4`, the dash light
  `wolf_run`, all hidden at first): with a left wolf seen this frame or the last it leaves unseen (`wolf_off`); with none
  it is placed at his left point and becomes the left wolf (`wolf_k_up`), which then takes the move.
  Since 142 (the owner, 2026-11-05 21:35: "Starrk still has the issue of wolves not appearing until he moves after
  reawakening or attacking") his Wolf Form idle too: `rev_ntrl_in` on 1 and 16, `rev_ntrl_loop` on 1 of every turn of
  its loop (the data's layers `rev_ntrl_in_act` / `rev_ntrl_loop_act` on plcom's mains). `rev_ntrl_in` is the
  Reawakening cutscene's next act (`evo_ct_revolut`'s `next_name`): the cutscene's frame-712 heartbeat falls inside its
  demo, which fires its own copy of his action's events (`demo_act0`'s `act_evt`, keyed by component uid: the Revolut
  and NonInput only, not 084's two heartbeats), so it brought the wolves only when his act ran on past the demo's end
  (his sessions: at once in some Reawakenings, 1.2-1.9 s later with his first move in others; N saw no summon at 712 in
  the late ones); the idle's now brings them as the cutscene ends. No plugin change: K keeps an idle heartbeat as any
  other (`wolf_k_up` when no wolf of its side is out, else `wolf_off`); its start-up line still lists the older
  heartbeats.
- **Lane `+0x1A1C`**: bit 0 / 1 a live left / right wolf this frame (each sets its own), 2 / 3 the last frame's (W2's
  per-frame call moves them and keeps every other bit); bit 6 (`K_ENG`) the left wolf is with the opponent; bit 7
  (`K_CMD`) with bits 20..31 (16..31 before 090): the low 12 bits (16 before) of his action serial (`+0x918`) of his
  last wolf move -- each move one command -- or Signature (12 bits: only 4096 actions with neither in between would
  read as the same move again, and entering Reawakening zeroes the lane); bits 16 / 17 (`K_ARM_L` / `K_ARM_R`, since
  090) his last wolf command was the left / right wolf's; bits 18 / 19 (`K_ABLE_L` / `K_ABLE_R`, since 090) that wolf
  can explode now (the Wolf Form Signature, below); bit 8 (`K_HIT`) the left wolf's attack hit or was guarded (J1 /
  J2's `j_note`; cleared when an attack
  starts); bit 9 / 10 (`K_PEND` / `K_PDASH`) a light / dash light command waiting for the left wolf (the later replaces
  the earlier); bits 4..5 (`K_NEXT`; bits 11..12 in 086) the chain's next light after a hit (1 light 2, 2 light 3, 3
  light 1 after the bite (087), 0 light 1); bits 11..15 (`K_REC`, since 087) the frames of the left wolf's recovery
  left. Entering Reawakening zeroes
  the lane; a left wolf appearing at his side clears bits 4..6 and 8..15 (a heartbeat's then takes the wolf move he is
  in, a move's own wolf that move); one leaving, the same; out of Wolf Form 9 / 10 (no command waits), since 090 also
  16 / 17 and each wolf's own of 18 / 19.
- **His commands** (since 086; his wolf moves can be left from their frame 3, `CancelTiming`): each wolf move of his
  (a new action serial) is a command, a light or the dash light, which the left wolf takes as soon as it is free -- at
  once from its idle, its run, its backing walk, a tail, `wolf_k_up` once its burst has played (its frame 2); from the
  bite once its hit has landed (a light: light 1 from the hang, `wolf_a1b` = `wolf_a1` blended in over 6 frames); light
  4 (`wolf_a4`) from light 3 in its hover (frames 14..37) once light 3 has hit; otherwise after the attack it is in
  ends. A light is the chain's next one -- light 2 after light 1, light 3 after light 2 (also from the bite: light 2
  after light 1 from it) -- when the light before it hit or was guarded and the wolf is still in its tail, the idle's
  first 36 frames after it (12 before 089) or the first 12 frames of a run giving way from there (since 089 also of a
  backing walk following them), whatever his move was; else light 1
  (from where the wolf is). The dash light is the run (`wolf_ar`). Since change 087 (the owner, 23:13: "i can move,
  block, etc. but i cant move and do another light string and loop combo. The wolves recovery frames at the end of
  their moves shouldn't be affected by Starrk's actions"; his 086 session: light 1 one frame after light 4 landed, 47
  times) the wolf recovers from each attack: its end sets the recovery's count in lane `+0x1A1C` (bits 11..15,
  `K_REC`) -- 20 frames when the attack missed, 28 when it hit or was guarded --, counted down one a running frame (dt
  above 0; one per update -- dt is 1.00 a frame in his logs, in a slow motion it would run ahead of the game's time)
  of the wolf's idle, run, backing walk or `wolf_k_up` after its tail (in the lane, not by those actions' clocks: the
  game's clock of a looping action starts over with each loop -- the backing walk's every 20 frames -- and each action
  anew; a tail cut short to give way, the opponent moving through it, starts the count early); a new
  attack starting or the dash light's run off re-forming the wolf clears it. Meanwhile it takes only the chain's next
  light -- after the bite light 1, from its hang (`wolf_a1b`) and since 087 also from its landing (`wolf_tb`, then
  `wolf_a1`; not from the idle after it, which would outlast the bite's stun) --, a new string, light 1 or the dash
  light, waits, and a command it cannot take
  is dropped (a line), as is one waiting when an attack ends with no chain to go on (a miss, light 3 without the dive,
  light 4) and one pressed during the dash light's run off; a dash light pressed while the wolf attacks is dropped at
  once and a light waiting for the chain stays (086 let the later press replace it): his presses are his own moves,
  they no longer cut the wolf's recovery. After a miss a new string comes about where his lights' `CancelTiming` let
  him start one before 086 (light 1: 16 + 11 + 20 = 47 frames for 46; light 4: 20 + 11 + 20 = 51 for 50); after a hit
  or a guard the 28 frames put a new string's first hit (light 1's on its frame 7, the dash light's bite on its 6 at
  the earliest) after the opponent can act again, however late in its window the last hit landed (his 086 session:
  the opponent free 41..44 frames after a wolf hit; light 1 hit on its 15: a new light 1 lands on 16 + 11 + 28 + 7 =
  62, they are free on 15 + 44 = 59; light 2 on its 19: 68 for 63; light 4 on its 14: 66 for 58). A move
  whose own wolf becomes the left wolf (none was out) is its command -- by his act, or, when he has left the move
  already (from its frame 3), by the summon's: `wolf_run` the dash light, the others a light.
- **The attacks** (wolf085 / wolf086's clips) are canonical: the object stays put (ido unkeyed) with its +z where the
  attack goes, and K places it: in the attack's lead-in (light 1's first 6 frames, light 2's 13, light 3's 8) it turns
  it toward the opponent, 0.55 rad a frame, in place; then while the wolf travels (light 1's frames 6..12, 2's 13..16,
  3's 8..11, 4's 0..10) it moves it so the clip's point (light 1's landing, 2's, light 3's leap over them, light 4's
  head at the impact) meets the opponent -- 1.5 m past them for the dashes, 0.6 m for the leap, 0.5 m for the dive --
  by the error over the frames left, at most 1 m over the window (since 086; 085's 0.45 m a frame reached light 1 from
  ~7 m). The hit is ex03's fan on the object (90 deg, 4 / 4.5 / 5 / 4 m; light 4's since 086 light 3's component, which
  connects -- vanilla's fourth was the explosion's marker and never hit), so it moves with it. Light 4's dive is carried
  on 1 m past the opponent and lands there (wolf086). On the attack's end frame (16 / 22 / 46 / 20; the bite's 24) K
  moves the object onto the pose's hips and turns it as the pose faces (`K_A_RB`, the clips' end poses in their object's
  space) and plays the tail (`wolf_t1`..`t4` / `wolf_tb`), whose first frame is that pose there: nothing jumps; the tail
  eases into the idle's first frame and then the idle plays. A light that hit or was guarded keeps the wolf with the
  opponent and sets the chain's next light; one that missed sends it back to his side (since 086; 085 kept it with the
  opponent after any attack). K moves one only when it can also play its act; the data hides an attack 3 frames past
  its end, so one K cannot move vanishes.
- **The dash light** (since 086): the run is steered at the opponent 0.35 rad a frame (its own turn locked in the data;
  the game's root motion carries it 0.33 m a frame along its facing: a 0.94 m turning circle) and bites (`wolf_bite`,
  turned at them 0.5 rad a frame until its snap on 4) from its frame 2 when it is within 1.7 m of them (horizontal) and
  faces them within 0.8 rad -- or, with them inside its turning circle (closer than 2 x 0.94 m x |l| / d, l their
  offset across its facing: its run would only circle them; circling them it faces them at best 80 degrees off),
  within 1.45 rad --, on its frame 45 however it faces; on top of them (within 1 cm) it runs on (the review: a bite on
  frame 2 snapped 38 degrees off them; its re-checks: facing them within 0.8 rad alone, it circled one beside it until
  45; a bite on top of them snapped 180 degrees off). On the bite's frame 10 its
  hit has landed or not: a hit or a guarded one keeps the wolf with the opponent (the hang drops into `wolf_tb` on 24);
  a miss -- and a run that has not reached them by its frame 45 -- runs off upward (`wolf_aw`: the vanilla Signature
  wolf's whiff, `pl033_evo_atk_ex01_out_wp02`, hidden from its 25) and re-forms at his side on its 26 (`wolf_k_up`).
- **With the opponent**: the left wolf's point is 1.8 m from the opponent toward where it is -- but while they walk,
  run, dash, step or flash-step (their action's name) and it stands in their way to him (less than 2.0 m in front of
  them toward him -- its own 1.8 m too -- and not beyond him, within 1.7 m of the line from them to him), 1.6 m to its
  side of that line (his left when on it) and 0.82 m in front of them toward him (still 1.8 m from them): it gives way
  -- from a tail or the chain's hold too, the chain going on --, running there (never backing up then), and keeps up
  with them at their flank; once they are past it chases them (since 086, the review: one standing between them backed
  up and was run through; its re-checks: not while everyone stands -- the bite's hang drops in front of them --, the
  point on its 1.8 m, no stop-start; one keeping up with them on its point straight in front of them backed through
  him; giving way ended the chain). It goes to its point when that point is more than 0.9 m away (since 086; 085: when
  they were 3.2 m from it) -- holding in the idle while the chain's window is open (a light that pushed them away does
  not end the chain) unless it gives way -- and runs or backs up onto it, keeping up while they move; it never
  re-forms.
- **Following** (since 263 a wolf at his side faces as he does, standing and backing up: "Change 263" at the end of this
  section says what this paragraph no longer does): `wolf_k_up` turns into the idle (`wolf_k_idle`, looping, turning
  toward the opponent) on its frame 76,
  or goes to its point from its frame 12 when far (as an idle wolf, below); an idle wolf (and 084's `wolf_k_wait` /
  `k_drop`) more than 1.2 m from its point (0.6 m while he walks, runs, steps, dashes or flash-steps; 0.9 m with the
  opponent) goes there. When the point lies within 70 degrees of straight behind -- behind the way the wolf faces the
  opponent when it is with them, else behind his facing (his walk back, his back steps) -- and within 4.5 m, with the
  opponent (not giving way) or while he moves, it backs up (since 086: `wolf_k_back`, the backing walk -- wolf086,
  authored: the game has no wolf walk --, its own turn locked): K turns it to face away from where it goes at most 0.25
  rad an update (it backs straight: its feet do not slide sideways) and moves it toward its point 0.035 m an update
  times the cosine of the turn it has left; it runs when the point comes more than 80 degrees off straight back, goes
  beyond 4.5 m, or it has to give way. Else it runs (`wolf_k_run`, the stock run loop in place, its own turn locked): K
  turns it toward its point at most 0.45 rad an update and moves it 0.30 m times the cosine of the turn it has left (it
  faces the way it goes), and within 1 m of a point behind it -- while he moves, or with the opponent when it faces
  them -- it backs up the rest (he standing, it runs onto it and turns there). Both through the
  minion's own SetWorldPosition / SetWorldRotation (its vtable `+0x28` = `0x8B4450` / `+0x30` = `0x8B45B0`), times the
  update's dt up to 1 (dt is 60 / max(fps, 60): never above 1). A running or backing wolf goes on while he moves and
  idles again within 0.3 m when he is not moving, or on its point (within 0.01 m: he has not moved since the last
  update; with the opponent only there). A running wolf not with the opponent more than 8 m from his point while he is
  not moving re-forms there (`wolf_k_up`). Nothing moves in an update whose dt is not above 0 (a hit stop, a freeze).
  Since 089 K takes each wolf to its height -- with the opponent theirs, else his; in an attack the opponent's (without
  one his); theirs only within 8 m of his (`K_Y_BAND`: beyond it -- a throw or a cutscene carrying them far off, or he
  launched high above them -- a wolf keeps its own height; the review's re-check: going to his there took a wolf with
  an opponent on the ground 8 m up off them, its hit 4.5 m above them) -- up and down 0.30 m an update (a frame of the
  game, in an attack too), and a wolf that re-forms at his side appears at his height (085..088 never put a wolf above
  his height and brought one more than 0.3 m above him down 0.15 m an update: the owner, 03:57, "the wolves stay on the
  ground when opponent and myself are higher in the air, they should follow us up without me having to respawn them";
  the independent review of 089: at 0.15, x 0.85 in an attack, a wolf's hit came 1.3 m above an opponent who had just
  landed).
- **Appearing** (change 126; the owner, 2026-11-04 02:17: "I like the blue fade used for when they get hit by the
  opponent, maybe we can simply use it for wolves disappearing and reappearing?"). `wolf_k_up` -- every wolf that
  appears: a kept heartbeat (the Reawakening's on its 712, the Sword Form Signature's, his walk / run / steps), a struck
  wolf's return, a re-form after an explosion, his wolf move's own wolf -- plays the struck wolf's blue puff
  (`P033_Wolf_00` `4:T04_Ev_Appear` on the thorax) on its frame 1 as before, but the data hides the wolf until its 11
  (`K_UP_SHOW`), its aura and first footstep from there. K opens it to a hit only from `K_UP_SHOW` (`k_open`: before it
  an attack passes, as for any shut wolf; 124: from `K_UP_GO`); it is able (W1's gates) and free for a command from
  `K_UP_GO` (its 2) as before, the command's attack shown at once (out of the puff: the new action ends the data's
  hidden window, as 240 stock windows rely on; to be confirmed in game); to its point from `K_UP_RUN` (12) when far, the
  idle on `K_UP_END` (76). 125's take-over (`K_TAKE`, `wolf_k_take`: the cutscene's kept wolves handed to the Wolf Form
  wolves) is withdrawn: the game makes the Reawakening's frame-712 heartbeat wolves only after the cutscene has ended,
  and in his test of 125 none came then.
- **Out of Wolf Form** (no wolves, or out of Reawakening) every wolf of his leaves (`wolf_out`; `wolf_off` when
  hidden); an attack finishes and leaves at its end (a run off ends itself: the data's `Death` on 33), still his left
  wolf meanwhile (no heartbeat becomes another should Wolf Form come back); no command waits. Since 126 `wolf_out` is
  the struck wolf's fade (`wolf_k_gone`'s, 096): the aura's last frame, its puff on 1, hidden from 1, gone on 75 (124:
  gone on 3, the puff cut short; 125: an afterimage), its act the struck wolf's (the idle once, blend 20; K skips a
  leaving wolf: it holds back no heartbeat); a wolf not shown yet -- `wolf_k_up` on its 0, before its puff -- leaves
  hidden (`wolf_off`, `k_hidden`), as the fade would put its puff where nothing was shown; from its puff on, it leaves
  in the fade. An attack ending out of Wolf Form lands first, as in Wolf Form (`k_attack_end` / `r_attack_end`: the
  object re-based onto its hips, its tail), and leaves from the tail on its next update: `wolf_out` played at the
  attack's end blended its hidden skeleton, and the aura following its bones, back to the attack's start (up to ~5 m).
- **The right wolf** (since change 088; the owner, 2026-10-30 00:55: "When we implement the right wolf, it will need to
  follow similar rules to this wolf. SFA will follow the same rules as dash light, and the heavy will be wolf starrk
  empowered hoho follow up, the wolf spinning, but without exploding. It will act just as the left does with that
  difference. When implemented, the right wolf should be able to heavy attack at any point during the left or light wolf
  string"; the spec's wolf.heavy_combo -- nine hits of 400 -- and wolf.sfa -- two bites of 100): his Wolf Form heavy
  and SFA (`rev_atk_hi01w` / `rev_atk_hi03w`: his story idle, left from frame 3, both heartbeats on his frame 1) are its
  commands, as the lights and the dash light are the left one's. Its state is in lane `+0x1A54` bits 16..26 (W's lane,
  free in form 2; W keeps them when it writes it): 16 `R_ENG` (with the opponent), 17 `R_HIT`, 18 / 19 `R_PEND` /
  `R_PSFA` (a heavy / an SFA waiting; the later replaces the earlier), 20 `R_NEXT` (the heavy goes on from the SFA's
  landing), 21..25 `R_REC` (its recovery's frames left; 0 while it attacks -- 088 held 31, `R_REC_BUSY`, from an
  attack's start to its end, for the shared wait 089 took out), 26
  `R_HFAR` (the spin's wheel not on them); zeroed on entering Reawakening, cleared when it appears or leaves. His last
  wolf move's serial stays `+0x1A1C`'s: the wolf whose move it is records it (each serial is one wolf's command; his
  move's own left wolf, first updated when he is in his heavy or SFA already, leaves that serial to the right wolf).
  The heavy is the spin (`wolf_h`, wolf088's canonical clip of the vanilla Wolf Form hoho follow-up's wolf: its stand
  eased in from the right idle, the leap, the wheel, out of it, then down onto the Signature wolf's landing instead of
  the explosion): K turns it to the opponent on its frames 0..5 and homes its leap (6..11) so the wheel's centre (3.90
  m ahead in the clip) meets them -- at most 1 m farther or across (the lights' homing, `k_home`), shortened when they
  are nearer by up to the leap's own travel there (3.10 m), each frame by its share of the clip's own travel so the
  drawn leap is only shorter (the review: from the SFA's landing its wheel spun 2.4 m behind them); the hit is the
  vanilla wheel's sphere (r 3.0) centred on the wheel, nine hits on 15..39 at 400; on its 12..14 K notes whether the
  wheel is within 1.5 m of them; on its 57 it re-bases it onto its landing's hips and plays its tail (`wolf_th`, into
  the right idle), with the opponent after a hit with the wheel on them, back to his side after a miss or a hit from
  afar (the review: its sphere's edge hit from ~8 m and it locked on; only the dash light locks on from a distance).
  The SFA is the dash light's run (`wolf_ar`, steered as the left's), its first bite (`wolf_bite`, 100)
  within 1.7 m; a miss -- or no bite by the run's 45 -- runs off (`wolf_aw`) and re-forms at his right side on its 26;
  a hit keeps it with them and, on the bite's 10, bites again from where it hangs (`wolf_bite2`: the bite from its 2
  without its travel, 100); on its 22 K re-bases it as the bite (`K_TB_RB`) and plays the landing (`wolf_tb`,
  `pl033_wolf_tb_m` into the right idle); the second bite connected: the heavy goes on from the landing. The rules are
  the left wolf's: a new string -- the heavy, the SFA -- only once it has recovered (20 / 28 running frames of its idle,
  run, backing walk or `wolf_k_up` after its tail, in `R_REC`); an SFA pressed while it attacks is dropped at once (a
  waiting heavy kept); a heavy pressed in the SFA's run or bites waits (taken from the landing when the bites connect,
  else dropped), one pressed in the spin or the run off is dropped at once (no chain after them); a command waiting when
  an attack ends without the chain is dropped; with the opponent it keeps its own point 1.8 m from them, gives way and
  chases them as the left one does. The two wolves take their commands apart: his heavy at any point of the left
  wolf's string leaves the left wolf's command, chain and recovery alone (`rev_combo`: the lights' heavy is
  `atk_hi01w`, no hit needed), and a light never touches the right wolf's. 088 also made a new string of the left
  wolf (light 1, the dash light) wait for the right wolf -- the independent review of 088's first build found the two
  looping (the heavy, a light in its recovery, the heavy again, ...: each new string's first hit inside the other
  wolf's stun, 250 hits in 2400 frames) --; 089 took that wait out (the owner, 03:57: "The rule I didn't ask for was
  for a reason, please remove it. Light string and heavy string should not be locked out from one another ... I will
  handle any loops during fine tuning at the end"): each wolf waits for its own recovery only, and the loop is his to
  tune.
- **The lights' clock** (since change 089; the owner, 03:57: "Slow down the animations a little and allow some room for
  staggering light 1, light 2, light 3 and light 4. It should feel smoother than this."): the data plays the left
  wolf's lights and their tails (`minion02\wolf_a1` / `a1b` / `a2` / `a3` / `a4`, `wolf_t1`..`t4`) at `play_frame`
  0.85, so their animation and their action clock (the game moves an act's time on by dt x `play_frame`, `0x8D78B0`,
  and the clock follows it) run at 0.85 a frame: every frame number of theirs here (the ends 16 / 22 / 46 / 20, light
  4's hover 14..38, the tails' 11) and the data's windows hold on that clock. K turns and homes them a frame of their
  clock at a time (`k_home` with a rate, 0.85 for the lights: the 1 m budget the same a frame of their clock; their
  height a frame of the game), and the chain's window in the idle after a tail is 36 frames (12 before; a run giving
  way from there or a backing walk following them keeps 12: the run's loop is 25 frames and its clock starts over; the
  review's re-check: 088's chain ended with a backing walk's first frame): his staggered presses 0.42..0.63 s after a
  landing in his 088 session were dropped. With the window open the wolf with the opponent still holds its spot (086),
  but follows them when they walk, run, dash or step, or are more than `K_HOLD_D` 2 m from its point (the review of
  089: with 36 frames it stood while a freed opponent walked away; its re-check: or jumped away). Light 4 stays the
  dive from light 3's hover (its frames 14..38: 28 updates at 0.85). (The hoho follow-up: the game takes its shortcut
  only when his current move's hit or guarded byte is set, `0x42DD3A`; J sets them for the wolves' hits since 081: no
  hoho after a whiffed light or spin.)
- **The Wolf Form Signature** (since change 090; the spec's `wolf.signature`: "The last wolf used to attack the enemy
  will explode, dealing immense damage and consuming a wolf stock. Same animation as vanilla."; the owner, 2026-10-30:
  "If light was the last button pressed, it will explode the left wolf. If signature is pressed again, it will explode
  the right wolf. Same applies for if heavy was the last button pressed. So Light + signature = left, heavy + signature
  = right. Pressing signature without a wolf attack prior should have no effect."; "Even a whiff light into signature
  will explode the left, and the same applies for heavy + signature."): each of his wolf commands arms its wolf -- a
  light or the dash light the left (`K_ARM_L`), the heavy or the SFA the right (`K_ARM_R`), the other disarmed; taken,
  waiting or dropped, hit or missed --, and each wolf marks itself able every update (`K_ABLE_L` / `K_ABLE_R`: K's wolf
  of that side in Wolf Form, not exploding, `wolf_k_up` from its frame 2 -- a wolf K re-forms, from its run off or a far
  run, is not able in that update either). The combo table lets his Signature start only through W1's gates (above):
  `start_ex` (and every Wolf Form move's Signature follow-up, which led to the vanilla wolf EX, `atk_ex03`, until 090) →
  `atk_ex01_l` (new node 187: 30, the left wolf armed and able) or `atk_ex01_r` (87: 31, the right one); in its chain
  window (frames 30..50; `rev_atk_ex01_l`'s was 50..50) the other one as any Signature (since 091: 188 after 187 on 31,
  the right wolf armed and able; 151 after 87 on 30, the left one -- 090 asked 33 / 32, that wolf able only, so a
  second press exploded the other wolf: the owner, 2026-10-30 18:44, "it blew up both wolves even though I only used
  one"); each with that wolf seen this frame or the last and a wolf in stock (the handler's own answer to 5). So with
  no wolf command since the last Signature (or since entering Wolf Form) the Signature does not start: no gesture, no
  wolf spent -- one wolf command, one Signature ("I am armed with the signature until I use it or leave wolf
  form"). On the Signature's first update (his act `rev_atk_ex01_l` / `_r`, wolf moves 8 / 9, under a
  serial not yet recorded: recorded then, as a command's; both arms cleared) the wolf of its side, whatever it is doing,
  explodes: the vanilla Signature wolf's pounce (`pl033_evo_atk_ex01_out_l_wp02` / `_out_r_wp02`, its own turn locked)
  from where its body is and facing its way -- the lights', the spin's, the bites', their landing's and the run off's
  clips carry the body up to ~5 m from the wolf's object and turn it up to 2.3 rad on it, so K moves and turns the
  object first (`k_xbase`: `K_XB` / `K_XF`, the hips' place and the body's facing -- head to hips -- on each frame of
  those clips, from the shipped clips; the spin's facing 0, its wheel facing the way it rolls) and plays `wolf_xr`
  (`minion02\` / `minion03\`: no blend, the object having moved under the pose); otherwise (the idle, a tail, a run)
  `wolf_x`, its blend from the pose where it stands as vanilla's explosion's (fusion 5) --, which K turns at the
  opponent 0.5 rad a frame on its frames 0..3 (`K_X_TURN`, `K_X_AIM`; frame 0 on the Signature's own update, in the same
  placement as the re-base) and keeps at an attack's height (089's); the data's blast on its frame 10 -- a sphere of 3 m
  on it, 2000 once; the vanilla bomb's guard damage 400, stun 44 / guard 26, hit stop 12, attribute 虚 --, the vanilla
  bomb's burst, flash and sound; hidden from 13. Its waiting command is dropped (a line), its chain and recovery
  cleared. On its frame 26 (`K_X_END`) K re-forms it at his side (`wolf_k_up`; not with the opponent; a command that
  waited meanwhile dropped -- a dash light, and for the right wolf a heavy or an SFA, is dropped at once); out of Wolf
  Form the data ends it (Death on 33) -- a Signature that started as the burn took his last wolf still explodes it. The
  blast counts for his Signature (J: `wolf_x` -- `wolf_xr` read as it -- is an attack of each wolf), so his follow-ups
  open as after his own hit -- only the blast of its own wolf (the other wolf's hit landing during it does not), and a
  blast for nothing else. W charges a wolf for each Signature (since 077). `rev_atk_ex01_r` / `_l` no longer summon
  `minion00`. A move's own left wolf first updated when he is already in his Signature leaves the Signature's serial to
  it (as for his heavy and SFA).
- **The Wolf Form SP1** (changes 092..127: it sent these two wolves -- `k_sp1`: on its first 8 frames each ran at the
  opponent from his side, `wolf_sr` / `wolf_srr`, and they went off together, `wolf_sx` with the hit and `wolf_sv`, then
  re-formed at his side): since change 128 it brings two wolves of its own (Q, below) and is no command for either of
  these two. They go on through it by the rules above -- at his side, with the opponent, finishing an attack; their
  `K_ENG` / `R_ENG` mean "with the opponent" only again (094..127 also "gone off in the SP1"), and a command waiting for
  one of them when the SP1 starts is taken as at any other time (094..127: dropped); their hits during it do not count
  for him (J). W's -2 is unchanged: with 2 wolves left it ends Wolf Form and they leave as out of it. Starrk's own
  `rev_sp_atk01_1` (data): the vanilla Signature's act (a placeholder), without his five slashes, the vanilla SP1 wolf
  (`minion00`) and their sounds; free on 90; since 093 its button plays it in Wolf Form (`rev_combo` 189 / 190), with
  the opening's Reverse gain and SP sound, and nothing follows it (a combo ender, the owner). Sword Form keeps the
  vanilla SP1.
- Not yet: his vanilla Wolf Form moves that bring their own wolf (`rev_atk_gr02`: `minion00`; the Wolf SP1's is gone
  since 092) still show it beside K's two (since 088 `rev_atk_hi02_1` and `rev_sp_step_atk02`, since 090
  `rev_atk_ex03`, are no longer reached in Wolf Form); both wolves with the opponent may stand near each other.
- Checked at start: GetWorldRot, SetWorldPosition and SetWorldRotation by their first bytes and OMinionBase's vtable
  `+0x28` / `+0x30` entries; K plays and moves through a minion's own vtable only when its entries are the stock ones.
  Game state only (the minions' actions, clocks and positions; Starrk's lanes and action serial; the update's dt); the
  plugin keeps nothing but log counts.

**Change 263: beside him his wolves face as he does.** The owner, 2026-11-13 (point 5 of his ten): "5. Let's fix the
wolves facing weird directions. Have them face the same direction as Starrk when next to him, and they only turn where
they face if Starrk moves left (they face left) or moves right (they face right) then when Starrk finishes moving left
or right, they return to facing the same direction Starrk faces. When starrk backsteps or walks backward, they will
still face forward like starrk but walk backwards with the animation we implemented for that." No new site: K's own code
(`k_drive`, `k_stand`, `k_go`) and four rows of the data.

*Standing.* Until 263 the idle's and `wolf_k_up`'s own turn did the facing: the data's `RotateSpeed` 1 is the base
class's turn (`0x435560`, the one minions keep): `+0x908` degrees (5.0, set at `0x42FF4F`) x the rate `+0x904` x dt an
update toward the minion's target (`+0x5F0`), through its own SetWorldRotation. From 1.8 m to his side that is not his
facing: with the opponent 1.5 m in front of him a wolf stood turned 56 degrees inward. The data's `RotateSpeed` in
`minion02` / `minion03` `wolf_k_idle` and `wolf_k_up` is now 0 (a rate of 0 also sets the turn's lock `+0x5C8`, as in
`wolf_k_run` and `wolf_k_back`), and K turns a standing wolf itself on each running update of those two acts in which it
does not set off: `K_STAND_TURN` (0.0873 rad, the same 5 degrees) x dt toward his facing -- or, with the opponent
(`K_ENG` / `R_ENG`), toward them (`k_face`), as the game's turn did; nothing is written within 0.0001 rad. `wolf_k_wait`
/ `wolf_k_drop` (not played since 085) and the tails (`wolf_t1`..`t4`, `wolf_tb`, `wolf_th`: a landing after an attack)
keep the data's turn.

*Backing up.* A wolf not with the opponent now turns to his facing (0.25 rad an update, as before) while it backs to its
point, where 086 turned it to face away from where it goes; it still moves 0.035 m an update times the cosine of the
turn it has left. Its point counts as behind within 50 degrees of straight behind his facing (`K_SBACK_COS` 0.643; a
backing wolf runs when the point is more than 60 degrees off, `K_SBACK_COS_OUT` 0.5): a move more sideways than backward
is a move to his side, and at 70 degrees a wolf facing as he does would walk backward while going almost straight
sideways. A wolf with the opponent keeps 086's 70 / 80 and its facing away from where it goes. It may back up while he
moves, as before (within 4.5 m), and now while he stands too, within 2 m of its point (`K_SIDE_D`): pushed back by a
guarded string or knocked back, his wolves backed off with him instead of turning round, running there and turning
again. A running wolf whose point comes behind it backs up at once while it still faces within 120 degrees of his facing
(`K_SIDE_FACE`: it was keeping up beside him -- his back step out of a strafe); one that has turned round to run home
from afar runs on, and backs the last metre while he moves (086).

*Running next to him* (he moving: within 4.5 m of its point; standing: within 2 m) toward a point that is not behind, a
wolf faces the way it goes -- his left when he moves left, his right when he moves right -- but never more than a
quarter turn off his facing: for a walk back and to the side beyond the 50 degrees it runs facing his side. When it
stops (the idle) it turns back to his facing. Farther from its point (coming back after a miss, a stage break) it faces
the way it goes, whatever that is, and turns to his facing on arrival.

Unchanged: a wolf with the opponent (its point, its chase, its giving way, its backing, its facing them), every attack
and its aim, the tails, the heights, the re-forms, the commands and recoveries, the Signature, being struck. K still
writes only through the minion's own SetWorldPosition / SetWorldRotation and keeps nothing. One start line more (Log).

**Change 273: beside him his wolves face its aim, and back up on any walk back.** The owner's test of 263, 2026-11-14
05:4x: "263 Much better, but not quite the best result. I'll attach a third clip showing it, the wolves are still not
following Starrk completely, one wolf's tail clips through starrk's body and the left wolf didn't follow Starrk's
direction." His clip: while he holds the stick back (the input display: down, 235 and 244 frames) his left wolf runs
facing his left, 1.8 m from him, its tail through him; after a few frames of the stick passing his right it runs facing
his right. That is 263's own rule -- a walk more than 50 degrees off straight behind his facing was a move to his side,
and the wolf faced his side exactly (263's last over-time check is that case) --: so his walk back went that far off his
facing in the game, or K read his facing so (the lines below tell which). No new site: K's own code (`k_drive`,
`k_stand`'s target, `k_go`'s cone).

*Its aim.* A wolf next to him (not with the opponent) faces its aim: his facing -- but while he walks (`rev_walk`) with
the stick within 45 degrees of his left or right (D1's stick, `+0x1348` / `+0x134C`, its length 0.25 at least; stick
right = his right, as D1 reads it), or steps to a side (`rev_step_l` / `rev_step_r`), 45 degrees toward that side
(`K_AIM_SIDE`). The wolf's tail is 3 m long (the model's `Tail_00..09`, straight back from its hips at 0.7..1.7 m):
turned the whole quarter, the wolf on the side he walks to has it through him (its nearest joint 0.13 m from his axis
standing, 0.23 m running); at 45 degrees 1.25 m / 0.95 m (`tools/b273/research/tail273.py`). It swings to its aim
`K_AIM_SWING` (0.06 rad) an update while within `K_AIM_WIDE` (0.9 rad) of it -- a stick that passes his side for a few
frames between forward and back turns it a few degrees --, farther off at the run's (0.45) / the backing walk's (0.25)
pace. Standing it turns to its aim as 263's standing wolf turned to his facing (5 degrees an update); so he walks left
and they turn 45 degrees to his left, he stops and they turn back.

*Behind.* Its point counts as behind within 85 degrees of straight behind its aim (`K_NBACK_COS` 0.0872; a backing wolf
runs once its point is more than 100 degrees off straight behind its aim, `K_NBACK_COS_OUT`; 263: 50 / 60 off his
facing): a walk back, any diagonal of it, is a backing walk facing forward. A running wolf whose point comes behind it
backs up at once while it faces within 120 degrees of its aim (263's test, from its aim). Running beside him (within 1 m
of its point, the point not behind) it faces its aim too and goes onto its point so; nearing it from farther it faces
the way it goes, turned from his facing at most a quarter turn inward (263's) and 45 degrees outward (its tail toward
him; 263: a quarter turn either way). A side step's point lies 45 degrees off its aim (it ran, 263 and now).

*The lines.* `PL033RW: K -- 273: P<n>'s <left / right> wolf in <its act> (<its act now / on its way / turned by
something else>; turned <deg> since K last turned it) -- he in <his act> (<moving / not moving>), stick <x> / <y>; its
point <m> off, <deg> round from his facing; it faces <deg> from his facing, its aim <deg>; his rotation <x> / <y> / <z>
mrad, its <x> / <y> / <z>.` For a wolf next to him in its idle, run, backing walk or `wolf_k_up`: when its act changes,
every 120 updates of one run / backing walk while he moves, and when its facing is not the yaw K last wrote (`k_place`
keeps the minion and the yaw for these lines) -- what turned the wolves in his clip, if not this rule, will show there.
At most `K_DBG_MAX` (400) a session; the lines and their memory are the log's only, nothing of the game reads them.

Unchanged: a wolf with the opponent, where the wolves stand, when they set off and stop, their speeds, every attack and
its aim, the tails, the heights, the re-forms, the Signature, being struck. K still writes only through the minion's own
SetWorldPosition / SetWorldRotation.

**Change 282: next to him his wolves face the way he goes, and run with him.** The owner's test of 273, 2026-11-14: "It
somehow is worse. The wolves never move right or left with Starrk, only walk backwards and forwards. This was not the
goal." His log's `K -- 273` lines (373): he ran (`rev_run_in` / `_loop` / `_out`, 231 of them) mostly to his sides while
facing the opponent (the stick 96 / 24, -99 / 0, ...). 273's aim was his facing in every run (it turned toward his side
only in his walk, 45 degrees), so both wolves faced as he does (206 of the 274 run lines) and, their points 100..120
degrees round from his facing (beside him and a little behind as he circled), backed up -- `wolf_k_back`, 0.035 m an
update -- or ran sideways facing forward: never a turn to his side. No new site: K's own code (`k_drive`, `k_go`'s cone,
`k_stand`'s target).

*Its aim.* A wolf next to him (not with the opponent) faces his facing while he goes within 45 degrees of it
(`K_FWD_COS`), stands, or walks back -- his walk (`rev_walk`) with the stick within 45 degrees of straight back, his
back steps (`rev_step_b` / `_b2`) --; else the way he goes (`k_way`: the stick's direction in his walk and his run --
D1's stick, `+0x1348` / `+0x134C`, its length 0.25 at least, right = his right: his facing + atan2(-x, y) --, his side
steps' side). The wolf on the side he goes to never faces between `K_LEAD_LO` (60) and `K_LEAD_HI` (100) degrees outward
(`k_lead`; a way under 80 takes 60, from 80 on 100): there its running tail (4.3 m: `pl033_wolf_run`'s `Tail_00..09`)
comes within 0.5 m of his axis, 1.8 m from him (0.14 m at 80; 0.49 at 60, 0.51 at 100:
`tools/b282/research/tail282.py`). The other wolf faces his way itself (its head toward him, its tail away). It swings
to its aim 0.06 rad an update within `K_AIM_WIDE` of it -- now 1.8 rad (273: 0.9), so that a stick passing his side for
a few frames turns it a few degrees, not a quarter --, farther off at the run's / the backing walk's pace; a wolf left
behind by his run turns at the run's pace anyway (nearing its point it faces the way it goes).

*Backing up.* As in 273, next to him a wolf backs up (facing its aim, his walk's pace) when its point is within 85
degrees of straight behind its aim -- but that aim is now his way: running with him to his side or back, its point lies
ahead of it and it runs (turned to its point, facing its aim beside it -- within 1 m --, the way it goes farther off,
never in the band); 273's runs had it facing as he does with its point beside and behind, so it backed up. Nearing its
point it never faces in the band (273: at most 45 degrees outward and a quarter turn inward). A wolf with the opponent
is as it was.

*The lines.* 273's, renamed `PL033RW: K -- 282: ...` (the same fields: its aim is now the way it faces next to him).

Unchanged: a wolf with the opponent, where the wolves stand, when they set off and stop, their speeds, every attack and
its aim, the tails, the heights, the re-forms, the Signature, being struck. K still writes only through the minion's own
SetWorldPosition / SetWorldRotation.

**Change 299: his run back is a walk back too.** The owner's test of 282, 2026-11-14: "The wolf movement is almost just
right, they stopped walking backwards and are running facing backward when Starrk walks backward. They should still be
facing forward and walking backward as Starrk is. Everything else is good." His log's `K -- 282` lines: with the stick
straight back he is in his run (`rev_run_loop`, the stick 0 / -99), his facing as it was (he faces the opponent), and
his wolves keep up 0.03 m an update -- his run's pace backward (CharaStatus: `rev_run_speed` 0.04 x `back_rev_run_rate`
0.8 = 0.032; his walk's `rev_walk_speed` 0.03) -- running with him turned round (their aim 180, facing -179). 282's
`k_walk_back` knew his walk (`rev_walk`) and his back steps only: it took his run for a run (its harness moved him 0.25
m an update). Since 299 his run (`rev_run_in` / `_loop` / `_out`) with his way within 45 degrees of straight back is a
walk back too: a wolf next to him aims at his facing, its point lies behind it, and it backs up (`wolf_k_back`, at most
0.035 m an update: it keeps up with his 0.032) -- from standing once its point is 0.6 m off (`K_FAR_MOVE`, as in his
walk), from a run beside him at once, swinging to his facing (0.06 rad an update; one turned round turns first at the
backing walk's 0.25). No new site: K's own code (`k_walk_back`). Unchanged: his walk, his side steps, his back steps,
his runs to his sides and forward (within 45 degrees of straight back is a walk back; beyond, his way), a wolf with the
opponent, the lines.

**Change 300: two wolves with the opponent never on one spot.** The owner, 2026-11-14 (point 5 of his ten): "Currently,
two wolves can stand inside of each other, which seems to happen often after kikon move. Lets fix it so they don't stand
inside of each other." A wolf with the opponent keeps its point `K_ENG_D` (1.8 m) from them toward where it is
(`k_eng_point`), and an idle one moves only when that point is more than `K_ENG_GO` (0.9 m) off: two wolves that come
from one place -- both chasing them from where a Kikon's cutscene left them, say -- had one point and stood on it. Since
300, with both wolves with them (`K_ENG` and `R_ENG`), each keeps to its own side of the line from them to him: the left
wolf his left (as he faces them), the right one his right, at least `K_PAIR_A` (30 degrees) off that line in front of
them and behind them. A point off that range is turned round them onto its nearer edge, still 1.8 m from them, and the
wolf goes there once it is more than `K_PAIR_GO` (0.3 m) from it -- so their points are at least 2 x 1.8 x sin 30 = 1.8
m apart, and two wolves on one spot part at once. Giving way to them (they walk at him, the wolf in their way) each goes
to its own side (until 300: the side it was on, so two went to one). One wolf with them: as before. No new site: K's own
code (`k_eng_point`, `k_drive`'s go distance). In 089's loop (the heavy and the lights hitting in turn) the left wolf
now runs to its side after some landings where it backed up or stood.

### The red chain's watch (R3; change 264) -- the log only

The owner, 2026-11-13 03:1x (point 3 of his ten): "3. The red chain on the eyepatch is appearing after hakugeki charge
into kikon move in either gun or reawakening. The problem has nothing to do with the kikon block, it is definitely in
hakugeki hold." His log of that night does not show it -- 239's watch (`x_red`) knows one red (preset 0's out colour on
the battle layer, no atmosphere), in Reawakening only, and wrote two fades of the charge's own request -- and it cannot
say which Starrk shows the red: the one who does the move or the one it hits. 264 assumes nothing and writes down what
lights him.

*When.* `r3_tick` runs from `a4_update` (108's hook on FighterUpdate) for a live Starrk after his update, every tick, in
every form. A flow begins on the first tick he or his rival is in an act whose key holds `sp_break` -- the attacker's
charge, hold, maxout flash, attack, cinematic and end, and the victim's own act of the cinematic -- and the watch stays
for `R3_AFTER` (900) of his moving ticks after the last such tick. A new flow inside it starts its lines afresh.

*What.* On the flow's first tick, on its last, and whenever the line would read differently: `PL033RW: R3 -- P<n> (form
<f>), <why> -- tick <his ticks in the watch>, <moving ticks after the flow> after: his act, the rival's; stopped (his
stop byte `+0x9A8`); status (his bits `+0xFA4`: 0x8 is the guard break); atmosphere (the status block's `+0x578` /
`+0x740`); requests (their number); rim layer (the byte `+0x390`: 0 the battle layer is drawn, 1 the cinematic one):
battle <first> / <second intensity>, base, out and third colours; cinematic the same without a third.` Then a line for
each of his first three requests (`id, type, state, elapsed of duration frames`: 103 is the Kikon charge's, 1000 the
Hakugeki's, 100 a status's), and -- on its own changes -- `P<n>'s cloth rim, <why> -- tick: threshold, override, HSV,
another` (the `CClothSecondaryRim` component: what a cinematic's `CharacterClothSecondaryRim` row sets).

*How to read it.* The renderer takes the layer the byte names (`0x372630`): the first intensity lights the base and out
colours, the second the third colour. Preset 0 (the Hakugeki's and the charge's: requests 1000 and 103) is base 0.56
0.49 0.17 with out and third 1 0.2 0.3; preset 3 (the guard break's pulse, request 100 of type 4) base 1 0 0, out 1 0.5
0.4; the atmosphere draws a grey third (0.5). A red that stays shows as a line with a red colour and its intensity not 0
long after the flow (the second number after `tick`), with the request or the layer behind it; if every line after the
flow is dark and the chain is still red on screen, the red is not the action rim -- then the cloth rim's lines (a
threshold or an override left by the maxout's cinematic) are the next place. Its override 1.00 with the HSV 1.00 1.00
1.00 is PURE RED: that HSV is the component's own default (`0x5B8550`: threshold 0.72, override 0), unseen while the
override is 0. The Kikon cinematics turn the override on with their own colours, the maxout's turn it off with the
default colour, and every cinematic saves and restores it (`0x5B0AD0` / `0x5B1650`): by the code it cannot stay on, so a
line that says it does is the cause.

*Coarse on purpose.* An intensity counts as off, fading or full, a colour moves in steps of 0.05, the threshold in 0.02:
a fade is two lines. Budgets: `R3_FLOW_LINES` (90) a flow and side, the last six kept for its end (the end's line says
when lines were skipped), `R3_LOG_MAX` (1200) a session.

*Nothing of the game is written.* The watch's state is the plugin's own (`g_r3`, per side). It calls the rim's getter
`0x10F160` (229's) and its twin `0x10DF80` (the same code asking for `CClothSecondaryRim`; its first 0xD0 bytes are
checked at the start, optional: without them the cloth lines say "not read"), and gives their counts back.

*One rule widened.* 239's `x_red` -- his battle layer drawn and lit in preset 0's red with no request and no atmosphere
behind it: the game's ClearAllRim, a line -- ran in Reawakening alone (`x_tick`); `r3_tick` now runs it on his moving,
unstopped ticks in Base and Gun Form too. The look only.

### The Hakugeki's glow ended at the max-charge cut-in (G; change 270)

The owner, 2026-11-14 05:5x: "You only see the red glow on character's edges during the holding of the hakugeki input.
It should disappear as soon as the cutscene begins (zoom in to character, character hits the other, begins kikon
cinematic)" 264's watch showed what kept it: the hold's red glow is his battle layer's request 103 (the Kikon charge's,
preset 0: out 1 0.2 0.3). At the max-charge cut-in that request is in its 30-frame fade; the cut-in stops him and the
fade's clock with him, so on the release's first tick, after the cut-in, his battle rim was back at 0.97 and faded for
some 40 ticks -- every max-charge Kikon of his session, in Gun Form and in Reawakening. His eye patch's thin white chain
shows that red most.

*What.* `x_glow`, from `r3_tick` (264's, from `a4_update` for a live Starrk, every tick, dt 0 too): the first tick his
act is a max-charge cut-in -- its key holds `ct_sp_break` and `maxout` (`ct_sp_break01_maxout`,
`evo_ct_sp_break02_maxout`, `rev_ct_sp_break02_maxout`, ...) -- and his action-rim list holds only the Hakugeki's own
requests (ids 103 and 1000, at most three), the game's ClearAllRim (`0x473500`, 229's: the list emptied, the layer's
intensities 0) and the line `PL033RW: G -- 270: P<n>'s Hakugeki glow ended as his max-charge cut-in begins (his act
...): <k> request(s), the first id, its state; battle <i1> / <i2> -- the game's ClearAllRim.` Another request in the
list (a status's, say), or more than three: left as they are, with a line naming the other request's id. Once a cut-in
(`g_x_glow`, per side, the plugin's own memory); an act that is no such cut-in resets it. A list not readable this tick:
tried again the next.

*Not touched.* The hold itself (the glow is the game's while he charges), a Kikon without a full charge (no cut-in: its
glow fades as the game fades it), any other fighter. The look only: no rule, no damage, no timing. Its lines share 229's
budget (`X_RIM_LOG_MAX`).

### The Wolf SP1's own wolves (Q, with L2, J1, J2, W2 and S2; changes 128, 129, 147, 148)

The owner, 2026-10-31 01:15 (his notes on 094): "SP1 wolves also should not make current light wolf and heavy wolf
disappear. The SP1 wolves should be considered separate from the two wolves Starrk controls with light and heavy."
(2026-10-30 23:00, his test of 093: "The SP1 should spawn two separate wolves from the wolves Starrk uses for his light
and heavy"); 2026-11-04 22:29: "Go ahead and do the next step, we'll fine tune after I test later." Kept from 094 (the
owner, 2026-10-30 22:32 / 22:37): "The wolves from SP1 should run from left and right simultaneously, and should track
to the opponent and then explode. One big explosion. Combo ender move." and "No, forget about the bite on SP1. Just a
big explosion."

- **The data.** His Wolf SP1 (`rev_sp_atk01_1`) summons two wolves of its own on its frame 24 (two SummonMinion on
  24..34 since change 129 -- the SP1 plays Soul Resurrección's Camarada and they set off as he points; 128: on 1..11 --,
  as the dash light's own wolf's, no condition): Starrk's `minion04` -- the Reawakening cutscene's fourth wolf: the same
  model as his light / heavy wolves (`pl033_wep02_00_00`), no stock behaviour, no hurtbox (N gives one to
  `minion01`..`03` only) --, `minion04\wolf_s1l` just behind him to his left (1.4 m to his side, 1.1 m back) and
  `minion04\wolf_s1r` to his right (the light / heavy wolves stand 1.8 m to his sides, 0.3 m ahead), so they run past
  him at the opponent (the independent review: from 1.2 m to his sides and 1.0 m ahead, the first build's spot, they
  went off on the first frame they were shown whenever the opponent was within 3 m in front). `wolf_s1l` / `wolf_s1r`:
  `wolf_run`'s 17 components (hidden on 0..1, the appear burst on 1, the aura, afterimage, smoke, sparks and footsteps,
  the burst on 51, hidden from 52, Death 54) with its own turn locked (RotateSpeed's speed_rate 0, as `wolf_ar`'s), on
  `wolf_run`'s act (blend 2); `wolf_s1lv` / `wolf_s1lx` and `wolf_s1rv` / `wolf_s1rx`: 094's left and right `wolf_sv` /
  `wolf_sx` (the vanilla Signature's left / right wolf's pounce, `pl033_evo_atk_ex01_out_l_wp02` / `_out_r_wp02`: the
  blast on 10 -- the `x` ones' Attack_Melee 10..13, a 3 m sphere, 4000 with the vanilla Wolf SP1 wolf's knock-away,
  吹き飛び, blow 0,1,1, fix 46, hit stop 18 --, hidden from 13, Death 33), on the left / right `wolf_x` act (blend 5). New
  uids 0xDC002A01..0xDC002A4A. 092..127's SP1 actions and acts of the light / heavy wolves (`minion02` / `minion03`
  `wolf_sr`, `wolf_srr`, `wolf_sv`, `wolf_sx`) are gone.
- **Q** (in L2's `l_update`, before the stock update, for Starrk's live `minion04` in one of its six SP1 acts --
  `q_wact`; the cutscene's `minion04` acts are left alone): the run is steered at the opponent `K_AR_TURN` (0.35 rad) a
  frame, at their height (`k_top`), as the dash light's run (094's `k_sp1_run`); it goes off within `J_BITE_D` (1.7 m)
  from its frame `J_RUN_MIN` (2) once it faces them within `K_BITE_FACE` (after this frame's turn) -- or within
  `K_BITE_WIDE` when they are inside its turning circle --, and on its frame `J_RUN_MAX` (45) wherever it is (`q_run`).
  The first to go off plays its blast that hits (`wolf_s1lx` / `wolf_s1rx`) and marks `+0x1A28` bit 30 (`Q_GONE`; S's
  lane, which S writes in Base only, reading its bits 31, 28..29, 25, 24 and 16..23 -- 0..15 its log's serial; K's
  `K_STRUCK` are 26 / 27: a static check keeps them apart); a run that sees the mark from its `J_RUN_MIN` goes off with
  it, `wolf_s1lv` / `wolf_s1rv`, the same explosion with no hit (`q_go`): one big explosion, one hit. The mark is
  cleared at the SP1's start -- W's `w_move` for it (its -2, on his frame 1: before any of its wolves can go off) -- and
  on entering Reawakening (`w_enter`, S2's call); never by a wolf's own clock (the independent review: the first build
  cleared a mark seen before the run's frame 2 as an earlier SP1's, so a wolf appearing or first updated a frame after
  the other took the fresh mark for an old one and hit too). The blast (`q_blast`) is turned at the opponent `K_X_TURN`
  (0.5 rad) a frame on its frames 0..3 and kept at their height (`k_pounce`, as the Signature's explosion), and is gone
  on 33 -- no re-form at his side. In or out of Wolf Form (W's -2 may take his last wolves: Sword Form) the SP1's wolves
  run and go off. Nothing moves in a stopped frame (dt 0). Game state only; the plugin keeps nothing but log counts.
- **J** (`j_note`): `minion04`'s `wolf_s1lx` / `wolf_s1rx` count for his SP1 (`rev_sp_atk01_1`) only (his status block's
  hit / guard bytes, as his own hit sets them), its other acts never (the `v` ones have no hit); during his SP1 no light
  / heavy wolf's hit counts (`j_sig_ok`; 092..127 their SP1 blast did).
- Not yet: the spawn spot is a first guess, for his test. Two SummonMinion of one minion in one action is new (no
  shipped action has it): his test shows both wolves appear (two `Q -- ... appears` lines an SP1) and exactly one blast
  that hits an SP1 (one `wolf_s1lx` / `wolf_s1rx` line). Four wolves shown at once is not new (the Reawakening cutscene
  shows four).

**Since change 147** (the owner, 2026-11-05 20:45: "The wolf SP1 will be the same Camarada like now, but instead of two
wolves it will send all of Starrk's remaining wolves (on screen and in his stock) and deal more or less damage depending
on how many wolves he has when activating the ability."; his picks, 2026-11-06: the stock count, "4000 base, +1000 per
extra", "One big hit"):
- **The data.** The SP1's two SummonMinion (24..34, no condition) are six on 24..34, the k-th conditioned
  `NOW_UNIQUE_2>(k-1).0` -- lane `+0x1A3C`, which W sets at the SP1's start to the wolves he has (the wolf stock's
  section) --: `wolf_s1l` at (1.8, 0, 0.3) and `wolf_s1r` at (-1.8, 0, 0.3) -- his on-screen wolves' own spots (K's
  points, the heartbeats' `pos_offset`), which W's cost empties on that frame --, then 128's two at (±1.4, 0, -1.1),
  then two wider at (±2.7, 0, -0.5). One wolf: the left of the first pair; three: the first pair and the left one behind
  him; and so on. The blasts that hit for 1 and 3..6 wolves are new `minion04` actions and acts -- `wolf_s1lx1`,
  `wolf_s1lx3`..`wolf_s1lx6`, `wolf_s1rx1`, `wolf_s1rx3`..`wolf_s1rx6`: `wolf_s1lx` / `wolf_s1rx`'s ten components
  (their hit 3000 and 5000..8000) and acts (the key changed: Q tells a wolf's action by its act's key, `j_act_in`) --;
  `wolf_s1lx` / `wolf_s1rx` stay 2's, 4000. The SP1's three sound components (the folder README) are data only. New uids
  0xDC003001..0xDC00306D.
- **Q.** The first to go off plays the blast that hits for the count (`q_sent`: the lane rounded, 1..6 -- outside
  0.5..6.5, 2: 128's --; `Q_HIT_L` / `Q_HIT_R`; `Q_DAMAGE` for its line). A run that sees the mark (from `J_RUN_MIN`)
  goes off with it once within `Q_WITH_D` (3 m) of the opponent, any facing, or on its `J_RUN_MAX` wherever it is, or at
  once with no rival to measure; until then it runs on, steered as before (128's went off at once wherever it was: with
  six, the ones behind him would have gone off behind him). The appear line says the count sent and the wolf's distance
  from him too; `Q_LOG_MAX` 600 (up to twelve lines an SP1).
- **J.** Every count's blast that hits counts for his SP1 (`q_hit`).
- **K**, unchanged: as he points his stock goes to 0, so his two wolves leave by K's rule out of Wolf Form (`wolf_out`,
  or `wolf_off` when hidden; one in an attack finishes it and leaves at its end) -- where they are: one away from his
  side leaves there while its runner appears at his side.
- Not yet: the wider pair's spot and the 3 m rule are first guesses, for his test. Six `minion04` at once beside his two
  leaving is new (the Reawakening cutscene shows four): his log shows how many appear (`Q -- ... appears` lines) and
  that exactly one blast hits (one `the blast that hits` line an SP1).

**Since change 148** (the owner, 2026-11-06 23:06: "Also, the SP1 sends the opponent towards Starrk currently, it should
knock them away. The current flip/hitstun animation is correct, but the direction they are sent when hit with SP1 should
be opposite of what it is now."):
- **Why it sent them towards him.** The first wolf goes off within `J_BITE_D` (1.7 m; 1.38..1.69 m in his 147 log, 22
  blasts) and its blast's clip (the vanilla Signature pounce, `pl033_evo_atk_ex01_out_l_wp02` / `_r_`) carries it 1.43 m
  forward by its hit on 10 (the clip's `ido`; the engine moves the minion's object by its clip: his log's runs move as
  their clip's 0.33 m a frame). So at its hit it stood 0..0.27 m short of them on his side (19 of the 22) or a few cm
  past them -- and the knock (吹き飛び, `blow_dir` 0,0,1) still sent them towards him. That fits the engine turning the
  sphere's offset (`coll_pos` 0,1.2,0) by its `coll_rot` 90,0,0 -- the centre 1.2 m in front of the wolf at its feet,
  about 1 m past them -- and the knock going away from that centre (148's review; 106 read the blow as away from the
  attacker). Not confirmed in the exe (the knock's consumer is not pinned); the Q line below tells part of it.
- **The data.** The twelve blasts that hit have `coll_rot` 0,0,0 for 90,0,0 (the sphere: 3 m on `body` / `ido`,
  `coll_pos` 0,1.2,0): no turn, the centre 1.2 m above the wolf.
- **Q.** `q_blast` gets the blast's `hit` (`q_hit` of its act: q_go's frame 0 and q_drive's) and places the blast that
  hits on its frames before `Q_KEEP_END` (13: the data's hit is 10..13), before the stock update that moves it on, so
  that every reading sends them away from him: within `Q_SWING_D` (2 m) of them it swings round them onto the line from
  them to him (`Q_SWING_V`, 0.15 rad a frame at most; the rest of the angle spread over its frames before `Q_HIT_F`, 10;
  him on them: its own side; it on them: towards him), backs off to `Q_KEEP_D` (1.2 m) when closer (`Q_PUSH_V`, 0.3 m a
  frame at most: its clip's step is 0.19 at most; him within 2.4 m of them: half his distance, `Q_KEEP_MIN` 0.4 m at
  least -- between them, not on him) and from its `K_X_AIM` (4) is turned at them (`K_X_TURN` a frame, as the pounce
  turns before it). About 1.13 m from them at the hit. A stopped frame, frames from 13, a blast with no hit and one more
  than 2 m from them are as before (`k_place` refused: where it is). A line on the update that reaches its hit: its
  distance, how far off that line, held or not. Game state only (the minion's position and yaw, through `k_place` as
  every placement of K's and Q's); nothing kept.

**Change 219: 1000 a wolf.** The owner, 2026-11-10: "Reduce the damage of Wolf form SP1 "Camarada" to 1000 per wolf
spent." The twelve blasts that hit carry 1000 x the count in the data (1000 .. 6000; 147: 2000 + 1000 x the count,
3000 .. 8000); `Q_DAMAGE` follows, and W's start line of an SP1 reads it (`its hit 6000`). Nothing else of the SP1
changes: the count, the summons, the one hit, its knock-away and guard damage.

### Starrk's summons can be struck (N, with L and K; changes 095, 096)

The owner, 2026-10-31 01:15: "We can move to the next step, when wolves are strikable we can then move on to changing
base form Starrk's placeholder moves." The spec: "Wolves will disappear upon being struck by an enemy and re-materialize
by Starrk's side." 01:38: "What about Dondochakka and Pesche during Nelliel SP2? or hiyori during shinji sp1?"

**What the game does.** A summon gets a hurtbox in one place: the minion set-up `0x43BE20` calls `0x43D460` (at
`0x43C00B`), which builds a table in its own code keyed by the owner's chara id and gives each listed summon its
colliders -- for Mayuri's `minion01` (sp001), Shinji's Hiyori and Nelliel's Pesche and Dondochakka a
TamEngine::CCollisionAttackRecv (vtable `0x14B1FD8`; the fighters' is CAppCollisionAttackRecv): a sphere of 1 m on the
joint `ido`, 1 m up, its group (`+0x460`) the owner's slot, bound to the summon's model. Starrk has no row: none of his
summons ever had a hurtbox (Lilynette's CreateCollision of 076 is a physics body). Binding the receiver makes the actor
register a receive callback (actor slot 47, `0x908050`: `0x9082E0`); a hit runs the receiver's TamEngine slot 72
(`0x94DC40`; no fighter code), then that callback: the actor's vtable +0x248 -- OMinionBase's `0x43D340`, L's `l_hit`
--, which posts `hit_damage` to the summon's behaviour when the hit has damage (Nelliel's puts both of hers down;
Starrk's `minion01`..`03` have none). Before a hit the hit test (`0x90AED0`) asks both components' slot 71
(CanCollideWith, the other one's pointer by value): TamEngine's (`0x0FD950`) lets it go and says yes.

**N.** After the stock call, `n_setup` gives Starrk's `minion01` (Lilynette) and `minion02` / `minion03` (his left /
right wolf) that receiver, made as `0x43D460` makes Hiyori's (`n_make`): the holder -- a ComponentIns on the stack,
vtable `0x145FA20`, registered with the use-manager (`[0x1CFBD70]` vtable +0x80, when `[0x1CFBD88]` is up), its creator
(`0x145F9E8`, `_Do_call` `0x440330`: `0x43FA50` on the holder) swapped into it (`0x97BC0`) --, the receiver
(`0x43FA50`), its group (the minion's `+0xC20`), its sphere (`0x909B20`), its offset (vtable +0x10), the holder's
pointer assigned (`0x95EA0`), its joint (vtable +0x60), the model's and the receiver's pointers copied (`0x92790`) and
the receiver bound to the model (`[m+0x370]`, `0x8B1310`), the copies let go, the holder destroyed (`0x43F0E0`).
Lilynette's is Hiyori's (`ido`, 1 m up, 1 m); a wolf's is on its `hips` (0.8 m, no offset). Then the receiver's vtable
is N's copy of TamEngine's (its RTTI locator and 81 slots), whose slot 71 (`n_can`) gives the stock answer and then no
while the summon cannot be struck: Lilynette but in `lily_taunt` / `lily_cero` / `lily_sp1` (knocked away she is not hit
again; since 127 only from her frame 4, when she shows, until she turns to run off -- 421 / 163 / 595, each action's
CreateCollision end: 076's rule, the spec's i-frames while she runs off); a wolf while K's `k_open` says no (below); and
no when the receiver's owner (`+0x140`) is gone (its control
block's use count, `[+0x180]+8`, 0) or is not one of his summons -- it fails closed: N's vtable is only on his summons'
receivers, so a no is vanilla for them. An attack then passes through it. A receiver that cannot be made (the
use-manager down, no model, not made, not TamEngine's) is logged and nothing is changed.

**L** answers Lilynette's hits as since 076 (+10 Motivation once a summon, `minion01\lily_blown`). **K** answers a
wolf's: `l_hit`, after the stock reception, marks a wolf hit with damage (the stock test) while it can be struck --
`+0x1A28` bit 26 the left, 27 the right (S's lane: S writes it in Base only) --; the live wolf's next update in Wolf
Form takes the mark (`k_take`, where its able bit is set: an appearing or leaving `minion02` / `minion03` -- his walk's
heartbeats, a move's own wolf -- never does; his Signature comes first and wins the frame: a wolf it starts drops
it) and, still open, the wolf vanishes -- since 096 where it stands (`wolf_k_gone`), back at his side about a second
later (below) --, not able, not with the opponent, no chain, no hit; its recovery kept (being struck never shortens it);
a light / dash light (the left) or heavy / SFA (the right) waiting for it dropped with its line. A mark it cannot use is
dropped there; one left by a wolf that has gone goes at the next live wolf's first update (`wolf_k_up` before its
burst). `k_open`: Wolf Form and K's wolf out -- its idle, run, backing walk, a tail, its attacks (lights 1..4, light 1
from the bite, the dash light's run and bite, the spin, the SFA's run and bites), `wolf_k_up` once it shows (126: its
frame 11, `K_UP_SHOW`; 124: from its frame 2, its burst); not appearing (`wolf_k_in`), leaving (`wolf_off`, `wolf_out`),
running off (`wolf_aw`), exploding (`wolf_x`) or a move's own wolf; since 096 not vanished
(`wolf_k_gone`) nor with its mark waiting (struck, not yet taken). Entering Reawakening clears both marks (`w_enter`).

**The hit stop, the vanish and the second out (096).** The owner, 2026-11-01 15:13: "Add a little bit of hit stop to
wolves being hit, a projectile stops when it hits the wolf currently which is fine, the wolf should have a disappear
animation when hit and then after about a second the wolf should reappear at Starrk's side." "For only about a second
while it's vanished as previously mentioned in terms of cooldown." The hit stop for "Both, like a normal hit".

The summons' hurtbox gives the hit stop already: on a hit (the sender's key `0x80000000`) its slot 72 (`0x94DC40`) calls
slot 74 (`0x94DE10`), which calls slot 78 (`0x94F9B0`) with no branch around it, before the callbacks (`0x90DFD0` →
`0x9082E0` → +0x248, `l_hit`): when the hit record's `hit_stop_time` (`+0xD8`) is above 0, a CUpdateSpeedChanger at its
speed (`+0xDC`) for those frames on the receiver's owner (`+0x140`: the wolf) and on the record's attacker (`+0x48`,
when alive: `+0x134`) -- `0x3D8230` finds one (refreshed, `0x951100`), else it is made (`0x4BF350`, bound `0x8B1310`,
`0x950CC0`, the KeepDown curve) --: the object's time scale (`[obj+0x258]+0x2C`) held at the speed and put back at its
end (`0x950AC0`); an actor ticks with its scale times the frame (`0x8BB590`), so its clock crawls meanwhile. The
fighters' hit handler (CAppCollisionAttackRecv slot 78, `0x541980`) does the same for a fighter, with two tests more (no
CSpeedChaneTimer on the object, `0x163310`; with the attack's `hit_stop_damage_only` it freezes the sender's owner
instead of the record's attacker). 095 moved the struck wolf to his side at its very next update (`wolf_k_up`, hidden on
its frame 0 while the hit stop held its clock), so the freeze never showed where it was struck -- the independent review
of 096's first build found it; that build also called the fighters' `0x479830` (+0x420) on the wolf and its attacker,
which only refreshed the game's changers with 6 frames at 0.05: dropped. Who `[rec+0x48]` is for a projectile is not
checked; 096 changes nothing there (the owner: "a projectile stops when it hits the wolf currently which is fine").

So 096 keeps the wolf where it was struck through it: at its next update it plays `wolf_k_gone` there (`k_struck`: its
attack cut, not placed; the data: `wolf_k_up`'s act with blend 20 -- the struck pose kept while the hit stop holds its
clock --, the aura on 0..1, the stock puff `P033_Wolf_00` `T04_Ev_Appear` on its thorax and hidden from its 1, Death on
75 as a backstop, inside the clip's 79 frames) and on that act's `K_GONE_T` 60 re-forms at his side (`k_gone`: placed at
its point, `wolf_k_up`, able from its burst; in a stopped frame too: its clock decides) -- about a second out, the
owner's cooldown: meanwhile it is not able, it cannot be struck (`k_open`), a command for it is registered (his last
wolf command still arms it for his Signature) and dropped with a line, its recovery runs on (each update, not in a
stopped frame), its seen bit keeps the heartbeats and his moves' own wolves away; out of Wolf Form it goes hidden
(`wolf_off`, its bits cleared); his Signature cannot explode it (W1's gates need it able; `k_sig` refuses too), his SP1
leaves it be (128). A wolf whose mark waits (struck, not yet taken) cannot be struck again: no second
hit, no second hit stop. `l_hit` reads the record's hit stop (`+0xD8` / `+0xDC`, before the stock reception destroys the
record; only for a hit that strikes: the record checked) for K's line. Game state only.

Left as they are: the hit stop, sparks and the combo count on a hit on a summon (the game's, as on Hiyori); the sphere's
size (`N_WOLF_R`); a better vanish effect (the stock puff for now) -- the SP1's own wolves came in 128 (Q). The
joints: a wolf's `hips` is keyed in the wolves' clips (since 080), so the sphere follows its body; Lilynette's clips
move her `ido`. The receiver's owner field (`+0x140`, its object at `+0x160`), which `n_can` reads, is checked once a
summon: the line says so when it is not the summon (then `n_can` says no: it cannot be struck). N writes no vtable of
the game's: its receivers point at N's own copy of TamEngine's receiver vtable, read at start-up -- a plugin that
changed that vtable before ours fails N's check (nothing armed), one that changes it later does not reach Starrk's
summons. The two `n_make` paths after a receiver was made but not bound (not TamEngine's; the holder's pointer not it)
cannot happen with the game's code; they leave it on the stock vtable.

### Wolf Form's strings in one combo; his wolves while he is hit (C, with K, J, N and W2; changes 215, 219, 226)

The owner, 2026-11-10: "Lets fix wolf form combo structure so that he can't loop heavy into light like he can now. He
should have to use signature after heavy light heavy to continue the combo." and "When Starrk is in wolf form, the
combo counter seems to get interrupted when he is in a combo and an attack hits a wolf. Lets fix that." No new site: C
lives in J's hit note (J1 / J2), K's and R's command rules (L2's per-frame update), N's `n_can`, W2's per-frame call
and S2's entry call.

**The loop.** His log of 01:22 has it: lights 1-4 (the left wolf), the heavy's spin (the right wolf), lights 1-4, the
spin, lights 1-4, the spin ... Each wolf's recovery (`K_REC`, `R_REC`) is covered by the other wolf's string -- since
089 the two strings are not locked out from one another -- so the opponent never leaves their hit reaction. Now one
combo takes two of the right wolf's heavies (`C_SHUT`): the first hit of a spin (`j_note`: `wolf_h`, a hit, not a
guard, once an attack) counts one in lane `+0x1A20`; with two counted neither wolf starts a new string -- the left
wolf's light 1 or dash light (`k_exec`), the right wolf's heavy or SFA (`r_exec`). The command is dropped with a line,
as one pressed in a wolf's recovery; his own gesture still plays. A string that is going goes on: the chain's light 2
/ 3 / 4, the heavy from the SFA's landing. So: heavy, lights, heavy -- or lights, heavy, lights, heavy -- and then his
Signature, whose start (`k_sig`: a wolf explodes) clears the count. The combo's end clears it too: `C_OVER` (6)
running frames in a row with the opponent out of a hit reaction, or with no opponent (`c_frame`, from W2's per-frame
call: every frame of his in form 2, wolves or none; a stopped frame counts for nothing). A guarded spin counts
nothing; one that hits something that puts the opponent in no hit reaction (a summon of theirs) is forgotten six
frames later.

**A hit reaction** (`c_dam`): the fighter's action type (`+0xFA0`) is 14 (hit stun: `dam_parry`, `dam_crash`) or 16
(blown away: `dam_parry_blown_in` / `_fall_loop` / `_out`) -- how the Dev environment's Rapide Reverse tells a combo
(his log: `rival dam_parry, command 14`; over at `return_air, command 21`) -- or its action's name (`+0x1370`, a frame
late) is `dam_*`, with or without its form's `evo_` / `rev_`.

**His wolves while he is hit.** His logs of 01:28 and 01:48 (he played Starrk, then pl020, against a Starrk in Wolf
Form): the attacker's hits on Starrk struck the wolves standing by him as well, again and again as they re-formed at
his side. Each such hit gives the game's hit stop to the wolf and to its attacker (N, change 096) -- not to Starrk,
whose stun runs on while his attacker is held --, and a projectile may end on a wolf without reaching him (two
`rev_atk_hi03` logged WHIFF right after `is struck`): the combo on him broke. Now, while he himself is in a hit
reaction, N's hit test (`n_can`) says no for his wolves: the attack passes through them, and the combo on him goes on
as on anyone. A wolf struck by the very hit that starts the combo (he was not in a hit reaction yet when the hit test
asked) is struck and vanishes as before: `l_hit` and K's take still ask `k_open` alone. Out of a hit reaction --
standing, moving, attacking, guarding -- his wolves are struck as before (095 / 096). Lilynette's hurtbox is as it
was.

**The lane.** `+0x1A20` in form 2 (M's side-step lane in Base, which `m_side` writes in Base only; zeroed on entering
Reawakening, `w_enter`): bits 0..1 the heavies counted (0..2), bits 4..6 the running frames in a row the opponent has
been out of a hit reaction while a heavy is counted. A value that is not C's (M's, were he ever put in form 2 without
its entry) is cleared on his next frame. Game state only, inside the desync check's range; no exe code writes it and
AddUniqueVal cannot reach it; the plugin keeps nothing but log counts.

**Change 219: his SP2 opens the strings too.** The owner, 2026-11-10: "Wolf form combo structure seems fixed, lets
allow SP2 to work like signature and allow him to heavy light heavy again after an SP2." His SP2's start
(`rev_sp_atk02`: W's `w_move`, on its name's edge -- or its serial's, when one SP2 follows another -- from W2's
per-frame call) now clears the count as his Signature's does (`c_open`, the line `his SP2`): heavy, lights, heavy,
SP2, heavy, lights, heavy. It does so whether the SP2 brings wolves or not (a full stock, or weakened after the Kikon
block: in Sword Form no string is shut anyway). The two lines that named the Signature name both now. No new site, the
same lane.

**Change 226: his wolves' attacks end when he is hit.** The owner, 2026-11-11: "we need to stop the heavy wolf's
attack from continuing if Starrk is hit by the opponent. Same for light wolf's attack." A wolf's attack is an action
of its own (the minion's), started by his command and then run by K: once it was going it went on to its end whatever
happened to him -- the right wolf's spin kept hitting through the opponent's combo on him. Now, while he is in a hit
reaction (`c_dam`, as above), a wolf of his that is in an attack of its own (`c_atk`: the left wolf's four lights, its
dash-light run and its bite; the right wolf's spin, its SFA run and its two bites) ends it on its next update
(`c_cut`, from `k_drive`, after his Signature's and a struck wolf's turn): it vanishes where it is (`wolf_k_gone`: the
puff, hidden from its frame 1) and re-forms at his side about a second later (`K_GONE_T`), exactly as a struck wolf
does (096) -- not able meanwhile, not with the opponent, no chain, no hit counted, a command waiting for it dropped
with a line, its recovery as it is. A command that waits for a free wolf (a light or dash light for the left one, a
heavy or SFA for the right) is dropped with a line rather than started while he is in the reaction (`k_exec`,
`r_exec`), the chain's next included. A wolf finishing an attack out of Wolf Form (his last wolf spent) vanishes the
same way and leaves on its next update (096's `wolf_off`). Not ended: a wolf's explosion (`wolf_x`: his Signature has
spent that wolf) and its run off after a miss (`wolf_aw`: nothing in it hits); the SP1's own wolves (Q) and Lilynette
are not K's. A guard is no hit reaction: his wolves go on while he guards. The hit reaction is read from his action's
type the frame it changes (its name a frame later), so a wolf's hit of that same frame may still land. Nothing new is
kept and no new site: his action and the wolf's action of that update decide.

### The Backward Gun SP2's wall: its anchor (E, with L2 and J; change 216)

The owner, 2026-11-10: "add a directional input to it: back SP2 places the wall halfway between starrk and his
opponent, forward sp2 places it behind his opponent, no directional input tracks the opponent." No new site: E lives
in L2's per-frame update of his minions, next to Q, and in J's hit note.

**Why only back needs the plugin.** Gun Form's SP2 lays a wall of 24 timed bombs. With no stick (`evo_sp_atk02`) and
with forward (`evo_sp_atk02_f`) they are his own search bullets, and the data alone places them: a searcher of init
type 1 starts on its attacker's rival (the spawner, 0x3C5589) facing from the attacker to them (its set-up, 0x557340),
and its bullet leaves at the searcher's place plus `search_shot_offset` in that frame (its update, 0x558C07) -- so the
wall stands on the opponent's spot, or 4 m beyond it along the line from him to them. Halfway needs the distance
between the two, and no field of an action takes it.

**The anchor.** The Backward SP2 (`evo_sp_atk02_b`) has no bombs of its own. On its frame 42 it summons his `minion04`
in `gun_wall`, 3 m in front of him: never shown (the data's `Visible` from its frame 0), without a hurtbox (N gives
`minion04` none), the 24 explosions its own plain bullets -- each fired from its own spot one frame before it goes
off, as his stock wolves' blasts are --, its `Death` 150 frames after it appears. Its act plays at half speed
(`play_frame` 0.5 on the wolves' 79-frame standing clip): an action's clock is its clip's time (0x8E32B0), which stops
at the end of a clip that does not loop and starts over -- its components with it -- in one that does (the player,
0x9F9570); 158 real frames fit the wall's 142. So the anchor's clock counts half frames, and its components sit at
half their real frames. `e_drive`, from `l_update` before the stock update (as Q drives the SP1's wolves, and before
Q: the anchor is not one of them), puts it on each of its updates with its clock below `E_HOLD` (2: its first four
frames; its first bomb leaves 27 frames after it appears) halfway between him and the opponent, at his height, facing
along the line from him to them (`k_place`): the wall stands across that line, as the other two do. With the two on
one spot it takes his own yaw. Without an opponent, or when `k_place` refuses (its vtable's setters not the stock
ones), it stays where the data put it.

**Nothing is kept.** The spot is worked out on each of those four updates from where the two stand then; E has no lane
and no state but its log count. After its fourth frame the anchor is not touched again: the wall stays where it was
put.

**Its hits.** The anchor's bombs reach him as a minion's hits (J1 / J2). `j_note` returns at once for it: they are
neither counted for a move of his (as his wolves' are) nor logged as an SP1 wolf's; the game's own handling goes on as
for any minion.

### Every Gun SP2 wall on the anchor; a blue reverse stops it (E, E2, with L2; change 331)

The owner, 2026-11-16, from the beta's testers: "Look into changing explosive wall on SP2 to stop during blue
reverse". No new site: E and E2 live in L2's per-frame update of his minions, as 216's E does.

**Why the wall went on.** With no stick and with forward the 24 bombs were his own search bullets, laid three a frame
on 38..45 of his SP2: each a bullet object of its own from then on, going off on its fuse (70..184 of his clock)
whatever happens to him. The opponent's blue reverse (`blk_boost`, the reverse out of a guard: invincible on its
0..47, a 20 m blast on 35..38 that knocks him out of his SP2) ended his beams with his action, but nothing reached the
searchers already laid, and the wall went on after it. The Backward SP2's anchor (216) fires each bomb from its own
act a frame before it goes off, so another act on it ends the wall.

**All three on the anchor.** The data (`2_evo_attack_evo_sp_atk02` and `_f`) no longer lays the 24 searchers (their
first `Attack_Bullet`, the 250 blast on the opponent on 37..44, stays) and summons the Backward SP2's anchor instead:
the same `SummonMinion` on 42..52, `minion04` in `gun_wall` 3 m in front of him, whose 24 bullets are those bombs --
the same cells, the same frames of his, every field of the hit the same. `e_drive` puts it, on each of its updates
with its clock below `E_HOLD`, where his SP2's input wants its wall, by his act on that update (`e1_which`:
`evo_sp_atk02` / `_f` / `_b`): on the opponent (no stick) or `E_BEYOND` (4 m, the searchers' offset) beyond them
along the line from him to them (forward), at their height as the searchers started on them; halfway at his height
(back, as since 216). Facing from him to them; with the two on one spot his own yaw (forward: 4 m along it). In none
of the three (hit on those frames) it stays where it is, and a line says so.

**The blue reverse (E2).** `e2_stop`, first on each of the anchor's updates while it is in `gun_wall`: when the
opponent's act (`v_act`, current) has `blk_boost` in its name (`blk_boost`, `evo_blk_boost`, `rev_blk_boost`), the
anchor plays `minion04\gun_wall_off` through its own `+0x220` when that is the stock `0x907080` (`k_play_ok`, as K's
and Q's plays are): hidden, its `Death` on its frame 1 (2 real frames), no bomb. No bomb of the wall goes off after
that one; one already fired (a frame before its blast) still goes off. Then `e_is` says 2 for it and `e_drive` leaves
it, so Q never takes it for an SP1 wolf. Its play not the stock one: the wall goes on, and the line says so. The white
reverse (`boost`) and the yellow one (`atk_boost`) do not stop it.

Game state only (his act, the opponent's act and place); the plugin keeps nothing but log counts. The anchor's hits
are still a minion's (J1 / J2: `j_note` leaves them to the game) -- now with all three inputs, as with back since 216.

### The Gun SP2's beams end at its wall, the Signature's on the ground (E1, with E; changes 221, 223, 233)

The owner, 2026-11-10: "Gun SP2 looks great. Let's make the beams end where the explosives begin for each directional
input." And 2026-11-11, on 221: "Gun back SP2: the beams still go further than the wall."

**The beams.** Gun Form's SP2 fires eleven ceros on its frames 37, 40 .. 67, alternately from his left and right gun:
lasers (`Attack_LaserBullet`), each along a line the data fixes from the gun (212), locked where it is fired
(`laser_shot_lock` 1), 20 m long (`laser_max_length`), alive some ten frames. Its wall of 24 bombs stands on the
opponent (no stick), 4 m beyond them (forward) or halfway to them (back; E's anchor), and goes off from frame 70. A
beam 20 m long ran through the wall and far past it. No field of an action takes a distance, so the length is the
plugin's.

**A laser.** `OAttackLaserBulletObject` (an `OAttackBulletObject`; vtable `0x1471CA0`), made by the
`Attack_LaserBullet` component's fire code (`0x3AFDF0` → the factory `0x3DCA60` → the constructor `0x54E480`: the
object, the shot, the attack's info, the data's laser fields). The constructor runs the bullet's own set-up
(`0x9489B0`: the attack's info is copied to its `+0x350`, the attacker's handle at the info's `+0x28` -- so his object
at the laser's `+0x398`, its control block at `+0x3B8`), then the laser's set-up (`0x550940`: the data's fields into
its sync struct `[+0xA50]`; its state `+0x180` = 0, its length now `+0x184` = 0.5, the length it grows to `+0x18C` =
`laser_max_length`, `+0x108`). Then it stands the laser on its joint: attached there, its place the data's
`fire_offset_pos`, its front set (`setWorldRotDir`, `0x8B4AF0`) to the data's `fire_shot_speed` turned by the joint's
world matrix (`0x8D5460`). It updates the laser's world matrix (`0x8BD6B0`: W at `[+0x258]+0x2C0`, column vectors --
its fourth column the place, its third the front: the front row `+0x150` is W × (0, 0, 1), normalised) and keeps W's
transpose in the sync struct (`+0x5E8` .. `+0x624`: `+0x608` the front's x y z, `+0x618` the place's). Last it sizes
its hit shape, a box (`0x909FB0`: `+0x10C`, `+0x10C`, `+0x18C`), and fills the shape's descriptor with the same two.
Each update (`0x550B30`, its vtable's `+0x128`) the length now grows up to `+0x18C` (by `+0x1B4` times the frame's
share). The tip is the place plus the front row times the length now (`0x5505D0`, kept at `+0x618`); a child object is
kept at that length along the front (`0x550A3C`, `0x551517`); the hit shape is the length now and a metre, at most
`+0x18C` (`0x54F820`). Nothing else writes `+0x18C`. The beam's picture was not traced further than that: it is taken
to end at the length now, as the hit does.

**221's reading.** 221 hooked the constructor's call of the laser's set-up and measured along the shot's velocity
(`[rbx+0x10]`), taking it for the beam's direction in the world. It is not: the shot is the bullet builder's
(`0x9713B0`: `fire_shot_speed` through its own two matrices), and a laser does not fly along it -- its line is the one
the constructor takes from its joint afterwards. His 2026-11-11 log: 21 SP2s, every one `its first beam keeps the
data's 20 m -- it points away from its wall`. No beam was cut, with any input; back is where it showed. 221's tests
had fed the function a world velocity: they proved the arithmetic, not the reading.

**E1.** One site: the constructor's call that sizes the hit shape. A thunk passes the constructor's `rdi` (the laser)
as a third argument to `e1_shape`, which runs `e1_cut` and then the stock sizing: when the laser's attacker is a live
Starrk (`e1_owner`: his handle's control block in use, `a_starrk`) whose action is `evo_sp_atk02`, `evo_sp_atk02_f` or
`evo_sp_atk02_b` (`e1_which`), `+0x18C` and the box's length become the beam's length to its wall (`e1_length`):

    L = (W - (O - A) . n) / (d . n)

with A his place, n the level unit line from him to the opponent (the line E's anchor and the bombs' searchers face
along: the wall stands across it), O the laser's place and d its front -- read from the sync struct's copy of its
matrix, made a few instructions before the site (`e1_line`; refused when the copy is not a placed object's matrix: its
fourth row not 0 0 0 1, no front, a number out of range) -- and W the wall's distance from him along n: the opponent's
(no stick), 4 m more (forward, `E1_BEYOND`: the bombs' `search_shot_offset`), half of it (back) -- plus `E1_PAST`, 0.5
m: the beam ends just inside its wall (a bomb is 2.5 m across), which also keeps its hit on an opponent who steps back
while it is fired. Never longer than the data's length and never shorter than 1 m (`E1_MIN`). The data's length is
kept when the beam points away from the wall (d . n below `E1_COS`, 0.25), when the wall is beyond the beam's reach,
when the two stand on one spot, when there is no opponent and when the matrix's copy is refused. Each beam is measured
as it is made, from where the two stand then: a later beam follows an opponent who has moved. Every other laser -- his
other moves', Lilynette's, every other fighter's -- goes through the stock sizing untouched.

**Its hit.** The site is the sizing itself, so the shape is the cut length from the start; the descriptor filled after
it reads `+0x18C` again, and the update and the shape's refresh never pass it: a beam hits as far as it is seen to
reach and no further. With no stick and with forward the beams still reach the opponent (the wall is on them or beyond
them). The Backward SP2's beams stop at its wall, halfway: they no longer reach an opponent standing beyond it.

**The back wall's place.** E puts the anchor halfway on its first four frames (his 42 .. 45) and leaves it there; E1
measures halfway as each beam is made (37 .. 67). The two agree while the opponent stands still; when they move after
frame 45 a later beam ends halfway to where they are then, off the wall by half their move. Nothing is kept from one
to the other: E1 has no lane and no state but its log counts.

**Checks (optional).** At the start `e1_check` compares thirteen ranges with the stock bytes: the constructor's start
(`0x54E4DA`, 59: `rdi` the object, `rsi` the info, `r14` the data's), the set-up's start (`0x550940`, 109), the two
ways the constructor loads its matrix (`0x54EF8E`, 67; `0x54F278`, 322, with the transposed copy's four stores), the
box's making up to the site (`0x54F431`, 56) and the descriptor after it (`0x54F4FA`, 47), the shape's refresh
(`0x54F902`, 75), the update's growth (`0x55156E`, 126), the tip each frame (`0x5507E2`, 340), the matrix update's
front row (`0x8BE28C`, 197) and its (0, 0, 1) (`0x14C2420`, 12), the bullet set-up's copy of the info (`0x948BD2`,
15), the info's copy of the handle (`0x3CA790`, 31). One that differs: E1 is off with a line naming the first, the
site keeps its stock call (no thunk), the rest goes on. The two it measures the fighters with are J's `GetWorldPos`
and K's `GetWorldRot`, checked by theirs.

**Change 233: the Signature's beams on the ground.** The owner, 2026-11-11 (his list of six): "3. Cero's have an end
point, a sort of round part at the end of the beam. For gun form's signature, let's have those end points appear when
the beams collide with the ground." Gun Form's Signature (`evo_atk_ex04`, and `_f` / `_l` / `_r` with the stick: D1's
four, all on the same clip) fires 20 ceros on its frames 20 .. 38, a pair every 2 frames from his two guns, each two
lasers fired together, both locked where they are fired and 12 m long: the beam (`P033_Cero_00`'s triggers 5 .. 8
`_S`: the beam, its tip -- the effect's round end, unit `06_E_Tip` --, its clash, its end; `laser_max_size` 1.0;
`hit_count` 0) and its hits (no effect, 0.45 wide, `hit_count` 2: 046). Each points down, 0.37 .. 0.40 of its length,
from a gun 1.14 .. 1.23 m up: it meets the ground 3.05 .. 3.15 m along its line, 3.85 m from his root (the clip's own,
`research/ground233.py`), and ran on under it to 12 m, its tip with it. `laser_max_size` is the struct's `+0x10C` (the
action loader stores it beside `laser_max_length`, `+0x108`: `0x3C9F8B` / `0x3C9F5B`, in the struct it copies at
`0x3CA192`; the laser's set-up copies the struct whole, `0x3CA8C0`), the box's x and y at E1's site. `e1_cut` now
takes, after the SP2's three, his Signature's four (`e1_sig`, D1's names): a laser wider than `E1_SIG_SIZE` (0.7) -- a
beam, not its hits -- whose front points down by more than `E1_DOWN` (0.05) gets, in `+0x18C` and the box's z, its
length to the ground (`e1_ground`): (O.y - `E1_FLOOR`) / -d.y, O and d its place and front from the matrix's copy
(`e1_line`), `E1_FLOOR` 0 -- the floor every ground stage shares (DataChakka's `NEW_MAP.md`:
`Touch/bg00_touch_yuka.tch`, flat at y 0). Never longer than the data's (a ground beyond its reach keeps it), never
shorter than `E1_GMIN` (0.5: the length a laser starts at); one that starts on or under the ground, or whose copy is
refused, keeps the data's 12 m. Its tip -- the place plus the front times the length now, which grows to `+0x18C` --
then stands where it meets the ground. Its hits keep their length (a laser 0.7 wide or narrower is not cut): what the
Signature hits, and when, is as it was. Every other laser as before. A line for each of a session's first 24 beams
(`E1_SIG_LOG_MAX`). No new site, no new range: the site, the copy and the box are 223's, checked by `e1_check`.

### Lilynette's blue outfit in his second costume (O1, O2, O3; change 161)

The owner, 2026-11-07 (between 11:46 and 12:17): "Also, Lilynette needs a matching blue outfit for the alternate
costume. Change the white on her clothing (not including her head) to the same blue as Starrk's alternate costume."

**What the game does.** A fighter's summon is an object whose parts the game reads from an object config,
`Script\ObjectConfig\<chara>_<minion>.csv`, named per character and minion in `Script/Minion.fsv` (Lilynette: `pl033`
`minion01` → `pl033_minion01.csv`, her body `sp003_cos00_00`, then her head, hair, face objects and gun). The costume
table (`cos_pl033`) gives the fighter's own body, hair, face and weapons per costume; nothing gives a summon's. The
minion loader `0x440A90` (character, name) builds the regist's list (`0x8441A0`: `"Script\ObjectConfig\"` + each row's
`object_config`), finds the name and opens the file with the CRT's `fopen` (`0x440D06`; `0x10C0774` is `mov r8d, 0x40` /
`jmp _fsopen`), then parses it. It runs as a minion's models are registered for the loading and as the minion is built,
in two worlds. In a battle (any action scene: versus, training, online, the story's), the LoadMinion job `0x6A3790`
calls the minion entry `0x441740` (`0x6A38C7`) and the scenes' minion maker (their vtable slot 23, `0x6AE0A0`) the
record load `0x441C50` and the object build `0x4420C0`; the scene keeps one record per character and minion, so a mirror
match loads one Lilynette model for both sides. A fighter's costume there is the scene's global info's (the object at
`[0x141CFBAB8]`, main's `SceneGlobalInfo`, 0x4D0 bytes): player p's character at `+0x38 + 0x50p`, its costume row at
`+0x3C + 0x50p`, which the fighter loader `0x6A2DA0` (one job a player) hands `0x4C7CA0` as the row of the costume
record his models come from. In the menus (the MenuCharaLoad job: the select screen's models), a set-up `0x192670` loops
over the fighter's minions and calls the minion entry (at `0x1928EA`; its second argument the set-up object + `0xB0`),
and the menu's minion maker `0x194B50` (an `OMenuMinionBase`) copies the record and calls the object build (at
`0x194EBB`; the set-up object in `r15`, read through it right before the call and right after). The set-up object's
`+0x2A4` is the costume row: `0x192670` hands it to `0x195360` as the `cos_pl033` row it bounds-checks against the
costume count. In `cos_pl033` row 0 is `cos_00` and row 1 `cos_01`, his second costume (Base in `pl033_cos00_01`, the
blue uniform since 057).

**What O does.** O3, the loader's `fopen`, opens `Script\ObjectConfig\pl033_minion01_cos01.csv` in place of the stock
csv (either slash, any case) when Starrk wears costume row 1: in a menu's load by the set-up's answer, in any other load
(a battle's) by the scene's global info -- blue when a Starrk is among its two players and every Starrk there wears row
1. A Starrk on each side in different costumes keeps both Lilynettes white (one model for both); the stock path when the
blue csv does not open. O1 and O2 mark their thread while the stock call runs with the set-up's answer: blue when the
set-up object's character (`+0x280`, and the call's: `r8d` / the record's `+0`) is 33, its costume row 1 and the
minion's name `minion01` (the game's string, read as L reads it: byte 0 even -- short, its size byte 0 >> 1, its text
`+1` --, else long: its size | 1 at `+0`, its text at `[+0x10]`); white otherwise, so a menu's model never follows the
last battle's costumes. A mark is the thread's id (`GetCurrentThreadId`, now a kernel32 import of the DLL) shifted left
once with the answer in bit 0, in an 8-slot table, taken with a compare-exchange and freed by its own thread after the
call (a slot another thread holds by then is left alone); a mark of the thread's that a call left (an exception through
it) is cleared as its next O1 or O2 comes in; with every slot taken that load is decided as a battle's. O1 reads the
name before the call (the callee destroys it: it is passed by value); O2's thunk passes `r15` as `o_make`'s third
argument.

The data (161): `pl033_minion01_cos01.csv` (V1.7's csv with the body `sp003_cos00_01`), her model `sp003_cos00_01` in
both tiers (the `.tmd2` a copy of `sp003_cos00_00`'s; the `.lds` with her clothing's four textures recoloured), their
`file_exist.htable` rows and `sp003_cos00_01`'s two `filename.bin` rows.

**Checks.** O's sites (`E8 51 EE 2A 00`, `E8 00 D2 2A 00`, `E8 69 FA C7 00`) are all or nothing as every site's. O's
code checks are optional: the bytes before O1's call (its arguments from `[r15]`), the set-up's reads of `+0x2A4` /
`+0x2A0` / `+0x280` and its call of `0x195360`, `0x195360`'s use of the row (its bounds check), `0x441740`'s prologue
and its loader call, the 80 bytes before O2's call and the read of `r15` after it, `0x4420C0`'s prologue and its loader
call (character `[rdi]`, name `rdi + 8`), the loader's path and `"rb"` before O3's call, `fopen`'s two instructions, the
regist builder's `lea` and its folder string, the fighter loader's reads of a player's character (`0x6A2E0B`), of
`[0x141CFBAB8]` (`0x6A2FD5`) and of the costume row it hands `0x4C7CA0` (`0x6A3000`), and `0x4C7CA0`'s start (the row
checked against 11); then the rework's five files in the game's folder (the csv, both tiers' `.tmd2` and `.lds`) and
`Fnames\filename.bin`'s two rows for her model (`.tmd2` `sp003_cos00_01_mdl`, `.gnf` `sp003_cos00_01_tex`: the game
loads a model only when its registries list it). When one fails O is off (logged): its sites keep their stock calls (no
thunk is built) and she keeps her white outfit. Looks only: her model's joints are the stock file's (a copy), her
hurtbox (N's, on `ido`), actions and lanes as before; the scene's global info is only read; no game state.

Since 163 two of those ranges may carry V1.7's `dcreborn.dll`'s hooks, which it writes before O checks (plugins load in
name order): `0x4C7CA0`'s first 15 bytes as its 14-byte jump (`FF 25 00000000` and its hook's address) and a nop -- its
writer pads the stolen bytes with nops -- and the rel32 of `0x195360`'s call of the costume count at `0x1953BD`
(`0x1B57C0`: its costume banks call their own). O reads neither function, only the row they bound: each is accepted as
the stock bytes or exactly as dcreborn writes it; every other byte, the call's opcode included, as before. The owner's
first test of 161 had O off for that reason.

**Change 183: each Starrk's Lilynette in his own outfit (O4).** The owner, 2026-11-07 20:59 (his test of 160-162):
"Blue Lilynette does not show at all. It is important because if two Starrk's fight one another, they can clearly tell
which Lilynette is which if they chose different costumes." The match's load registers a minion's files once per
character and name (the LoadMinion job `0x6A3790` calls the minion entry `0x441740` for each to-load entry not yet in
the record list `[scene + 0x318] + 0xAE8`, 0x70 bytes a record; the entry's loop over the csv's rows registers each
row's model files in the match's files, and the record keeps them at its `+0x48`), so 161 could load one body for two
Starrks. A summon builds her anew: the minion maker `0x6AE0A0` (the scenes' vtable slot 23) finds the record by the
summoner's character and the name, checks its files through the loader (`0x441C50`) and calls `0x6AE590`, whose call
of the object build (`0x6AE6E4`) reads the csv again (O3's `fopen`) and looks each row's model up by its path among the
match's files (`0x15CA90`: `resource not loaded in this scene [...]` and an empty model when it is not there). So O3,
unmarked with two Starrks in different costumes -- the match's load and each summon's check -- opens
`Script\ObjectConfig\pl033_minion01_both.csv` (`o_both`: V1.7's csv and one row more, `sub8` `body_cos01`, her blue
body), so both bodies are registered; and O4, the build's call, runs it with the thread as the summon's (its id in
`g_o4_tid`, the answer in `g_o4_blue`; O3 takes it as a mark): blue when the summoner -- the actor in the request's slot
(`[r13 + 0x40]`, as `0x6AE590` reads it after the call), a Starrk (`+0xC00` 33) in that slot (`+0xC20`, his HUD slot,
C1's) -- has costume row 1 in the battle info (O's `[0x141CFBAB8]`, player p's row at `+0x3C + 0x50p`), white in
another row; when the summoner is not read, the match's answer (two Starrks in different costumes: white, which their
load has loaded too). The request's layout is 0x6AE0A0's (the scene at `+0`, `0x6AE233`; the summon's copy at `+0x40`,
`0x6AE265`), the same through the deferred summon's job (`0x6DF070`: `add rcx, 0x10` / `jmp 0x6AE590`). O4's checks
(`0x6AE5B7`'s `mov r13, rcx`, the call and its arguments, the reads after it, the summoner's read in `0x6AE0A0`, the
request's scene and copy, the job's entry) and the csv in the game's folder are optional: without them O4's site keeps
its stock call and two Starrks in different costumes keep both white (161's line). When the csv does not open in a
match O4 is off from then on. Looks only: which csv a build reads; the match's files and game state are not touched
otherwise. V1.7's DataChakka plugins (`dcbossrush`, `dcgallery`, `dckeys`, `dcreborn`, `dcstory`, `dctrainstage`):
none of their 4- or 8-byte values points into O4's ranges or the 64 bytes before them.

**Change 222: his wolves' dark-blue coat (O, no new site).** The owner, 2026-11-10: "Let's make the alternate
costume wolf's color match the dark blue on Starrk's fur coat in his alternate costume, much like we did for Lilynette,
so that two Starrks fighting each other can differentiate between their wolves." The wolves are minions too --
`minion00` (the vanilla wolf attacks), `minion02` and `minion03` (Wolf Form's pack and its strings), `minion04` (the
SP1's wolves; the Gun SP2's anchor) --, each with a one-row object config naming `pl033_wep02_00_00`; Starrk's own
weapon slots for that model are shown in no state (`WepVisible`'s pl033 row), so the summons are every wolf a match
shows. O treats them as it treats `minion01`:
- `o_wolf` (a name: `minion00`, `02`, `03`, `04`) beside `o_lily`: `o_want` marks a menu's load of one for a Starrk in
  costume row 1, and `o_summon` (O4) runs a wolf's build with its thread as the summon's and its summoner's answer;
- `o_wolf_path` (a stock csv's path, either slash, any case) beside `o_stock_path`: O3's `o_fopen` hands those four
  paths to `o_wolf_open`, which opens `Script\ObjectConfig\pl033_minionNN_cos01.csv` (the model `pl033_wep02_01_00`)
  when the mark, the summon's answer or -- with neither -- the battle info says his second costume, and
  `pl033_minionNN_both.csv` (V1.7's row and `sub0` `body_cos01`: both models registered) for an unmarked read with two
  Starrks in different costumes, while O4 is on and those csvs open; the stock file otherwise and when a csv does not
  open. A `_both` csv that does not open ends that for the session: such a match then shows every wolf in the stock
  coat (the stock model is loaded in any case), never a wolf whose model is missing.
- `o_wolf_files` at the start: the model's four files, the eight csvs, and `filename.bin`'s two rows for the model
  (`o_rows`, the read `o_listed` uses for hers). Without them the wolves' part is off (a line): `o_wolf` and
  `o_wolf_path` then answer -1 and the four paths are any other file's to O. With O off the wolves' part is off too;
  with O4 off (its checks or 183's csv) the wolves follow the battle's answer as she does (two in different costumes:
  the stock coat).
The model (`tools/b222/scripts/recolor222.py`): `pl033_wep02_00_00`'s diffuse re-coloured block by block -- the
coat's one flat block becomes the block `pl033_cos01_01` paints its fur with (`#424D6E` on the pixel), the white's the
block it paints its cloth with (`#8996C0`), every other block's endpoints are fitted to its colours mapped the same way
(its indices kept) -- and its flat shade texture `#394546` -> `#151A25`; warm blocks (the eyes' red, the tongue) and
the eyes' glints stay. Its name follows the game's pattern for weapon models (`_wep02_<variant>_<slot>`), so the
loader's physics name for it is the stock wolf's (`0x440680`: the name up to `_wepNN`, `_`, its last two characters).
Looks only: which csv a load or a build reads. A summon reads its csv on every build (the game's own way), so the
lines are capped: a player's wolves in one coat twice a session, the csvs eight times.

### The Motivation HUD and the wolf icons (H, U1; changes 072, 074, 078, 144)

The owner, 2026-10-27 04:38: "There is a 2D resource in the game called "icon_pl033" we can use that as the
motivation meter indicator on the HUD. Probably place it in a similar position to where Grimmjow's
annihaltion/decimation state indicator is. We can either have the icon fill blue from bottom to top to indicate its
current state, or put a bar next to it like Grimmjow. When motivation is full, we can have the icon pulsate like
Yhwach's eye icon on his almighty indicator."

Starrk's unique HUD is Grimmjow's gauge -- the bar with the diamond icon, where Grimmjow's Annihilation / Decimation
indicator sits -- carrying Starrk's emblem. In Base the bar is Motivation / 100, coloured by Motivation's band since
change 074: white at 0, lime green (120, 220, 40) at 1..49, light blue (110, 200, 255) at 50..99, dark blue (0, 65,
232) at 100 (072: Grimmjow's blue (30, 100, 175), light blue (64, 156, 255) at 100). At
100 it also plays the engine's full-charge glow (`gauge_full_in`, `full_charge_loop1`),
and the emblem grows and pulses (Grimmjow's `level_up`, then `loop2`); below 100 both calm down. Outside Base (Gun
Form, Wolf / Sword Form) the gauge slides out (`gauge_out`) and slides back in (`gauge_in`) in Base, where Motivation
starts again from 0. The pulse is Grimmjow's own icon animation; Yhwach's eye (his Almighty indicator) is not copied.

**The data** (the version's `Overlay/`, replacing stock files as V1.2 replaced Pl005's and Pl022's; the launcher
restores them on a version switch): `ui/script/scene/ActionUniquePl033_0.bin` / `_1` (Grimmjow's, its three resource
names `ui_ActionUniquePl038_N_mdl / _mot / _fnt` renamed to Pl033's, the same length); `ui/script/anim/` and
`ui/ui_ActionUniquePl033_{0,1}_mot.cat` (Grimmjow's); `{00HIGH,01MIDDLE}/ui/ui_ActionUniquePl033_{0,1}_mdl.cat`
(Grimmjow's models, the icon's textures replaced: `icon_pl033`'s emblem, pale (222, 234, 248) in the `off` slot and
blue (64, 156, 255) in the `on` slots, the arrow turned blue; BC7 like the stock ones). The `_fnt` containers are the
same 284 bytes for both characters, so the stock ones stay. The game picks the screen by uiId (`0x21CD90`:
"ActionUniquePl033_" + the side) and loads it before it builds the controller. Since change 078 these files also carry
the stock wolf row (below).

**H** (no exe site). The master's controller factory (`0x21EE30`, one shared detour, `host->uifactory_register`)
hands uiId 33 to `h_factory`, which builds what the factory builds for a generic gauge (`0x21FE63`: `new` 0x18, the
base constructor `0x205540`, the Gauge vtable `0x143F230`, a 0x18-byte element vector) and puts its own vtable in
before Init -- the shape the master's Byakuya (`pl022_gauge.c`) and Zangetsu (`pl005_gauge.c`) controllers have. The
vtable is Gauge's 36 slots (its complete-object locator in front, zeros after slot 35 past the 512 entries a vtable
scanner at `exe+0x11B474D` reads), four of them H's:

| Slot | H's | Stock (Gauge) |
|---|---|---|
| 1 Init | Gauge::Init (`0x207050`), the bar's colours, ShowNow(0) (slot 33), the icon found by name and put on `loop1` -- Pl38::Init (`0x215390`) without its 0x48-byte handle block | `0x207050` |
| 2 Update | the bar, its colour, Base-only visibility, the line and the icon (below), then Gauge's own slot 2 (`0x207490`: each element's state machine `0x207E00` and the palette push) | `0x207490` |
| 23 roster | exactly the screen's three nodes: `ui_cha_unique_gauge00_L` / `_R`, `ui_gauge_line00`, `ui_pl038_unique_icon_L00` / `R00` (a name not on disk crashes the engine's lookup: `pl022_gauge.c`'s phantom entry); since 078, when both screens carry the wolf row, also its seven as Pl33's roster (`0x2139F0`) lists them: `ui_pl033_unique_icon_base`, `ui_pl033_unique_icon00` 0..5, one name for both sides | `0x206B40` |
| 26 SetRate | nothing: the lane-timer loop (`0x48CBF0`) feeds a unique gauge from lane `+0x1A10` while bit 0 of `+0x1098` is set (Starrk's SP2 install), and the Motivation bar is not that timer | `0x208370` |

Its InitParam is the factory head's (`0x21EE48`..`0x21EE91`): the side folded with the screen-swap byte `0x1CDE72D`,
layout `ui_reiryoku_L00`, joint `j_unique_gauge00` -- Grimmjow's place (Starrk's own InitParam names `root`, his wolf
row's). Each frame, in that order: the fighter is found from the controller (Work `+0xD0`, a live handle, chara id
33 at `+0xC00`); the value is Motivation (lane `+0x1A14`) / 100 × the element's max (1.0), 0 outside Base; below 100
the element's hold (`+0x98`) ends -- the stock state machine keeps it until the value reaches 0, as Grimmjow's gauge
empties; the colour; the mode (`+0x90`) is 5 outside Base (gauge_out, then hidden) and 1 when it comes back hidden in
Base (gauge_in). The state machine hides the gauge and the line at the end of gauge_out but shows only the gauge
again, so H shows the line ("Normal", SetFlag `0x22A4B0`) when the element comes back, and hides / shows the icon
with the element. The icon is Pl38::slot2's (`0x215510`) keyed on Motivation 100: `loop1` → `level_up` → (done)
`loop2`, and `loop1` below 100.

Everything H keeps is UI state, per screen side: the controller its Init ran on, the icon node, whether its gauge
and line were found, the last visibility and two log flags. It never writes a lane or the fighter, so nothing in the
simulation changes and the two machines of an online match may show their HUDs as they please. A node is used only
while its first qword is a vtable inside the exe image (a node can die within a match); a dead icon is dropped, never
written. FindNode's reference is kept, not released (`pl022_gauge.c`: a leaked reference per side per match against
releasing a node the engine still uses). A frame whose controller has no Work or no element vector is skipped, as
`pl022_gauge.c` skips it.

H is registered only when both installed scene files name its three nodes: Gauge::Init and the state machine use the
gauge and line nodes without checking them, so H never runs on the stock wolf row's screen. Without H (the plugin
declined, or the factory refused uiId 33) the game builds its own Pl33 controller on this screen; on 072's screens it
finds none of its icon nodes and checks every node before using one (Init `0x213B00`, Update `0x213E40`, the
wolf-icon setter), so nothing drives the gauge on screen; on 078's it finds its seven and the stock wolf row works as
in vanilla (the icons the game's direct calls ask for, none in form 0), the gauge left hidden.

**The emblem's colour (H, change 074).** The owner, 2026-10-27 22:43: "Let's change the color of the bar and the icon
on the HUD depending on each motivation state. 0 Motivation should stay is, white. 1-49 should make the bar and icon
lime green. 50-99 should be light blue for bar and icon. 100 should be dark blue with the pulsing effect it has now."
The band is Motivation truncated, as W1's (0 / 1..49 / 50..99 / 100). The emblem is tinted through its node's
per-object colour table: a vector at node `+0x19B0` (begin; end `+0x19B8`) with 32 bytes per object of the node's
model, made when the node is set up (`0x2222AE`: one per object, RGBA at `+0x10`..`+0x1C` = 1.0) and written by
Gauge's palette push (`0x2075A0`: the objects `gauge01` / `gauge02`, RGB at `+0x10` / `+0x14` / `+0x18`) and by the
engine's own setter `0x224790` (node, name, r, g, b). The screen's animations are tmo1 curves (transforms), not
colours. Every frame H writes the band's multiplier into every entry of the icon node (17 objects; alpha untouched):
white (1, 1, 1) at 0 -- the art as shipped --, (0.55, 1, 0.2) lime green, (0.55, 0.85, 1) light blue, (0.2, 0.4, 1)
dark blue. A table that is not whole 32-byte entries, empty, or over 64 entries is left alone.

**The wolf icons (H, change 078).** The owner, 2026-10-27 22:43: "The wolf stock count will be the vanilla wolf
stock count icons." The game loads one unique screen per side, by uiId (`0x21DA20`: the two screens at `0x141CDE758`
/ `0x141CDE760`), so the stock wolf row goes on Starrk's screens beside the gauge, file by file, the way the game's
own Pl014 screen pairs a base row with generic gauges and the master's Pl005 screen adds five icons to Grimmjow's
(`tools/b078/scripts/uidata078.py`): the scene gets the row's root `ui_pl033_unique_icon_base` (a second root) and its
six `ui_pl033_unique_icon00` on the root's joints `j_iconL1`..`L6` (`R1`..`R6` on side 1), their records as shipped
(1036 bytes); the anim script its two models' animations (`loop`; `loop`, `in`, `out`) after the gauge's three (the
parser, `0x3397D0`, reads cameras then models by count and drops its two offset lists); the `_mot` container their two
`tmo1` members after the gauge's three; each `_mdl` container their two models and two texture lists, the names
models first, then texture lists (11 members). Every member is the shipped one (072's for the gauge, the
`_launcher_vanilla_backup` copies for the row); only the containers' tables are rebuilt.

Base::Init (`0x205740`) hangs every root of a unique screen from the controller's joint -- the layout node's child,
then the root's SetParentJoint (CUiBase's vtable slot 12, `0x8B6150`) with the controller's joint name --: for H that
is Grimmjow's `j_unique_gauge00` ((201, 60) in `ui_reiryoku_L00`'s model), for the stock row `root` ((0, 0)), where its
icons sit at (220..20, 70) on side 0 and (-220..-20, 70) on side 1. So H's Init, after Gauge::Init, calls the row
root's SetParentJoint with `"root"` (it stores the name and its hash and marks the transforms dirty; the same name
again changes nothing), plays its `loop` and shows it -- Pl33::Init's steps -- and hides the six icons (Base::Init
hides every node of the screen; `"Normal"` off). A row root that is not on the screen, or whose slot 12 is not
SetParentJoint, leaves the row off (a line).

Every frame, after the gauge, H asks for n icons: in Reawakening (form 2) the stock (lane `+0x1A38`, read only; the
integer part, at most 6; NaN or below 1 → 0), in Base and Gun Form none -- the stock row's Update hides the icons in
the form its owner has no wolves in (Base's slot 22 is the fighter's form, `+0x1094`). A new n runs the stock
setter's body (`0x2142B0`, without its early-outs): an icon below n that is hidden (the node's visible byte `+0x136`,
which the setter tests at `0x214371`) or on `out` plays `in` and is shown; an icon at n or above on `loop` or `in`
plays `out`. And every frame the stock Update's icon loop (`0x213E40`): `in` played out → `loop`; `out` played out →
hidden. So the icons follow every write of the stock: W's moves and burns, ApplyWolfDelta's, and the game's own
(Training's reset of the battle state, `0x14BB40`). The nodes are kept with their handles' control blocks (FindNode's
reference kept, as for the gauge's icon); a node is used only while its control block's use count is not 0 and its
first qword is a vtable in the exe, else it is dropped. Everything is UI state; the lane is only read. h_build also
checks CUiBase's slot 12, SetParentJoint's first bytes and the setter's test of `+0x136`; H takes the row only when
both installed scene files also name the row's root and icons (072's screens: the gauge alone).

**The burning wolf (H, change 144).** The owner, 2026-11-05 20:35: "He also needs a visual indicator on his wolf stock
count, a blue burning/ember effect that burns the stock icons from top to bottom, indicating how long a wolf stock has
left before it runs out."; 2026-11-06 01:42, of the mock-ups: "The "A burnt away" option looks really good. Lets use
that for the ember indicator." The data: the wolf icon's model (`ui_pl033_unique_icon00`; member 5 of each `_mdl.cat`,
both tiers and sides -- `tools/b144/scripts/data144.py`, `icon144.py`, `tmd0ui.py`) has its `icon` quad (the wolf on its
shield, texture 4) cut into 12 strips down the shield -- `icon_c00`..`icon_c11`, the icon's own material, the texture's
margin with the first and the last, so the burn moves down the art at an even pace -- and a glow over each --
`icon_g00`..`icon_g11`: a new material, `button_efe00`'s additive soft round glow (texture 0) at a constant colour with
the icon's own alpha track (it fades in and out with the icon), each two strips tall on its strip's middle, a quarter
wider than the shield there, the whole round glow across it (it fades out just past the shield's sides and to nothing at
its top and bottom: the independent review's N3) --, 30 objects in all (the largest of the 67 shipped unique-HUD models
has 28; a node's tables are made as long as its model's objects); every other object, the bones, the animations and the
textures as shipped; the old `icon` object gone (its name left in the string table). Every frame, after the row's
update, H paints the icons through their per-object colour tables (`+0x19B0`, as 074's tint; the engine's own setter and
the master's Reverse bar write the same multipliers): the burning one -- the last shown, n - 1 in Reawakening: the wolf
the stock loses when its 5 s run out (W's burn; a move that takes wolves takes it first, one that adds them moves it to
the new last) -- to h = 12 x lane `+0x1A50` / 300 (0..12; not a number or below 0: 0, past 300: 12): strip k's alpha
clamp(k + 1 - h) (above the line gone, the line's own part-way), its colour tinted toward (0.55, 0.80, 1.00) over the
1.5 strips under the line, black once gone; glow k's colour (0.30, 0.62, 1.00) x its strength -- 1 on the line, 0 at
0.75 strips above it and at 1.5 under it, times a flicker (0.72..1.00, a hash of the strip and the side's UI frame / 4)
-- with its alpha left alone (additive: black adds nothing); `icon00_glitch` black and clear (its loop flashes the whole
wolf; it draws additive). Every other icon is painted whole: the strips white and opaque, the glows black, the glitch
white and opaque. The blacks are for a renderer that would not weigh an object's alpha (the review's R1: the engine's
own fades write it, so it should): a gone strip would then show charred, and the glitch add nothing. An icon playing
`out` is left as it was, so a spent wolf leaves as it burnt and one taken by a move leaves where it was. The objects are
found by name once a screen, on the first live icon (the engine's FindObject, `0x222510`: the CRC-32 of the name seeded
with its length against the model's object records -- the walk the engine's own setter `0x224790` uses), each index
below the table's length and no two the same, and every icon's table must be that length; a model without them
(078..143's data under this plugin) gets no burn on that screen (one line). H reads the lanes and writes only the icons'
tables: UI state, as before. Without H (the plugin declined, or another owner of uiId 33) the stock Pl33 controller
drives the icons with the engine's default colours: every icon is covered by its 12 glows, lit white (the review's N1).
For his test: the model is the first tmd0 the rework rebuilds (every section in the shipped order and alignment, the
index and vertex ends meeting the next sections as the loader expects: the review's R3), with 30 objects where the
largest shipped has 28 (R2; 11 strips would make 28). Preview: `tools/b144/scripts/preview144.py` draws the strips from
the model with the shipped textures and burn144's numbers (the plugin's, in Python).

**U1** (`0x2142B0`, above). Pl33's wolf-icon setter is not a virtual method: the game calls it directly for whatever
controller uiId 33 has (`0x21EC00`, the HUD helper the wolf count changes reach, and `0x14BB40`'s Starrk case,
twice). On H's gauge it would read Pl33's icon block through the element vector; U1 lets it run only on a Pl33
object, so the stock wolf row works whenever H is not in charge. Since 078 H draws the wolf icons from the stock
itself, so the skipped calls lose nothing.

### Fighting spirit after the Reawakening (F1–F4)

The exe gives a short list of characters, by a 64-bit id mask `0x100010000a` = {1, 3, 20, 36} (Ichigo, Uryu, pl020,
Ulquiorra), a fighting-spirit rule for form 2: entering it fills meter 2, the meter selector keeps accruing into that
full meter, and the state machine leaves their Sublimation/Spirit Drive flags as they were. Every other character
enters form 2 with meter 2 empty and climbs back through Sublimation. The owner wants Starrk's Reawakening to behave
like Ulquiorra's, so the four copies of the mask gain bit 33.

### The HUD Kikon number (H1, with the data)

The resolver `0x14014ABD0` takes the maximum `soul_damage` over the Kikon nodes that are performable right now, then
switches on the character. Starrk's case (`0x14B812`, owned by `pl033.dll`) overrides the value in form 1 when his
own Konpaku is ≤ 3 — vanilla Primera. In the rework form 1 is Gun Form, so H1 sends id 33 to the default case, and
the data does the rest: the Wolf Kikon nodes are gated on wolves ≥ 1 (`unique_combo 5`) and the Sword Kikon nodes on
wolves ≤ 0 (`4`), so exactly one Kikon is performable and the bar shows that one.

### The healthbar Kikon number at Sublimation (K1)

The number on the opponent's healthbar is a cache, fighter `+0x1320`. Each frame the opponent's update reads it and
hands it to the HUD, and only the resolver `0x14014ABD0` writes it. The game runs the resolver when the fighter starts
an action, takes a hit, transforms or changes a status. It does not run it when the fighting-spirit state machine
`0x46C3C0` turns Sublimation (`+0x11F0`) on, so a Starrk standing still in fresh Sublimation showed the old number.
The Kikon itself always took the right one, because the node check reads `+0x11F0` directly.

K1 detours the state machine's entry. The detour:
1. remembers Starrk's Sublimation byte;
2. runs the state machine through a trampoline;
3. when the byte changed, runs the resolver with the same four handles the game's own callers build (the tail of
   `0x475D50`):
   - the opponent's handle (`0x140B10` from `+0x5D0`, when `+0x610` is alive);
   - `0x3DBCB0` from `+0x780`;
   - `0x095410` from `+0x4D0`, after `0x40FF40` on `+0x4B8` when `+0x518` is 0;
   - his own handle (`0x144D10`).

The resolver releases the handles. Every other character, and every call where the byte did not change, returns as
before.

### A whiff, for the combo graph (W1)

The combo graph can gate a node on the current attack's result with two variables, `hit_combo_stop` and
`guard_combo_stop` (1 = only after a normal hit / a guarded hit, −1 = only without one). The node gate `0x140423090` ORs them: a
node passes when its hit condition holds OR its guard condition holds. So −1/−1 passes on a hit (no guard), and "no hit
AND no guard" — a whiff — cannot be said with them. The status bytes they read are `[fighter+0xBB0]+0x704` (the current
attack hit) and `+0x708` (it was guarded); an attack command resets them.

A node can also carry `unique_combo`, which the gate asks the character about (`CheckUniqueCombo`, then Starrk's
handler `0x140506F90`, values 1–23 through a jump table, anything else false). W1 adds value 24, true when both bytes
are 0. The stub (85 bytes, in a block from `host->alloc_near`; no stack, no calls):

    cmp r9d,23 / jne orig                      ; r9d = value − 1
    mov rax,[rbx+0xBB0] / xor ecx,ecx          ; rbx = the fighter (the handler loaded it)
    cmp byte [rax+0x704],0 / jne done          ; hit
    cmp byte [rax+0x708],0 / jne done          ; guarded
    mov cl,1
    done: mov bl,cl / jmp [0x140507002]        ; the handler's own exit: release the handle, return bl
    orig: cmp r9d,0x16 / ja default / jmp [0x140506FD9]
    default: jmp [0x140507278]                 ; release the handle, return false

The rework's Gun table uses it on node 128 (`atk_dx01`, AutoCombo, action frames 34..36, after heavy 1's beam): a
heavy 1 that misses goes into the out-of-meter animation. Value 24 means nothing to the vanilla data (its values stop
at 23), so other users of the handler are unaffected.

### Steering the Gun Form Signature with the analog stick (D1)

The Signature has four actions, picked by the combo graph from the stick at the press: `evo_atk_ex04` (no
direction, data travel 0.8), `_f` (up), `_l` / `_r` (left / right), each 7.0 (5.3 until change 044). Since change 011
all four play the
same clip, `pl033_evo_atk_ex04` (Soul Resurrección's rainstorm), whose root moves forward only (`D1_VX` 0, `D1_VZ` 1
for all four; in 010 the side actions played Starrk's side steps). D1 makes all four follow the analog stick while
they play:

- no stick, or a stick within 45° of straight back: 0.8 forward over the whole move (back is the Backward
  Signature's);
- a full push (0.9 or more) anywhere else: 7.0 that way (5.3 until change 044), diagonals included (a back-diagonal
  counts as its sideways part); in between, a share of the way from 0.8 to 7.0 (dead zone 0.25).

Since change 044 the clip's root also keeps its speed through the move: on a full push about 0.15 a frame from frame
25 to 46 (it used to fall to about 0.06 by 41), so a turn of the stick late in the move still carries him. That is
data (the clip's `ido` z and the three stick actions' MotionMoveRate, 7.0 over the clip's 4.3182); D1 only changed its
distance, `D1_D_FULL` and `D1_DV`.

How. The mover `0x1408F24D0` (slot 37 of `CModelAnim`, the component that plays a model's animation) turns each
frame's root motion into a world vector: world = Z·r0 + Y·r1 − X·r2 (X = his left, Z = forward; r0/r1/r2 the rows at
`[this+0x258]+0x150/0x160/0x170`), times the MotionMoveRate scalar `[this+0x3F0]`. At `0x8F2AD0` x is in xmm8 and z in
xmm11. The thunk saves the volatile registers, passes the mover and the two spills to `d1_move`, reloads, replays
the two instructions it replaced (their flags decide the `je` at `0x8F2AD7`) and jumps back. `d1_move` replaces the
horizontal direction by the stick's, keeping the clip's timing: the length is scaled by target distance / the
action's data distance.

Who. The mover's `+0x188` is a copy of the self-handle the game builds for every game object (`0x1400FE460`:
`+0x00` = object `+0x58`, `+0x20` = the object, `+0x38`/`+0x40` = a weak pointer; main's `hrprobe` measured `+0x00` =
fighter `+0x58` in game). The mover calls that object only while the weak pointer's use count is not 0
(`0x8F2BC8`..`0x8F2C52`), and D1 reads it only under the same test. Then it must have the vtable of `OPlayableBase`
(`0x1463F70`) or `OOnlinePlayable` (`0x142C178`) (RTTI: with `OMenuCharacterBase` the only classes deriving from
`OPlayableBase`, each with FighterUpdate `0x4784C0` at slot 37; menu models are left out, their stick fields are never
written), id 33 (`+0xC00`) and one of the four action names (`[[f+0x448]+0x3B0]+0x60`, as Starrk's form-1 per-frame
body reads it; the names exist only in the Gun Form's table). The stick is `+0x1348` x, `+0x134C` y, written every
frame at `0x140422820` from the input bytes the combo graph uses (on the frame an action starts, `0x1404A5400` snaps
it to four directions).

When it does not steer (the frame keeps the game's own vector):
- while the action clock `[[f+0x448]+0x3B0]+0x230` (the animation time since the action began; set at
  `0x1408E0FDA`, advanced at `0x1408E32B5`) is below 3: the act cross-fades from the previous animation over its
  first 3 frames (`fusion_frame` 3.0), so the vector still carries the outgoing motion;
- on any frame whose vector is not the clip's own direction (cosine below 0.9; the three clips move along one axis
  only, so it is 1 when nothing else is mixed in). The first such frame is logged once; nothing is switched off.

Online: everything D1 reads is game state both machines share (the stick bytes are synced input), and it keeps
nothing between frames (only log-once flags): each frame is decided from what the game holds at that moment, on
both machines and in a replayed frame alike.

### The Backward Signature does not follow a hoho (D2, with A4's update; change 329)

The owner, 2026-11-16, from the beta's testers: "Fix back signature to not track empty hoho". Gun Form's Backward
Signature (`2_evo_attack_evo_atk_ex05`) turns him to the opponent until its second cero -- its `RotateSpeed` 2.0 on
0..50 (changes 189, 206) -- and each cero leaves its gun along a fixed line ahead of him (on 47 and 51), so both go
where the opponent is as they leave. The game's turn (`0x4852A0`, the fighters' vtable slot 108 at `+0x360`: toward
his rival `[f+0x5F0]`, the yaw of GetWorldPos's difference stepped by his rate `+0x904` times `+0x908` degrees, 5, a
tick) leaves out a rival whose `+0x1271` is set or who is in the first 10 frames of their `syunpo_out` (type 23 at
`+0xFA0`: the command table's 23, built in `0x1404A5400`), and then turns to them again: at the Signature's 10 degrees
a tick he caught up with where a hoho made well before the shots had gone, and the ceros hit there.

**D2** (`d2_tick`, from `a4_update` before his FighterUpdate) is for a live Starrk in Gun Form (`+0x1094` 1) whose act
-- `v_act`, the act his clock runs in, current on its first frame -- is `evo_atk_ex05`, with its clock (`a3_clock`)
below 51 (its second cero). When the opponent's act has `syunpo` in its name (the hoho: `syunpo_in`, `syunpo_out`,
`syunpo_out_just`, with a form's prefix or none) and his rate is above 0, the rate is written 0. The game's turn does
nothing at rate 0 (`0x4854D9`: `comiss` / `jbe`), so he keeps the facing he had as their hoho began and both ceros
leave along it. The data's `RotateSpeed` writes the rate only as it starts (`0x3A2BF0`: its `speed_rate`, written at
`0x3A2C68`) and, as it ends, puts his base rate back only when the rate is still its own (`0x3A2C90`: the compare at
`0x3A2CEF`), so the 0 holds to the shots with nothing kept: a hoho is not followed once it starts, wherever it ends.
From 51 the data's `RotateSpeed` 0 holds him, as before, and the next action's play writes his rate again (the type
setter `0x4A9A10`), as it always does. Only an empty hoho: when the opponent attacks out of it (their act with `atk` in
its name and no `syunpo`: the hoho's follow-up `sp_step_atk..`, or any attack) while his rate is 0 and his clock is
below 50 (the end of the data's 2.0), the rate is written back to the data's 2.0 and he turns to them again.

Game state only (his act, clock, form and rate, the opponent's act), the same on both machines; the plugin keeps
nothing but log counts. Optional (`d2_check`): five ranges by their bytes -- the `speed_rate` name (`0x1458190`) and
the `RotateSpeed` start's load of it (`0x3A2C19`), its start's write (`0x3A2C5C`, 18 bytes), its end's compare
(`0x3A2CE0`, 22) and the turn's test (`0x4854D9`, 20); when one is not as expected D2 is off (logged) and the rest
goes on. No site, no claim; no row of main's ledgers is in the two `RotateSpeed` functions (`0x3A2BF0`..`0x3A2D54`) or
in the turn (`0x4852A0`..`0x485718`).

### His reverse after a step is white (R5; change 335)

The owner, 2026-11-16, from the beta's testers: "Fix yellow reverse problem, during combos he can't white reverse after
a step, his yellow timer is too long" and "Yellow is occurring after hakugeki an enemy in red health, even after a step,
which should always be white. His yellow reverse input window is too large."

A Reverse's colour is `0x470DB0`'s (the fighter, his action's type `+0xFA0`): yellow `0x12` (`atk_boost`) when his
action is an attack (types 5..8, 26, 40, 41, or `+0x12F9` set) whose own hit holds the rival (their lock `+0x10DE` /
`+0x10E0` / `+0x10F4`; their hit record `[+0xBB0]`'s `+0xFB0` name and `+0xFC8` serial his action's and his `+0x918`),
blue `0x13` when he is hit (14..20, 29) or guards while locked, else white `0x11` (`boost`); with `+0x1298` or `+0x1300`
set never yellow. Its two writers put it in `+0x12FC` every frame outside a Reverse, and a Reverse plays that one (the
resolver at `0x4A6035`: white when that colour is locked, `+0x1168 + colour x 4`; `0x470740` its state). The Reverse
gate `0x4705E0` asks it at `0x470622` and refuses the Reverse while that colour is locked (the command resolver, the HUD
and four more ask the gate). Main's `yellowrev.dll` wraps `0x470DB0`'s entry for every fighter but Zangetsu: a white
answer is yellow while the rival is in hitstun at all (their lock in a `dam_*` reaction or type 14, not a guard; not in
the Kikon hold) -- so after his Hakugeki on an opponent in red health his reverse stayed yellow as long as they were in
hitstun, out of a step too.

**R5** (`r5_write` from the writers' calls, `r5_gate` from the gate's) gives the answer as it comes (yellowrev's when it
is there), except for a live Starrk (`a_starrk`): a yellow answer while his action is not an attack as the stock counts
one (`r5_attack`) is white when his action is a run, a step or a dash (types 2, 3, 4) or his mark is set -- the stock's
own answer there, which is never yellow outside an attack. The mark (one per HUD slot, its fighter kept) is set by the
writers on a yellow answer in a run, a step or a dash and cleared by them on any other answer (the rival's stun over, he
is hit, the engine's white-only) and on a yellow one in an attack: after a step his reverse is white until his next
attack or the end of the rival's stun. The gate only reads it, so the HUD's and the CPU's asks never move it; the
writers run in the fighters' updates, the same on both machines online. His reverses in his attacks (and out of them
while no step came since), every other fighter's, and yellowrev itself are as they were. Not looks only: his Reverse's
colour. The stock netcode plays each frame once, in lockstep, and the mark moves only by what both machines share (his
type, the colour's answer); under a rollback re-run (main's rollback lab) a mark set in a frame that plays again
differently stays until the writers' next answer clears it. Not tested online.

Optional (`r5_check`): ten ranges by their bytes -- each site's neighbours (before it the type into edx and the fighter
into rcx; after it the writers' store into `+0x12FC` and the gate's read of `+0x1168`), the colour after its first
instruction (yellowrev's five bytes, not read) through its attack test (`0x470DB5`, 106 bytes: the mask `0x300040001E0`
and `+0x12F9`), its yellow return (`0x47104F`) and its white / blue one (`0x471129`), and the resolver's read of
`+0x12FC` (`0x4A602F`, 46); when one is not as expected R5 is off (logged), its three sites keep their stock calls and
the rest goes on. Checked against main's ledgers (`CLAIMS.md` at `c6f54d0c`, `BERG_CLAIMS.md` at `cc06bcf7`): no claim
overlaps its sites or its ranges; `yellowrev.dll` claims the colour's entry (`0x470DB0`, 5 bytes: R5 calls through it
and reads from `0x470DB5`); in the gate `pl023rework.dll` claims `0x470609` (3 bytes, ending 15 bytes before R5's first
range there) and `pl052.dll` `0x470663` (0x49 bytes, 0x2F after its last); `pl023rework.dll`'s `0x481C4D` (3 bytes) ends
0x34 bytes before the second writer's range.

### The blockstun from his clock (C2; change 335, moved in 336)

The owner, 2026-11-16, his test of 333: "Seems inconsistent. Sometimes -8 up close, sometimes -11." 333 gave each of the
Signature's lasers a blockstun by its frame (`guard_fix_time` 72 - start for the hit lasers, 75 - start for the beams),
so the opponent was free on his 76 when a laser was blocked as it fired. His log showed the two things that move it: the
beams take longer to reach an opponent the farther they are (each frame of that, a frame less negative), and each
blocked hit laser's 3-frame block hit stop held his clock (each such frame after the last block, a frame more negative).
Since 335 no laser has a block hit stop (the data: the hit lasers' `guard_hit_stop_time` 3 -> 0, their `guard_fix_time`
75 - start as the beams'), and C2 takes the stun from his clock at the block itself. Since 336 (his test of 334 and 335:
"base light 3 is sometimes -5 on block and sometimes -4") Base's light 3 too: its stun 32 gives -5 when its first active
frame (his clock 20) meets the opponent and -4 on its second (21); 53 - his clock gives 33 and 32, -4 either way.

335 put C2 on the reception's pick at `0x499F9A`, which is the block's chip-damage share: the larger of a table's value
and the record's `[r12+0x8C]`, which the guard path clamps to 0..1 (`0x4A03EB`) and multiplies by the damage, not the
blockstun. The Signature's lasers have none, so it was 0 and C2 kept it: no C2 line in his test and nothing changed (his
readings -5 / -6 by the distance, the data's). Since 336 that pick is the game's again and C2 sits on the stun itself.

The block path (`0x4A01C4`: `sil`, the victim guarding, from `0x49FA92`..`0x49FB02`, and `[rbp+0x28]`) sets the victim's
second lock `+0x10F4` = edi and its stun timer `+0x10E0` = xmm11 at `0x4A01D7`. There xmm11 is the record's
`guard_fix_time` (`[r12+0x38]`, `0x499F4F`) or 0 (`0x499F88`: the victim's own list), r13 the record (`[rsp+0x70]`,
`0x49FAB6`, saved at `0x499D64`; the path reads its action name itself at `0x4A024A`) and r14 the victim (`0x499CA7`) --
the only definitions of the three that reach it, on every path of the function (a hit's stun is set on its own path,
`0x49F4A5`, from the record's `fix_time` `[r12+0x34]`). After it the path adds xmm11 to `+0x10F0` (`0x4A020C`) and tests
it (`0x4A0274`): they see C2's value, as they would the data's. **C2** (`c2_stun`, from the thunk): when the victim's
rival (`+0x5F0`, alive) is a live Starrk and the record names the action he is in (`+0x1EC`) -- his Gun Signature
(`d1_variant`: one of its four actions, and his clock): `C2_FREE` (75) - his clock; Base's light 3 (`atk_lo03`,
`a_act_is`; his clock `a3_clock`): `C2_L3_FREE` (53) - his clock -- at least `C2_MIN` (1); else the value as it came.
The opponent is free 2 frames after that stun runs out (his log's five readings of 333's beams: the block's frame + the
stun + 2), he 1 frame after his clock reaches 86 (`CancelTiming`): -10 whatever the distance, the laser and his clock's
fraction; light 3: -4. Hits are as they were. The victim's vtable is not read (335 read it; the reception is slot 73 of
the fighters' own vtables). Not looks only: the block's stun. If his reading in the game is off by a constant, `C2_FREE`
or `C2_L3_FREE` is the one number to move. Online: `c2_stun` reads only what both machines share (the victim, his act
and clock, the record) and keeps nothing between frames but its log counts.

Optional (`c2_check`): seven ranges by their bytes -- the block branch before the site (`0x4A01C4`, 19), the code after
it (`0x4A01E7`, 51: through `+0x10F0`'s add of xmm11), the value's two definitions (`0x499F4F`, 7; `0x499F88`, 6), the
record's save and load (`0x499D64`, 9; `0x49FAB6`, 5) and the path's read of its name (`0x4A024A`, 7); when one is not
as expected C2 is off (logged), its site keeps its stock bytes and the rest goes on (then the data's stun: 75 - start
for a Signature laser, -10 when it is blocked as it fires, less negative by each frame of its travel; 32 for light 3).
The owner's game folder has the same bytes there (its exe carries another mod's jump at `0x4A03FA`, in the chip-damage
code, 0x1A9 bytes after the last range). No row of main's ledgers (`CLAIMS.md` at `dfa0cc0e`, `BERG_CLAIMS.md` at
`cc06bcf7`) is within 0x40 bytes of its site or its ranges.

### Each Signature beam half of the one before (C1; x1 since change 046)

The owner (change 027, 2026-10-25 15:01): "Have each beam deal 1000 damage … Any hits that follow after the first deal
50% reduced damage from the last." The data gives each beam's hit 1000 and `damage_guarantee` 0. The game's own combo
scaling does not change between the hits of one move (in the owner's 026 session the four beam hits of one Signature
took 150 each, the data damage), so the halving is C1's: the first beam of a Signature that hits deals what the game
computed for it, each later one half of the one before (1000, 500, 250, 125 … before whatever the game applies on top,
combo scaling and guts included).

Since change 044 (the owner, 2026-10-26 03:09: "make it have 3 separate hitboxes per beam … Change damage to 400 per
hit. Everything else remains the same.") each beam has three hit twins, three separate attacks fired together, each
400. C1 is unchanged and counts every hit, so a beam that lands all three deals 400, 200, 100 and the next beam's
start at 50; `C1_MAX` (the hits kept per Signature) went 48 → 64 for the 60 twins.

Since change 046 (the owner, 2026-10-26 04:46: "Remove the halving per hit.") `C1_RATE` is 1.0: every beam hit
keeps what the game computed for it (400 in the data; each beam's hit laser now hits up to twice). The hook stays:
it still counts the hits of each Signature and logs them (`… 400 x10000/10000 = 400 damage.`).

Where. The damage applier `0x140467B60` is fighter vtable slot 81; every damage a fighter takes goes through it.
`pl022.dll` owns its entry (5 bytes) and `rapidreverse.dll` the slot; both run first and leave rsp and the return
address as the caller left them. C1 sits after the prologue, at `0x467BB9`: seven pushes and `lea rbp,[rsp-0x1310]`
put the applier's entry rsp at `rbp + 0x1348`, and `sub rsp,0x1410` leaves rsp 16-aligned. The thunk replays
`movaps xmm6,xmm2 / mov rax,rdx / mov rsi,rcx`, saves the volatile registers, calls `c1_factor(victim, entry rsp,
damage)`, multiplies xmm6 (the applier's working copy of the damage) and sets xmm2 to it, reloads the rest and returns
to `0x467BC2`.

Which hits. Only a call from the hit reception `0x140499C00` counts: its applier call (`0x49BA0C`, `call r8`) returns to
`0x49BA0F`, the reception keeps its hit info at its `[rsp+0x50]` (`0x499CA2`), i.e. at the applier's entry rsp
`+0x58`, the info's `+0x18` is the hit record (`0x499D64`) and the record's `+0x1EC` names the action that made the
attack (a bullet's record names the action that fired it; `pl022.dll` reads the same three for Byakuya's petal SP2).
Counted when that name is one of the four Signature actions, the attacker (the victim's rival: `+0x5F0`, alive by
`+0x610`'s use count, the applier's own test at `0x467C0F`) is a live Starrk (`OPlayableBase` / `OOnlinePlayable`, id
33) and the damage is above 0 (a blocked beam deals none). Every other call, the kill callback `0x4A0D20` re-applying a
lethal hit included, stays × 1.

Counting. Per attacker (HUD slot `+0xC20`), C1 keeps the action clock of each counted hit of the current Signature. A
hit first drops every kept hit at or after its own clock, then counts the rest: that is its k. D1's mover hook, which
runs every frame, drops every kept hit at or after the clock when a Signature starts or its clock goes back. So a new
Signature starts at full damage again, and a frame the game plays a second time (a rollback re-run) counts its hit
once. A beam still out after the Signature was cancelled (Rapid Reverse) counts after the others.

Online: what C1 reads is game state both machines share (the action, its clock, the hit record), and it decides the
same on both. Unlike D1 it keeps something between frames, the clocks of the counted hits; the two drop rules make a
replayed frame count once, but a rollback that removes a hit (the rival blocked it after all) only reaches C1 when
that frame plays again. Not tested online.

## Build

`./build_pl033rw.sh` (clang 18 + lld-link, no Windows SDK needed; `HDR=` points at `bros_plugin.h`). Since change 010
it compiles with `-funwind-tables` (`-ffreestanding` alone leaves the DLL without unwind information, so the master's
`__try` around plugin init could not unwind through `BrosPluginInit`) and links with `/Brepro` (the same source gives
the same bytes). Or the project toolchain:

    zig cc -target x86_64-windows-gnu -O2 -shared -I../../../Files/Matchmaking pl033rw_plugin.c -o pl033rw.dll

Copy the result to `../Overlay/ReBalanceOfSouls/pl033rw.dll`.

## Log

`patch_ranked.log`, lines starting `PL033RW:`: an `ARMED -- … 53 exe sites` line (20 until change 059, 23 until 065, 25
in 065, 26 in 066, 28 in 067–069, 29 in 070–071, 30 in 072–075, 31 in 076, 32 in 077–078, 33 in 079–080, 35 in 081–094,
36 in 095–107, 38 in 108–129, 40 in 130–138, 42 in 139–160, 45 in 161–182, 46 in 183–184, 48 in 185–219, 49 in
220, 50 in 221–229, 51 in 230–290, 52 in 291–314, 56 in 315–316) and lines describing the rules (K1, W1, D1, C1,
A1, A2, A3, A4 (since 099), R1 (since
111), R4 (since 124), V (since 130), M, U1, then H's registration: `H -- uiId 33 is the Motivation HUD: …`, or why not),
or one line saying why it declined. In a match, D1 adds at most three lines:
`D1 -- first Signature frame seen (…)`, `D1 -- first steered frame: …` and, the first time a frame's motion is not
the clip's alone (a cross-fade the clock did not cover), `D1 -- a frame of … left unsteered …`. C1 logs each counted
beam hit (up to 300 per session): `C1 -- P1's evo_atk_ex04 beam hits P2 at its action frame 25.50: hit 2 of this
Signature, 1000 x5000/10000 = 500 damage.` (the damage the game computed, the factor, the result), and up to 20 lines
for damage taken while Starrk is in a Signature that it does not count, with the reason (`not from the hit reception`,
`its hit record is unreadable`, `its hit record names another action`), the return address and the record.
A1 and A2 log once each in a session: `A1 -- first right-side back step: step_b2 …` and `A2 -- first avoid by
Starrk's back step: step slow times 400/100 and 800/100 (CommonParam's x4).` (CommonParam's 1 and 2, × 4 since 099;
200/100 and 400/100, × 2, before). Since 099 A4 logs up to 100 lines in a session: each held back step's first frame
(`A4 -- P1's back step starts while P2 is still in the move whose hit he dodged: it stays where it is (no backward
travel).`) and each dodge of a hit that is not the rival's current move's (`A4 -- P1's dodge of P2's atk_hi02_1: not
the move P2 is in now (a summon's or an earlier move's hit): his next back steps travel.`, or, inside the move of the
last dodge, `A4 -- P1's dodge of P2's lily_cero: not the move P2 is in (a summon's hit), but he dodged that move's hit
before: its later dodges still stay.`; `?` for a record whose action cannot be read).
Since 108 those two end `... (a summon's or a projectile's hit): his back steps in the next 45 frames stay where they
are.` and `... its later dodges still stay, and his back steps in the next 45 frames stay too.`, and a back step held by
the window starts `A4 -- P1's back step starts within 45 frames of his dodge of a summon's or a projectile's hit: ...`;
a hit whose record's action cannot be read: `A4 -- P1's dodge of P2's hit: its record's action cannot be read -- his
next back steps travel.`
Since 111 R1 logs up to 100 lines in a session: what it found in each of his tadj tables (`R1 -- P1's tadj table: the
six back steps' attack windows found (ComboStart 30..38).`, or how many entries read as a back step's), each window it
moves (`R1 -- P1's back step dodged on its frame 3: his attacks open on its frames 24..32 (the data's 30..38).`) and
puts back (`R1 -- P1's back step that dodged is over: the back steps' attack window is 30..38 again.`), and each dodge
that leaves it (`... too late to move its attack window: it stays 30..38.`, `... but its clock cannot be read: ...`).
A3 logs up to 200 lines in a session: each dodge (`A3 -- P1 dodges P2's evo_atk_hi01 (component 5E5DD914, window
10.00..12.00, hit_count 1, hit_wait 1.00) on its frame 10.00: the step cancel is open; that swing passes
through until 13.50, then this back step's invincibility is over.`), each hit that lands on a back step
that has dodged (`A3 -- P2's evo_atk_hi01 on its frame 16.00: P1's back step has dodged, its invincibility is
over -- this one lands.`), and the end of each back step that dodged (`A3 -- P1's back step that dodged gives way
to his next action (P2 on its frame 12.25): the step cancel it opened is closed.`, or `... was already closed.`
when the back step ran past its own window).
Since 124 a summon's or a projectile's dodge line names R4's pass-through instead of the end on the rival's clock (`A3
-- P1 dodges P2's summon's minion00_atk01 (...) on the summon's frame 11.00: ...; R4: that swing passes through while
it touches him, until the summon's 15.50, ...` and `A3 -- P1 dodges P2's projectile, atk_hi02_1 (...), on P2's frame
30.00: ...; R4: it passes through while it touches him, for 4.00 of P2's frames at most, ...`).
Since 068 the first six hits in a session that the stock check would have covered on a back step that dodged each
write an `A3 diag -- the back step that dodged (type 3, a back step), his frame 9.00: the stock check covered a hit
(flags 00000001); masks …, bases …; list 0 (3) …; list 1 (3) …; list 2 (0) …; answered: not covered.` line.
Since 070 M logs up to 300 lines in a session: each dodge (`M -- P1 dodges the 1st hit of P2's evo_atk_hi01: guard
2400 -> 1200 (half), Motivation 0 -> 25.`; later hits of the same attack: `(no cost after the first)`; outside Base:
`(no Motivation outside Base)`), each perfect side step (`M -- P1's side step avoids an attack (a perfect side step):
Motivation 25 -> 40.`), each perfect hoho (`M -- P1's perfect hoho: Motivation 40 -> 65.`), each counter (`M -- P1's
counter lands on P2: Motivation 65 -> 100; P2's fighting spirit (bar 0) 3.00 -> 2.55 of 3.00, no longer ready to
Awaken.`; in hundredths since 071) and the reset outside Base (`M -- P1 is out of Base (form 1): Motivation 60 -> 0.`).
Since 071 each counter's start: `M -- P1's counter catches an attack with P2 4.37 m away: he sonidos to 1.5 m in front
of them and kicks.` (or `... 1.80 m away: the kick reaches from here.`); once per counter since 072.
Since 072 H logs up to 120 lines in a session (with U1's): each controller it builds (`H -- the Motivation HUD is
built on screen side 0: gauge and line bound, icon bound.`), Motivation reaching 100 and leaving it (`H -- screen side
0: Motivation 100, full: the bar glows and the icon pulses.`, `... Motivation 75, the glow ends.`), leaving Base and
coming back (`H -- screen side 0: out of Base, the Motivation HUD leaves (form 1).`, `... Base again, the Motivation
HUD comes back (form 0).`), and once each: a dead icon node dropped, the lane-timer's SetRate ignored. U1 logs once,
the first time the game calls the wolf-icon setter on a controller that is not the wolf row (`U1 -- the wolf-icon
setter was called on a controller that is not the wolf row (wolves 0): skipped, as every later call.`).
Since 073 S logs up to 300 lines in a session: each Signature's start (`S -- P1's Signature at Motivation 63: the Cero
(2000 + 20 x 63 = 3260); Motivation 63 -> 0.`; `... at Motivation 0: the Taunt (300 frames; +50 if it plays out).`;
`... at Motivation 100: the Cero Without Warning (5000; +5% fighting spirit on its first hit); Motivation 100 -> 0.`),
each Taunt that plays out (`S -- P1's Taunt plays out (its frame 296.00): Motivation 0 -> 50.`), each cero hit (`S --
P1's Cero hits P2: 2000 x16300/10000 = 3260 damage (Motivation spent: 63).`) and the Cero Without Warning's fighting
spirit (`S -- P1's Cero Without Warning hits P2: 5000 damage; P1's fighting spirit (bar 0) 1.20 -> 1.35 of 3.00
(+5%).`). The armed lines gain the W1 values and one `S -- Base's Signature by Motivation: ...` line.
Since 074 the Taunt's start line says 600 frames and the Cero Without Warning's 3000 (its +50 at `its frame 596.00`); H
logs Motivation's band when it changes in Base (`H -- screen side 0: Motivation 37: the bar and the emblem lime
green.`, `... Motivation 100: the bar and the emblem dark blue (full: the bar glows and the emblem pulses).`; these
replace 072's full / glow-end lines) and, once per side, `H -- screen side 0: the emblem's 17 objects are tinted by
Motivation's band.`; the armed H line names the four colours.
Since 095 N logs up to 200 lines in a session: the first 12 summons of Lilynette or a wolf made as they should be (the
heartbeats summon often), `N -- P1's his left wolf gets the game's summon hurtbox (hips, 0.80 m).` (Lilynette's `(ido,
1.00 m, 1 m up)`), then only the odd ones: `... -- but its owner field is not the summon: it cannot be struck (the slot
71 says no).` when the receiver's owner is not the summon, or `N -- P1's his left wolf gets no hurtbox (the use-manager
is not up): it cannot be struck.` (`no use-manager`, `no model`, `the receiver was not made`, `the receiver's pointer is
not it`); K logs each hit on a wolf (since 096 with the hit's hit stop: `K -- P1's left wolf is struck (wolf_a1; the
hit's hit stop: 8.00 frames at 0.05, on it and its attacker): it vanishes where it stands at its next update.` -- or
`the hit has no hit stop`, `the hit's hit stop, its values odd` --; `... takes a hit with no damage (wolf_k_idle):
nothing happens.`, `... takes a hit while it cannot be struck (wolf_k_in): nothing happens.`), each vanish (`K -- P1's
left wolf vanishes (struck in wolf_a1): wolf_k_gone, back at his side in about a second.`, after its dropped command's
line), a command pressed while it is gone (`K -- P1's waiting light is dropped: the left wolf has vanished (struck)
(wolf_k_gone).`), each return (`K -- P1's left wolf re-forms at his side (wolf_k_up), on wolf_k_gone's 60.00.`), a
vanished wolf leaving Wolf Form (`K -- P1's vanished left wolf leaves (wolf_off): no wolves left (Sword Form).`) and a
Signature it cannot take (`... cannot explode (it has vanished (struck)).`); the armed lines gain one `N -- 095: ...`
line and, since 096, one `K -- 096: ...` line (its own: the host cuts a line at 511 characters, which N's 095 line and
K's first line pass).
Since 076 L logs up to 300 lines in a session: each summon (`L -- P1 calls Lilynette (the Taunt): she is out for 512
frames; the Taunt and the Lilynette Cero wait for her.`), each hit on her (`L -- P1's Lilynette is hit (lily_taunt):
Motivation 0 -> 10; she is knocked away (minion01\lily_blown).`; outside Base `... no Motivation outside Base; ...`;
a second hit before her action changed `... is hit again: knocked away (her +10 was given).`; `... takes a hit with no
damage: nothing happens.` / `... while knocked away ...`) and her leaving (`L -- P1's Lilynette is gone (after the
Taunt): the Taunt and the Lilynette Cero are open again.`, or `(knocked away)` / `(after her cero)`). The armed lines
gain W1's `25 / 26 also need Lilynette gone (lane +0x1A54)` and one `L -- Lilynette (Starrk's minion01, ...)` line; when
OMinionBase's vtable or the functions L calls are not the expected ones it refuses (`L -- OMinionBase's vtable
(0x145F630) or its hit reception / action call are not the expected ones (game updated?) -- NOTHING written`).
Since 077 the armed lines name the new lanes (W1's `(lane +0x1A34)`, S's `Lane +0x1A28.`, L's `(lane +0x1A34)`), the
general line says `entering form 1 or 2 runs the form-0 entry (install off; form 2 then starts the wolf stock, W)`, and
one `W -- the wolf stock in Reawakening (form 2): ...` line follows L's; when W's vtables or the functions it calls are
not the expected ones it refuses (`W -- Starrk's form-2 per-frame slot (vtable 0x1465260), the form-0 entry or
ApplyWolfDelta are not the expected ones (game updated?) -- NOTHING written`). W logs up to 300 lines in a session:
entering Reawakening (since 248 `W -- P1 enters Reawakening: 4 wolves (Wolf Form; at most 6); after a 3 s wait one
burns every 5 s.`), its first frame's dt
(`W -- P1's first frame in Reawakening: dt 1.00 (300 frames of 1.00 burn a wolf).`), each burn (`W -- P1's burning wolf
is spent (5 s; 300 frames): wolves 6 -> 5.`; the frames are the per-frame calls since that wolf began burning, more
when a slow or a cutscene held it; `...: wolves 1 -> 0; Sword Form.`) and each move (`W -- P1's Wolf Signature (right
wolf): -1 -- wolves 5 -> 4; the next wolf starts a fresh 5 s.`, `W -- P1's Wolf SP1: -2 -- wolves 1 -> 0; Sword
Form.`, `W -- P1's SP2: +3 wolves -- wolves 0 -> 3; Wolf Form again.` or `... (the stock is full).`, `W -- P1's Sword
Form Signature: a Konpaku for +4 wolves -- wolves 0 -> 4, Konpaku 3 -> 2; Wolf Form again.`). The first change in a
session also brings U1's line (the game's wolf HUD call reaching the Motivation HUD: skipped).
Since 078 the armed H lines add `H -- and the wolf stock (lane +0x1A38) with the vanilla wolf icons in Reawakening
(form 2): ...` (or `H -- the installed screens do not carry the wolf row: no wolf icons (072's screens).`), and H logs
up to 240 lines in a session about the row: each one built (`H -- screen side 0: the wolf row is built: its root moved
to the layout's root (the stock row's place), 6 of 6 icons found, hidden until Reawakening.`, or why not: `... the wolf
row's root is not on this screen: no wolf icons.`, `... not a node whose joint can be set: no wolf icons.`), the first
count after a build (`H -- screen side 0: the wolf icons start at 0 (form 0).`) and each change (`H -- screen side 0:
the wolf icons 6 -> 5 (form 2, stock 5.00).`; `(form -1, ...)` when the fighter's handle is gone). U1's line ends
`(H shows the wolf icons from the stock itself)`.
Since 144 the armed H lines add, after the wolf row's, `H -- 144: the burning wolf's icon (the last shown: the wolf the
stock loses when its 5 s run out, lane +0x1A50) burns away from the top as they run -- the icon model's 12 strips gone
above the line, a flickering blue glow along it --, through the icons' per-object colours every frame; the others whole;
an icon going out as it was.`, and once a screen the row's first frame says what it found: `H -- screen side 0: the wolf
icon's model has the burn's 12 strips, 12 glows and its glitch (30 objects): the burning wolf's icon burns away from the
top.`, or `H -- screen side 0: the wolf icon's model has no icon_c00 of its own (7 objects): no burn on this screen (the
data is not change 144's).` (the first name not found, or found where another is or past the table).
Since 079 W1's armed line ends `29 = Base's SP1: Lilynette gone, then the SP gauge as for 20 (0x507097).` and L's names
SP1 and the hold (`L -- Lilynette (Starrk's minion01, the Taunt's, the Lilynette Cero's and Base SP1's): one at a time
(lane +0x1A34), held while she is on stage (L2: ...)`); L's calls and leavings name SP1 (`L -- P1 calls Lilynette
(SP1): she is out for 718 frames; the Taunt, the Lilynette Cero and SP1 wait for her.` -- since 080 `L -- P1 calls
Lilynette (SP1): the Taunt, the Lilynette Cero and SP1 wait while his SP1 lasts and while she is on stage.` --, `L --
P1's Lilynette is gone
(after SP1): the Taunt, the Lilynette Cero and SP1 are open again.`; the Taunt's and the Lilynette Cero's lines end the
same way), and L adds: a hold, once a summon (`L -- P1's Lilynette (lily_sp1) is still on stage at her frame 674.20:
the lock holds until she leaves.`), her SP1 cero (`L -- P1's Lilynette fires her SP1 cero (her frame 536.00):
Motivation 40 -> 65.`, or `... no Motivation outside Base.`; since 292 in every form `L -- P1's Lilynette fires her
SP1 cero (her frame 536.00): no Motivation (change 292).`), and a start with the countdown running (`L -- P1's SP1
starts with a Lilynette still out (299 frames left): no new call.`). New refusals: `L -- OMinionBase's vtable
(0x145F630) or its hit reception / per-frame update / action call are not the expected ones (game updated?) -- NOTHING
written`, `W1 -- Starrk's unique_combo handler's answer to 20 (0x507097) is not the expected one (game updated?) --
NOTHING written`, and the site line for `L2 OMinionBase vtable +0x128 ...` when the slot does not hold `0x43CA00`.
Since 081 the armed lines add `J -- Starrk's left wolf (minion02): its hit / guarded hit in his wolf move (light 1 / 2 /
3, the dash light) is his for his combo (J1 / J2: ...); one wolf through the light chain, the dash light's run bites
within 1.7 m (J3, in L2's per-frame update).` after L's, and J logs up to 300 lines in a session: each wolf hit (`J --
P1's wolf (wolf_p1) hits: it counts for his rev_atk_lo01w (his follow-ups open as after his own).`, `... is guarded:
...`, or `J -- P1's wolf (wolf_p1) hits while he is in rev_atk_lo02w: not his move's, not counted for his combo.`), light
2's / 3's own summon (`J -- P1's rev_atk_lo02w: rev_atk_lo01w's wolf goes on, this summon leaves.`, `J -- P1's
rev_atk_lo02w with no rev_atk_lo01w before it: its wolf appears (wolf_p2b).`), the chain (`J -- P1's light 2: light
1's wolf dashes again (wolf_p2; his frame 1.00).`, `J -- P1's light 3: light 2's wolf leaps (wolf_p3; his frame
1.00).`), the leavings (`J -- P1's light 2 after the dash light: the dash light's wolf leaves (wolf_bite).`, `J -- P1's
older wolf (wolf_p3, its frame 12.00) leaves: he is in rev_atk_lo01w (his frame 1.00).`) and the bite (`J -- P1's dash
light: the wolf bites on its frame 14.00, 1.62 m from the opponent.`, or `... (no opponent to measure).`). New
refusals: `J -- the owner's on-hit (0x4B0430) / on-guard (0x4B0750) or GetWorldPos (0x8B5B80) are not the expected ones
(game updated?) -- NOTHING written, Starrk stays vanilla.`, and the site lines for `J1 a minion's hit ...` / `J2 a
minion's guarded hit ...` when either call is not the stock one.
Since 082 the lines are 081's; on light 2's / 3's first frame the chain's line (`J -- P1's light 2: light 1's wolf
dashes again (wolf_p2; his frame 0.00).`) replaces 081's `J -- P1's older wolf (wolf_p1, its frame 13.00) leaves: he is
in rev_atk_lo01w (his frame 0.00).`, the review's tell.
Since 084 J logs up to 1000 lines (300 before: the owner's 082 and 083 sessions ran out), and K up to 600:
each wolf's appearance (`K -- P1's left wolf appears at his side (wolf_k_up).`), the left wolf giving way (`K -- P1's
left wolf gives way to his rev_atk_lo01w's wolf (his frame 6.00).`, or `... gives way to his attack's wolf (he is out
of the move).`), an attack's wolf staying (`K -- P1's left wolf stays where light 1 left it (wolf_k_wait).`, `...
re-forms at his side after light 3 (wolf_k_up).`, `... drops beside the opponent after the bite (wolf_k_drop).`),
running back (`K -- P1's left wolf runs back to his side (2.84 m).`), a far one re-forming (`K -- P1's left wolf
re-forms at his side (9.12 m away).`), once a session the first run with the minion update's dt and his yaw (`K -- P1's
right wolf runs to its place (1.31 m; the minion update's dt 1.00, his yaw -1.57 rad; K moves it 0.30 m an update).`)
and leaving (`K -- P1's right wolf leaves: no wolves left (Sword Form).`). The armed lines gain one `K -- Starrk's two
wolves stay out in Wolf Form ...` line; a new refusal: `K -- GetWorldRot (0x8B5D00) or OMinionBase's SetWorldPosition /
SetWorldRotation (0x8B4450 / 0x8B45B0, its vtable +0x28 / +0x30) are not the expected ones (game updated?) -- NOTHING
written, Starrk stays vanilla.`
Since 085 K logs up to 1000 lines: the left wolf making a move (`K -- P1's left wolf makes his rev_atk_lo01w from
where it is (wolf_a1; 3.12 m from the opponent; his frame 1.00).`), landing (`K -- P1's left wolf lands after light 1
and stays with the opponent (wolf_t1).`, `... after the bite ... (wolf_tb).`), a move bringing it when none was out
(`K -- P1's wolf move brings his left wolf (none was out): it appears at his side (wolf_k_up) and makes the move.`),
leaving after an attack (`K -- P1's left wolf leaves after light 2: no wolves left.`); 084's giving-way, waiting,
running-back and dt lines are gone. The dash light's bite is still logged as `J -- P1's dash light: the wolf bites ...`.
Since 086 K logs up to 4000 lines: the left wolf taking a command (`K -- P1's left wolf: light 2 (the chain)
(wolf_a2), 1.85 m from the opponent.`, `... light 4, the dive from light 3's hover (wolf_a4) ...`, `... light 1 from the
bite (wolf_a1b) ...`, `... the dash light, its run at the opponent (wolf_ar), 7.10 m from the opponent.`), a command
waiting (`K -- P1's rev_atk_lo01w: the left wolf takes it after its wolf_a1.`), landing (`K -- P1's left wolf lands
after light 1: it connected, it stays with the opponent (wolf_t1).` / `... it missed, it goes back to his side ...`), the
dash light's bite (`K -- P1's dash light: the bite connects; the left wolf stays with the opponent.` / `... the bite
misses; the left wolf runs off (wolf_aw).`, `K -- P1's dash light: the run has not reached the opponent by its frame
45.00 (16.20 m away): the left wolf runs off (wolf_aw).`) and the re-forming (`K -- P1's left wolf re-forms at his side
after its run off (wolf_k_up).`); 085's `makes his ... from where it is` line is gone.
Since 087 K also logs the commands it drops (`K -- P1's waiting light is dropped: the left wolf recovers from its
attack (wolf_t4).`, `K -- P1's waiting dash light is dropped: the string ends with this attack (light 4).`, `... the
dash light whiffed (its run off is its recovery) (wolf_aw).`, `K -- P1's rev_atk_da01w is dropped: the left wolf is in
its wolf_a2 (a dash light only once it has recovered).`), a command waiting during an attack reads `K -- P1's
rev_atk_lo01w: waits for the left wolf's wolf_a1 (the chain's next, else dropped at its end).`, and light 1 out of the
bite's landing `K -- P1's left wolf: light 1 (the chain, after the bite) (wolf_a1), 1.20 m from the opponent.`
Since 088 the right wolf's lines read as the left one's: `K -- P1's right wolf: the heavy's spin (wolf_h), 3.90 m from
the opponent.`, `... the SFA, its run at the opponent (wolf_ar) ...`, `... the heavy's spin (the chain, after the SFA's
bites) ...`, `K -- P1's SFA: the right wolf bites on its frame 9.00, 1.62 m from the opponent.`, `K -- P1's SFA: the
first bite connects; the right wolf stays with the opponent and bites again (wolf_bite2).` / `... misses; the right
wolf runs off (wolf_aw).`, `K -- P1's right wolf lands after the heavy's spin: it connected, it stays with the opponent
(wolf_th).`, `K -- P1's right wolf lands after the SFA's bites and stays with the opponent (wolf_tb); the heavy goes on
from its landing.`, `K -- P1's right wolf re-forms at his side after its run off (wolf_k_up).`, the drops (`K -- P1's
rev_atk_hi03w is dropped: the right wolf is in its wolf_h (an SFA only once it has recovered).`, `K -- P1's waiting
heavy is dropped: the right wolf recovers from its attack (wolf_k_idle).`) and a heavy waiting in the SFA (`K -- P1's
rev_atk_hi01w: waits for the right wolf's wolf_bite2 (the heavy from the bites' landing, else dropped).`); its hits
`J -- P1's right wolf (wolf_bite) hits: it counts for his rev_atk_hi03w (his follow-ups open as after his own).`; a new
light string held for it `K -- P1's waiting light is dropped: the right wolf attacks or recovers (a new string once both
wolves have recovered) (wolf_k_idle).`; a spin that hit from afar `K -- P1's right wolf lands after the heavy's spin: it
connected, but its wheel was not on them (2.60 m from them now): it goes back to his side (wolf_th).`
Since 089 no line holds a light string for the right wolf any more; the session's start says `K -- 089: the two wolves'
strings apart again (each wolf's own recovery only); the wolves follow the height -- with the opponent theirs, else
his, in an attack the opponent's; theirs only within 8 m of his, else a wolf keeps its own -- up and down 0.30 m a
frame; the left wolf's lights play at 0.85 (the data) on their own clock, the chain's window after a light's landing 36
frames of the idle (12 before), 12 of a run or backing walk from there; a wolf holding for it follows the opponent when
they move away or are 2 m off.`
Since 090 W1's line adds `30 / 31 = the Wolf Form Signature's left / right wolf armed (his last wolf command) and able,
32 / 33 = able (its chain), the wolf live, then the stock as for 5 (0x50704A).`, the session's start says `K -- 090: the
Wolf Form Signature explodes the wolf his last wolf command was for (...)`, and K logs each explosion (`K -- P1's
Signature (rev_atk_ex01_l): his left wolf explodes (wolf_x), 3.00 m from the opponent.`; mid-attack `(wolf_xr: from
its body)`), its re-forming (`K -- P1's
left wolf re-forms at his side after its explosion (wolf_k_up).`), the commands it drops (`K -- P1's waiting light is
dropped: the left wolf explodes (the Signature) (wolf_x).`, `... the left wolf exploded (wolf_x).`, `K -- P1's
rev_atk_hi01w is dropped: the right wolf is in its wolf_x (it explodes (the Signature)).`) and a Signature that finds
its wolf unable (`K -- P1's Signature: his left wolf cannot explode (it is exploding already).` / `(its action could
not be played).`); J counts the blast (`J -- P1's wolf (wolf_x) hits: it counts for his rev_atk_ex01_l (his follow-ups
open as after his own).`). W1 declines with `W1 -- Starrk's unique_combo handler's answer to 20 (0x507097) or to 5
(0x50704A) is not the expected one (game updated?) -- NOTHING written, Starrk stays vanilla.`
Since 094 the session's start says `K -- 094: his Wolf Form SP1 (rev_sp_atk01_1) sends both wolves at once from his
sides ...` (in 092's place; 090's line ends with 091's rule: one wolf command, one Signature), and K logs each wolf it
sends (`K -- P1's SP1 (his frame 0.00): his left wolf runs at the opponent from his side (wolf_sr: from where it
stands), 3.00 m from them.`; away from its point `(wolf_srr: placed beside him)`), each going off (`K -- P1's SP1: his
left wolf goes off on its run's frame 4.00, 1.62 m from the opponent (wolf_sx: the blast that hits).`, on 45 `..., its
run's last frame: wherever it is.`; the other `K -- P1's SP1: his right wolf goes off on its run's frame 4.00, 1.70 m
from the opponent (wolf_sv: no hit), with the other wolf.`) and the commands it drops (`K -- P1's waiting light is
dropped: the left wolf runs (his SP1) (wolf_sr).`) or keeps waiting (`K -- P1's rev_atk_hi01w: waits for the right
wolf's wolf_sv (its SP1: dropped when it re-forms).`); J counts its hit (`J -- P1's wolf (wolf_sx) hits: it counts for
his rev_sp_atk01_1 (his follow-ups open as after his own).`).

Since 126 a wolf not shown yet that leaves out of Wolf Form says so (`K -- P1's left wolf leaves hidden (wolf_off): no
wolves left (Sword Form).`), and an attack ending out of Wolf Form says the wolf lands first (`K -- P1's left wolf lands
after light 1 out of Wolf Form: it leaves from its tail.`, then the leaving line on its next update); 125's take-over
line is gone with it.

Since 127 L3 logs, once a summon each, her dashes from her take-off (`L -- P1's Lilynette homes in with her kick (her
frame 9.00): the opponent 5.42 m away, her own dash 1.72 m to the hit.`; `... with her sword swing ...`), her distance
as each hit begins (`L -- P1's Lilynette's kick hit begins (her frame 26.00): the opponent 1.00 m away, 0.00 m above
her (L3 aims for 1.00).`; `... sword swing hit begins ...`; their height over her since 214), her aims (`L -- P1's
Lilynette aims her SP1 cero at the opponent (her frame 510.00, 45 deg off).`; `... her cero ...`) and her knock-away
(`L -- P1's Lilynette faces the opponent as she is knocked away (lily_blown).`). Since 214 also each cero as it leaves
(`L -- P1's Lilynette's SP1 cero leaves on this update (her frame 535.30): the opponent 6.21 m away, 2 deg off her
aim, 1.35 m above her; their action's type 16.`; `... Lilynette's cero leaves ...`; since 238 `... 0 deg off her aim
(109 before this update's turn), ...`), and a start line after L4's: `L
-- 214: SP1's Lilynette's sword swing takes, from her take-off (her 235), at least an even share of what is missing
over the frames left to her hit (252) and is stretched up to 0.6 m a frame (her kick's 0.26 as it was); a line as each
of her ceros leaves: the opponent's distance, her aim, their height over her, their action's type.`; since 238 after it
`L -- 238: SP1's Lilynette turns fully onto the opponent on the update her cero leaves (her 536; the data's own turn of
hers is off on 510..536, so only L3 turns her while she aims); the line as each of her ceros leaves gives her aim before
that update's turn too.`

Since 128 the session's start says `Q -- 128 / 129: his Wolf Form SP1 (rev_sp_atk01_1) brings two wolves of its own ...`
(in 094's `K -- 094: ...` place; since 129 it says they appear as he points, his frame 24), and Q logs each SP1 wolf as
it appears (`Q -- P1's SP1: its left wolf appears behind him to his left (wolf_s1l), 4.20 m from the opponent.`) and as
it goes off (`Q -- P1's SP1: its left wolf goes off on its run's frame 7.00, 1.62 m from the opponent (wolf_s1lx: the
blast that hits).`, on 45 `..., its run's last frame: wherever it is.`; the other `Q -- P1's SP1: its right wolf goes
off on its run's frame 7.00, 1.70 m from the opponent (wolf_s1rv: no hit), with the other wolf.`), up to 200 lines a
session; J counts its hit (`J -- P1's SP1 wolf (wolf_s1lx) hits: it counts for his rev_sp_atk01_1 (his follow-ups open
as after his own).`) or says it does not (`J -- P1's SP1 wolf (wolf_s1lx) hits while he is in another action: not
counted for his combo.`, when he was hit out of the SP1). K's SP1 lines (094's) are gone.

Since 130 the session's start adds `V -- 130: Starrk's swords (weapon 3, pl033_wep03) only in Sword Form: off while he
has a wolf in Reawakening (Wolf Form) -- ...` after W's line, and V logs up to 200 lines a session: each update it runs
(`V -- P1's swords go (Wolf Form: he has a wolf).`, `V -- P1's swords come back (Sword Form: no wolf left).`, `V -- P1's
swords go again (Wolf Form) after his cutscene.`, `V -- P1's swords go again (Wolf Form): checked once more, the frame
after his cutscene.`) and, once, a fighter whose `+0x4A8` is not the game's (`V -- P1's weapon-visibility update (vtable
+0x4A8) is not the game's 0x4AA970: the swords wait for the game's next update of them.`). New refusals: `V -- the
weapon-visibility evaluation (0x4AA2E0) or update (0x4AA970) is not the expected one (game updated?) -- NOTHING written,
Starrk stays vanilla.`, and the site line for `V1 OPlayableBase vtable +0x4A0 ...` / `V1 OOnlinePlayable vtable +0x4A0
...` when the entry does not hold `0x4AA2E0`.

Since 131 the session's start adds `L -- 131 (L4): SP1's Lilynette's dive after her sword swing (her 252..338) is shrunk
to end 1 m short of the opponent ...` after L's line, and L logs once a summon when her dive is cut (`L -- P1's
Lilynette's dive after her sword swing is cut (her frame 252.00): the opponent 1.02 m away, her clip 3.04 m still to go
(L4 ends it 1.00 m short of them).`) and when she backs off for a cero (`L -- P1's Lilynette backs off for her SP1 cero
(her frame 510.00): the opponent 0.80 m away (L4 wants 1.50 before it fires).`; `... for her cero ...`). V's start line
adds `(131: the Reawakening's too, from S2's entry call)`, and after entering Reawakening (its cutscene or not) V logs
`V -- P1's swords go again (Wolf Form) after his cutscene.` and, a frame later, `V -- P1's swords go again (Wolf Form):
checked once more, the frame after his cutscene.` (130: `V -- P1's swords go (Wolf Form: he has a wolf).` once).

Since 134 V's start line says `on the two frames after a cutscene of his (131: the Reawakening's too, from S2's entry
call; 134: in Sword Form too)`, and a second V line follows it: `V -- 134: his sword moves show the swords in Wolf Form
too -- the hoho follow-up (its last hit too), the Perfect Hoho, Hakugeki, the Kikon's attack (the act his clock runs in,
or his action, starts rev_sp_step_atk, rev_atk_lo03_d01 / _u01, rev_syunpo_out_just / _to_ct, rev_sp_overatk01 or
rev_sp_break01_) --: the update when one starts and when it ends with a wolf left; his cutscenes seen by their act (the
update on the frame one ends); the Reawakening's and the Wolf Kikon's keep the swords off (their tracks).` V's lines (up
to 400 a session) add `V -- P1's swords come out (Wolf Form: a sword move): Hakugeki.`, `V -- P1's swords go again (Wolf
Form: the sword move is over): Hakugeki.` (the hoho follow-up, the Perfect Hoho, the Kikon's attack likewise), and after
a cutscene of his `V -- P1's swords show (Sword Form) after his cutscene.` / `... show (Wolf Form: a sword move) after
his cutscene: the Kikon's attack.` and, a frame later, `V -- P1's swords show (Sword Form): checked once more, the frame
after his cutscene.` (the Wolf Form lines as before).

Since 135 a B line follows V's start lines: `B -- 135: the swords' blue burst -- when V shows or hides them outside his
cutscenes (they come back, go, come out for a sword move, go again after it), the data's rev_sword_burst plays:
P033_Wolf_00's puff on each sword (weapon3_0 / weapon3_1, blade02), through his action event's effect spawn (vtable
+0x308) as its Effect_OneShot handler plays a def.` Each burst logs `B -- P1's swords come back: the blue burst (2).`
(`go`, `come out`, `go again` likewise; up to 200 lines a session) after V's own line. When B cannot play it says why,
once a session each: `B -- P1: his action event is not where the fighter set-up keeps it, or not alive (+0x618's holder:
made, its use count, the pointer at +0x620 / +0x628 / +0x650, CAppActionEvent's, him at +0x500) -- no burst on the
swords.`, `B -- P1's action event's effect spawn (vtable +0x308) is not the game's 0x3A3610 -- no burst on the swords.`,
`B -- rev_sword_burst has no Effect_OneShot in his action table (the data's 3_rev_rev_sword_burst), or the table is not
made -- no burst on the swords.`, `B -- P1's action event's clock is not readable -- no burst this time.`; at start,
when its checks fail: `B -- the action event's effect slot (vtable 0x1459FE8 +0x308), the action lookup (0x434840) or
the effect spawn (0x3A3610) are not the expected ones (game updated?) -- no burst on the swords; the rest goes on.` (and
no B start line).

Since 136 a third V line follows V's 134 line: `V -- 136: through his Wolf SP1 (rev_sp_atk01_1: Camarada's open and
pointing hands) the swords stay off whatever the stock (its -2 may empty it); they come back when it ends.` After a Wolf
SP1 that took his last wolves, `V -- P1's swords come back (Sword Form: no wolf left).` comes when it ends (until 135 on
its first frames); a Wolf SP1 started with no wolf would log `V -- P1's swords go (the Wolf SP1: Camarada's open
hands).` and `B -- P1's swords go: the blue burst (2).`

Since 137 a fourth V line follows V's 136 line: `V -- 137: a sword move is over once its CancelTiming is open (the
status block's +0x6A0): the swords go then, not when its clip ends; his own cutscenes keep the swords (not those where
he takes another's; the Reawakening keeps them off).` `V -- P1's swords go again (Wolf Form: the sword move is over):
Hakugeki.` now comes on the frame its CancelTiming opens (until 136 when its clip ended or he moved), and in a cutscene
of his own with the swords off `V -- P1's swords show (his cutscene keeps them).` (no B line); after it `V -- P1's
swords go again (Wolf Form) after his cutscene.` as before, or into the Perfect Hoho's attack `V -- P1's swords show
(Wolf Form: a sword move) after his cutscene: the Perfect Hoho.`

Since 139 a G line follows V's 137 line (before B's): `G -- 139: his hands open while his swords are off (Wolf Form,
outside his sword moves): his fingers drawn toward one open hand (the Wolf grip opened to 136's parts) after the game's
matrix update of his model (both instance classes' +0x50), over 6 frames as the swords go, 3 as they come; in his Wolf
SP1 but where Camarada points; none in a cutscene (its own hands).` -- absent when G's functions are not as expected,
when instead `G -- the model instance's matrix update (0xA04DB0) or joint setter (0xA054E0, both classes' +0xB8) is not
the expected one (game updated?) -- his hands stay as the clips have them; the rest goes on.` comes before the ARMED
line. The first time in a session a side's hands are fully open: `G -- P1's hands open with his swords off (17 joints a
hand).`; when G cannot draw them, once a reason a session: `G -- P1's hands left as the clip has them: <why>.` (the
composition's: `... the update composed a finger joint otherwise than G does (joint 17, off by 9/1000).`).

Since 140 a T line follows B's: `T -- 140: the twirl -- when his last wolf burns out while he stands in the Sword idle's
loop and could act, the data's rev_ntrl_twirl plays through his own play slot (+0x220): his right sword twirled
(pl033_evo_ntrl_twirl, 97 frames), then the idle's loop; his type stays the idle's.` T's checks are all or nothing: when
they fail, `T -- the action play (0x539490, CAppActManager's vtable +0x240), the fighters' play slot (+0x220) or scene
byte (+0x2E0), the action lookup (0x434840), the input gates (0x421984) or the type setter (0x4A9A42) are not the
expected ones (game updated?) -- NOTHING written, Starrk stays vanilla.` and nothing is armed. Each twirl: `T -- P1's
last wolf burnt out while he stood idle: the twirl (his act rev_ntrl_twirl, serial 812 -> 813, type 0).` (the act must
be the twirl's and the type 0, the idle's); when his last wolf goes and no twirl plays, why: `T -- P1's last wolf went
in rev_walk: no twirl (he was not standing in the idle's loop).` -- or `the game stood still: dt 0`, `his action type or
the type before it was not the idle's`, `he could not act: a stop, the round's start or end`, and once a session `his
play slot or act manager is not the game's` or `his action table has no rev_ntrl_twirl, the data's
3_rev_ntrl_rev_ntrl_twirl, or is not made`. At most 200 T lines a session.

Since 143 a second T line follows it: `T -- 143: also as his Wolf SP1 ends into the idle having taken his last wolves:
on rev_ntrl_in's frames 1..3, the action right after the SP1 (W's lane: the last of the five, its serial one below his),
the data's rev_ntrl_twirl2 (the twirl over the idle's settling-in) plays in rev_ntrl_in's place; the type before it
stays the SP1's, as rev_ntrl_in leaves it, until the loop plays.` When his Wolf SP1 takes his last wolves: `T -- P1's
last wolf went in rev_sp_atk01_1: no twirl (his Wolf SP1 took it: the twirl may come as the SP1 ends into the idle).`,
then, as it ends, `T -- P1's Wolf SP1 took his last wolves: the twirl as it ends into the idle (his act rev_ntrl_twirl2,
serial 902 -> 903, type 0, the type before it ...).` (the type before it the SP1's); when it cannot, once per SP1 end:
`T -- P1's Wolf SP1 took his last wolves and ends into rev_ntrl_in: no twirl yet (his action type was not the idle's).`
-- or a stop, dt 0, and the once-a-session reasons as above (shared with the burn-out's), with `his action table has no
rev_ntrl_twirl2, the data's 3_rev_ntrl_rev_ntrl_twirl2, or is not made` for the second act. K's start line now names the
idle's heartbeats with the others: `... kept from his walk / run / step / idle (142) / wolf-move / Reawakening / SP2 /
Sword Signature summons ...`.

Since 144 a third T line follows them: `T -- 144 (log only): with no wolf, out of a Wolf SP1 (the last of the five he
did), the first 4 frames where the SP1's rule says no are said, with what it looked at.` In a match, for the first 4
such frames of each SP1: `T -- P1 has no wolf, out of his Wolf SP1 (the last of the five; frame 1 of 4 looked at): no
twirl -- his act rev_ntrl_in at 1.00, dt 1.00; W's lane: in one of the five 1, the SP1's serial 900 (+1 = 901); his
serial 901; type 0, the type before it 9.` (`in one of the five 1`: W_IN still set, his action's name still the SP1's;
the twirl wants it 0, his serial the SP1's +1, his act `rev_ntrl_in` at 1..3). At most 40 of these lines a session (T's
own 200 apart).

Since 145 two X lines follow T's: `X -- 145: the Kikon block -- in Reawakening with 2 or more Konpaku, once, an
opponent's Kikon that would take his last Konpaku (the game's finish test) is denied as Yhwach's Almighty denies one:
...` and `X -- 145: then weakened -- Sword Form only: ...`; or, when its checks fail, `X -- the fighters' protect slot
(+0x290, 0x430BA0), mask rebuild (+0x378, 0x4358C0) or action resolver (+0x400, 0x477D30), Heal (0x4AFB70), the stop
setter (0x431303), the act key getter (0x8E1330) or the finish test (0x6C735F) are not the expected ones (game updated?)
-- NOTHING written, Starrk stays vanilla.` In a match (at most 100 X lines a session): `X -- P1's Kikon
(2_evo\ct\evo_ct_sp_break01) would take P2's last Konpaku (its 3, his 3): the Kikon block -- P2 is protected through it
(lists 1 and 0).`, `X -- P1's Kikon cinematic is over (...): P1 cut to neutral, P2 to neutral; Lilynette steps in --
rev_kikon_block (her lily_gone) (serial 21 -> 22, his type 0); protected 60 moving frames more.`, `X -- P2's Lilynette
is gone: Konpaku 3 -> 1, health 1200 -> 9000 (its maximum 9000), wolves 3 -> 0; Sword Form from now on ...`, `X -- P2's
protection ends (60 moving frames after the cut; his act rev_ntrl_loop).`; once a Kikon, `... no block -- it needs 2 or
more.`, `... no block -- Lilynette is gone (the block is spent).` or `... on P2 would take 2 of his 3 Konpaku: not his
last, no block.`; `X -- P1's Kikon ended without its cut (...): no block, Lilynette stays; P2's protection ends.` or `X
-- P2's rival is gone while the Kikon block was armed: ...`; and W's `W -- P2's SP2: no wolves -- Lilynette is gone (the
Kikon block): he stays in Sword Form.`

Since 146 a P line follows X's: `P -- 146: his weakened banner -- pl033_pic2 (the Soul Resurreccion loading art, the
owner's pick) is kept out of his side's banner block until the Kikon block, so Reawakening keeps his banner as in
vanilla; as Lilynette is gone it is put back and shown (0x1ED8F0, state 2).`; or, when its checks fail, `P --
ActionUICtrl's banner calls (0x1ED8F0, 0x1E98E2, 0x1F83D5, 0x47181A) are not the expected ones (game updated?) -- his
weakened banner is off: pl033_pic2 shows in Reawakening as the game shows a pic2; the rest goes on.` In a match (at most
40 P lines a session): `P -- P1's weakened banner (pl033_pic2) is loaded and kept back until the Kikon block.` each time
it is taken out (as the battle starts, and after a new fetch or a swap puts one back), and as Lilynette is gone `P --
P1's banner: the weakened one (pl033_pic2).`; or `P -- P1's weakened banner (pl033_pic2) was not loaded in this battle:
his banner stays.`, `P -- P1's banner block shows another fighter (7): his banner stays.`, `P -- P1's banner block is
not in use: pl033_pic2 is back in it, not shown.`, `P -- P1's banner block is not there (ActionUICtrl not in use): his
banner stays.` or `P -- P1's banner block is not there (side 2): his banner stays.`

Since 147 Q's start line says `Q -- 128 / 129 / 147: his Wolf Form SP1 (rev_sp_atk01_1) sends every wolf he has at its
start (1..6, minion04: ...) ...`, W's start line is now two lines (the second: `W -- 147: the Wolf SP1 sends every wolf
he has -- the count at its start in lane +0x1A3C ...`), and V's 136 line says `(147: it sends every wolf as he points)`
for `(its -2 may empty it)`. W's SP1 lines are two: at its start `W -- P1's Wolf SP1 with 6 wolves: it sends 6 (its hit
8000); they go as he points (his frame 24).` (`with 1 wolf`; `with 0 wolves: it sends 1` after a burn on its input's
frame) and as he points `W -- P1's Wolf SP1 sends his wolves as he points (his frame 24.00): wolves 6 -> 0; Sword Form.`
(or `... at once (his act's clock unreadable): ...`; `wolves 6 -> 6 (the stock put back at once: Training's unlimited
wolves?).` when an option refills it); 077..146's `W -- P1's Wolf SP1: -2 -- ...` is gone. Q's lines name the count: `Q
-- P1's SP1: a left wolf appears to his left (wolf_s1l; 6 sent), 2.84 m from the opponent, 1.82 m from him.`, the first
to go off `Q -- P1's SP1: its left wolf goes off on its run's frame 4.00, 1.62 m from the opponent (wolf_s1lx6: the
blast that hits -- 6 wolves sent, 8000).` (`1 wolf sent, 3000`), the others `... (wolf_s1rv: no hit), with the first.`
or, on 45 far from the opponent, `... (no hit), its run's last frame: wherever it is.`; up to 600 lines a session. J's
lines name the level's act (`J -- P1's SP1 wolf (wolf_s1lx6) hits: ...`).

Since 148 a start line more: `Q -- 148: the blast that hits swings round the opponent onto the line from them to him and
is held 1.2 m short of them, ...`. Each Wolf SP1 adds a line as its blast that hits reaches its hit: `Q -- P1's SP1: its
blast that hits reaches its hit (its frame 10) 1.20 m from the opponent before the frame's own step, 0 deg off the line
from them to him (held short: it would have gone on).` -- `(held short ...)` says the engine moves the wolf by its
pounce (it came closer than 1.2 m); without it the wolf stayed farther away by itself; `(more than 2 m from them: not
moved)`, `(not placed: where it is)`, or `with no opponent to measure: left as it is.`

Since 149 a start line more: `W -- 149: the burn waits 3 s (lane +0x1A50 from -180) ...`; the entering line says `6
wolves (Wolf Form); after a 3 s wait one burns every 5 s.`, SP2's and the Sword Form Signature's `...; the burn waits 3
s.` when they bring wolves, and a line says when the wait is over: `W -- P1's wolves start burning (the 3 s wait is
over): 6 left, one every 5 s.`

Since 150 a P start line more: `P -- 150: his banners in the slots his forms show -- Gun Form's his pic0 (the gun art),
Reawakening's his pic1 (the sword art) until the Kikon block, his pic2 (the weakened one) after it; ...`. In a match,
once a battle: `P -- P1's banners (this battle's): pic0 and pic1 and pic2 -- Gun Form shows pic0 (the gun art),
Reawakening pic1 (the sword art) until the Kikon block, pic2 (the weakened one) after it.` (`pic0 and pic1, no pic2
(pl033_pic2 not loaded) -- ... after the Kikon block too.` when pic2 was not fetched) instead of 146's `is loaded and
kept back`; at the block `P -- P1's banner: the weakened one (pl033_pic2).` as before, and `... is not in use:
pl033_pic2 is in it, not shown.` for 146's `is back in it`.

Since 185 a P start line more, after 150's: `P -- 185: Base's banner the secret story's (pl043_pic0) -- requested after
his pl033_pic0 in the banner preload (0x1F81C1's call) and fetched after the HUD's UI load (0x6A5181's call: ...); ...`;
or, instead, `P -- 185: the banner preload's request (0x1F81C1) or the fetch around the HUD's UI load (0x6A5181) is not
as expected (game updated, or another plugin's hook? the first that differs: 0x...) -- Base keeps his pic0 (the gun
art); his other banners and the rest go on.` In a match, as the banners load: `P -- the secret story's banner
(pl043_pic0) requested for Starrk's Base.` (or why not: `is not in the game's registry`, `was not taken by the loader`,
`no registry checker`, `the game requests it already (a side's character is pl043)`); as the HUD is set up, a line a
Starrk side: `P -- P1's banners (this battle's): Base the secret story's (pl043_pic0), Gun Form his pic0 (the gun art),
Reawakening his pic1 (the sword art) until the Kikon block, his pic2 (the weakened one) after it.` (`Base his pic0 (the
gun art; pl043_pic0 not loaded)` when it was not; `..., after the Kikon block too (pl033_pic2 not loaded)`; `P -- P1's
banners (pl033_pic0 / pic1) were not fetched in this battle: ...`), instead of 150's tick line; or `P -- P1's slots hold
another fighter's banners (a tag partner in front?): left; his three kept for when they come in.`; then, when his three
are in the slots in the game's order (185's checks off, or a tag partner's), `P -- P1's banners kept from the slots (the
game's order): Base the secret story's (pl043_pic0), ...` (or `Base his pic0 (the gun art)`). Up to 100 P lines a
session (40 before 185).

Since 153 a Y start line more, after X's two: `Y -- 153: the block's song -- at the Kikon block's cut the music becomes
bgm_pl033_block (Sound\bgm.bnk: the owner's song, looped) through the game's BgmManager (Play 0x838E70), then class 5,
...`; or, instead, why not: `Y -- the game's music manager (getter 0x8388D0, Play 0x838E70, Stop 0x838E3E), its priority
table (0x1416F68) or the awakening paths (0x6BE0A2, 0x6BE178) are not the expected ones (game updated?) -- no block's
song; the rest goes on.` or `Y -- <the game>\Sound\bgm.bnk has no bgm_pl033_block (the rework's music bank with the
block's song is not installed) -- no block's song; the rest goes on.` At each block, before X's cut line: `Y -- P1's
Kikon block: the music is the block's song now (bgm_pl033_block; its class was 2) to the match's end (class 5, as Final
Getsuga Ichigo's theme).` (the class the music had: 0 a stage's, 2 an Awakening's, 3 a Reawakening's), or `... the
game's music manager is not there -- no song.`; up to 20 lines a session. Since 177 a second Y start line, right
after the first: `Y -- 177: when the cut sends him into the block's cinematic, the music fades out for it (the bgm state
None: no music) and the song starts as the cinematic ends.`; at a block into the cinematic `Y -- P1's Kikon block: the
music fades out for the block's cinematic (None; its class was 2, now 5) -- the block's song when the cinematic ends.`
(or `... the game's music manager is not there -- the music stays.`), and the song's line as the cinematic ends.
Since 217 a third Y start line: `Y -- 217: in the block's cinematic the song starts on its frame 337 (his clock in
rev_ct_block): his second "Lilynette" is voiced from 345 in Japanese, and 8 frames are allowed for the music to be
heard; should the cinematic end first, then, as before.`; the line at the cut now ends `-- the block's song from the
cinematic's frame 337 (his second "Lilynette").`; and when the song is asked for in the cinematic, right before the
song's line: `Y -- P1's Kikon block: his clock in the cinematic is 337.00 (the cue: 337) -- the block's song now, for
his second "Lilynette".` (the clock it was asked on; without this line the song's line is the cinematic's end, as
before).
Since 218 these lines read 341 where 217's read 337, and `4 frames are allowed`.
Since 224 the third Y start line is `Y -- 224: in the block's cinematic the song starts on its frame 164 (his clock in
rev_ct_block): it is to be heard from 168, after Lilynette's "Starrk!" as in the owner's reference video (217: on his
second "Lilynette", 345), and 4 frames are allowed for the music to be heard; should the cinematic end first, then, as
before.`; the line at the cut ends `-- the block's song from the cinematic's frame 164 (after her "Starrk!").`; and
the cue's line reads `Y -- P1's Kikon block: his clock in the cinematic is 164.00 (the cue: 164) -- the block's song
now, after her "Starrk!".`

Since 161 an O start line more, after P's: `O -- 161: Lilynette's blue outfit -- with Starrk in his second costume
(cos_01), his minion01's object config is read from Script\ObjectConfig\pl033_minion01_cos01.csv ... by the minion
loader's fopen (0x440D06): in a battle when every Starrk in it wears cos_01 (two in different costumes: both white), in
the menus by their set-up's costume (0x1928EA, 0x194EBB). Looks only.`; or, instead, why not: `O -- the menus' minion
calls (0x1928EA, 0x194EBB), the costume row (+0x2A4), the minion loader's fopen (0x440D06) or the fighter loader's reads
of the battle info (0x6A2E0B) are not the expected ones (game updated?) -- Lilynette keeps her white outfit in his
second costume; the rest goes on.`, `O -- <the game>\Script\ObjectConfig\pl033_minion01_cos01.csv is not installed --
...` (the first of the five files missing) or `O -- <the game>\Fnames\filename.bin does not name her blue model
(sp003_cos00_01's two rows) -- ...`. Each load of his Lilynette in his second costume: `O -- his Lilynette in his second
costume (the battle, P1): Script\ObjectConfig\pl033_minion01_cos01.csv (her body sp003_cos00_01, the blue outfit) in
place of Script\ObjectConfig\pl033_minion01.csv.` (`the battle, P2`, `the battle, P1 and P2` or `a menu's model`), or `O
-- Script\ObjectConfig\pl033_minion01_cos01.csv did not open: his Lilynette keeps her white outfit (...).`; a battle
with a Starrk on each side in different costumes: `O -- the battle's two Starrks wear different costumes: both
Lilynettes keep the stock outfit, her model is loaded once for both (...).`; a menu's blue load of another path: `O -- a
menu's load of his Lilynette in his second costume opened ..., not ...: left as it is.`; up to 24 lines a session.

Since 183 an O start line more, after 161's: `O -- 183: each Starrk's Lilynette in his own outfit -- every summon of
her (the battle's minion maker's object build, 0x6AE6E4) reads her Starrk's csv: blue when the battle info gives his
slot costume row 1; with two Starrks in different costumes the battle loads both her bodies
(Script\ObjectConfig\pl033_minion01_both.csv). Looks only.`; or, instead, `O -- 183: the battle's minion maker
(0x6AE6E4) or the summon request it reads (0x6AE0DD) is not as expected (...) -- two Starrks in different costumes keep
both Lilynettes white; the rest goes on.` or `O -- 183: <the game>\Script\ObjectConfig\pl033_minion01_both.csv is not
installed -- ...`. Each summon of his Lilynette: `O -- P1's Lilynette (his costume row 1): her blue outfit.` (`white`
in another row; `O -- a Lilynette whose Starrk is not read (the request ...): the battle's, her white outfit.` when the
summoner is not read), up to 24 lines a session; with a blue one, O3's `... (a summon): ...pl033_minion01_cos01.csv
...`; a match with two Starrks in different costumes: `O -- the battle's two Starrks wear different costumes:
Script\ObjectConfig\pl033_minion01_both.csv (both her bodies) in place of Script\ObjectConfig\pl033_minion01.csv;
each Lilynette is built in her own Starrk's outfit.` (up to 4 lines a session: the load and the checks before summons)
in place of 161's `both Lilynettes keep the stock outfit` line.

Since 162 an X start line more, after X's two (before Y's): `X -- 162: the block's cinematic -- at the cut he is sent
into rev_ct_block when the game plays its demo (0x467AC0, as the Almighty asks it of rev_ct_reset):
Demo\pl033_rev_ct_block, not skippable; else rev_kikon_block (145's).`; or, instead, `X -- 162: 0x467AC0 (does an action
play a demo) is not the expected bytes (game updated?) -- no block cinematic: the cut sends him into rev_kikon_block
(145's), as before.` The cut line names what he was sent into: `X -- P1's Kikon cinematic is over (...): P1 cut to
neutral, P2 to neutral; Lilynette steps in -- the block's cinematic (rev_ct_block, its demo pl033_rev_ct_block) (serial
21 -> 22, his type 0); protected 60 moving frames more.`, or, without it, `Lilynette steps in -- rev_kikon_block (her
lily_gone; no cinematic: ...)`: `his action table has no 3_rev_ct_rev_ct_block`, `the game has no demo for it:
Demo\pl033_rev_ct_block.tdemopkg not loaded (missing, or not in file_exist.htable)` or `0x467AC0 was not the expected
bytes at the start`.

Since 163 O's failure line names the first range that differs: `O -- the menus' minion calls (0x1928EA, 0x194EBB), the
costume row (+0x2A4), the minion loader's fopen (0x440D06) or the fighter loader's reads of the battle info (0x6A2E0B)
are not the expected ones (game updated, or another plugin's hook? the first that differs: 0x4C7CA0) -- Lilynette keeps
her white outfit in his second costume; the rest goes on.` (161's said `(game updated?)`).

Since 164 X's last line says the cinematic was not counted: `X -- P2's protection ends (60 moving frames after the cut,
the block's cinematic not counted; his act rev_ntrl_loop).`

Since 181 a third X start line follows 162's: `X -- 181: as the block takes its cost, his guard break (status 3: the
red pulse on him, his eye patch's chains most) ends through the game's status end (0x475D50), as the Kikon's soul hit --
which the cut skips -- ends it: his defense gauge full again, the red gone.` (or `X -- 181: the status end (0x475D50) is
not the expected bytes (game updated?) -- a guard break he has at the block stays (its own 600 ticks); the rest goes
on.`). The cost's line goes on `... His guard break: ended (0x475D50, as the Kikon's soul hit would have) (status bits
0x8 -> 0x0); action-rim requests: 1.` (or `none`, or `NOT ended (0x475D50 is not the game's)`; -1 requests: the list was
not readable), the protection's end's `... His status bits 0x0; action-rim requests: 0.`, and after either a line each
for the first three requests: `X -- P2's action-rim request 1: id 100, type 4, state 3.`

Since 326 an X start line follows 162's (181's after it): `X -- 326: against Dangai Ichigo the block arms on his Mugetsu
only (sp_break03): his level 1 and 2 Kikons destroy no Konpaku. At a Mugetsu's cut, what the game does for him when the
Almighty takes his Kikon (0x5179E7): back to his first form (Transform 0x471160), his Conclusion count put back (2 at
most), his HUD's count.` (or, with one of its three ranges not the game's, `... (sp_break03); Transform (0x471160), the
game's undo for him (0x5179E7) or his HUD's class are not the expected bytes (game updated?) -- after a Mugetsu's block
he is not put back; the rest goes on.`). In a match, his level 1 or 2 on Starrk: `X -- 326: P1's Kikon
(1_normal\ct\ct_sp_break02) passes the finish test on P2 (its 20, his 3), but it is Dangai Ichigo's level 1 or 2 Kikon,
which destroys no Konpaku: no block -- only his Mugetsu (sp_break03) is blocked.`; after the cut of his Mugetsu: `X --
326, at the cut: P1 is Dangai Ichigo -- as the game does for him when the Almighty takes his Kikon: his form 1 -> 0
(Transform to his first form), his Conclusion count 3.00 -> 2.00 (its second lane 2.00, 2 at most), his HUD's count 1;
his act ntrl_in.` (or `... his HUD's count not written (his side's UI not a count's) ...`).

Since 215 a K start line more, after 096's: `K -- 215: one combo takes two of the right wolf's heavies (its spin's
first hit counts, lane +0x1A20 in form 2): then neither wolf starts a new string -- a light, the dash light, the
heavy, the SFA are dropped; a string that is going goes on -- before his Signature, or the combo's end (the opponent 6
running frames out of a hit reaction). And while he himself is in a hit reaction (his action's type 14 / 16, or dam_*)
his wolves cannot be struck: the attack passes through them.` K says when the strings close (`K -- P1's second heavy
of this combo hits: his wolves start no new string before his Signature (or the combo's end); a string that is going
goes on.`), each command dropped for it (`K -- P1's waiting light is dropped: this combo's two heavies have hit: his
Signature first (wolf_k_idle).`; `... waiting heavy ...`) and when they open (`K -- P1's wolves start new strings
again: his Signature.`; `... the combo is over.`).

Since 216 an E start line: `E -- 216: the Backward Gun SP2 (evo_sp_atk02_b) summons its wall's anchor (his minion04 in
gun_wall: hidden, no hurtbox, the 24 explosions its own bullets); on its first four frames it is put halfway between
him and the opponent, at his height, facing from him to them (L2's update; nothing kept). No stick and forward are the
data's: his own search bullets on the opponent's spot / 4 m beyond it.` (since 331: `... (L2's update; nothing kept).
331: no stick and forward too, on the opponent / 4 m beyond them, at their height; a blue reverse (blk_boost) stops it
(E2: gun_wall_off).`) And one line a Backward SP2, on the anchor's first update in a running frame: `E -- P1's Backward
Gun SP2: its wall is placed halfway to the opponent -- they are 8.94 m apart, 4.47 m from each.` (`could not be
placed` when `k_place` refuses; `no opponent to measure to -- its wall stays where the data put it, in front of him.`
without one). At most 120 E lines a session.

Since 219 a K start line more, after 215's: `K -- 219: his SP2 (rev_sp_atk02) opens his wolves' strings again too, at
its start, as his Signature does: heavy, lights, heavy, SP2, heavy, lights, heavy.` The lines of 215 name both: `...
no new string before his Signature or his SP2 (or the combo's end) ...`, `... this combo's two heavies have hit: his
Signature or his SP2 first (wolf_k_idle).`, and when an SP2 opens them `K -- P1's wolves start new strings again: his
SP2.` Q's start line says `(1000 a wolf since 219, knocking them away)`, W's SP1 line `it sends 6 (its hit 6000)` (`1
(its hit 1000)`) and Q's first blast `6 wolves sent, 6000` (`1 wolf sent, 1000`).

Since 226 a K start line more, after 219's: `K -- 226: while he is in a hit reaction a wolf of his in an attack of its
own (the left wolf's lights, its run and bite; the right wolf's spin, its run and bites) ends it -- it vanishes
(wolf_k_gone) and re-forms at his side, as when struck -- and a command waiting for a wolf is dropped. Its explosion
(his Signature) goes on; so do his wolves while he guards.` In a match: `K -- P1 is being hit: his right wolf's attack
ends (wolf_h) -- it vanishes (wolf_k_gone), back at his side in about a second.` (`... and leaves: no wolves left.`
out of Wolf Form), with `K -- P1's waiting light is dropped: he is being hit: the left wolf's attack ends (wolf_a2).`
before it when a command waited for that wolf, and `K -- P1's waiting heavy is dropped: he is being hit
(wolf_k_idle).` for a command a free wolf does not start.

Since 220 a Z start line, after P's: `Z -- 220: on the SP menu his Wolf Form SP1 reads Camarada -- the SP1 row's
append of its move's name (0x1E4ED0, in the rows' text lambda 0x1E4D70) gets those characters when the row's side
block shows a Starrk in form 2 with a wolf; Sword Form's SP1, the other rows and every other fighter keep the game's
text. Looks only.` -- or, with a check failing, `Z -- the SP menu's text code (the lambda 0x1E4D70, its SP1 row's
append 0x1E4ED0; the first range that differs: 0x...) is not the expected one (game updated, or another plugin's
hook?) -- his Wolf Form SP1 keeps the game's name there; the rest goes on.` In a match, the first 8 times the name is
set: `Z -- P1's SP menu: his Spiritual Pressure Move 1 reads Camarada (Wolf Form, 6 wolves).`

Since 221 an E start line more, after 216's: `E -- 221: his Gun SP2's beams end at its wall -- as each is made (the
laser constructor's call of its set-up, 0x54E515) the length it grows to is its line's to the wall: on the opponent
(no stick), 4 m beyond them (forward), halfway to them (back), half a metre inside it; never longer than the data's 20
m. Its hit reaches as far as the beam and no further.` -- or, with a check failing, `E -- 221: the laser's code (its
constructor 0x54E4DA, its set-up 0x550940; the first range that differs: 0x...) is not the expected one (game updated,
or another plugin's hook?) -- his Gun SP2's beams keep the data's length; the rest goes on.` In a match, one line an
SP2, as its first beam is made: `E -- P1's Gun SP2 (no stick): its beams end at its wall, on the opponent -- they are
8.00 m apart; its first beam is 7.93 m long (the data's 20).` (`forward` / `4 m beyond the opponent`, `back` /
`halfway to the opponent`), or why that beam keeps its length: `... its first beam keeps the data's 20 m -- its wall
is beyond its reach (they are 24.00 m apart).` (`it points away from its wall`, `the two stand on one spot`), `... no
opponent to measure to -- its beams keep the data's 20 m.` At most 60 a session.

Since 222 an O start line more, after 183's: `O -- 222: his wolves in his second costume wear its fur's dark blue --
minion00, minion02, minion03 and minion04 read Script\ObjectConfig\pl033_minionNN_cos01.csv (their model
pl033_wep02_01_00) as his Lilynette reads hers: in a battle when every Starrk in it wears cos_01, in the menus by their
set-up's costume; with two Starrks in different costumes the battle loads both models (pl033_minionNN_both.csv) and
each summon reads its own Starrk's. Looks only.` (with O4 off: `...; two Starrks in different costumes: every wolf the
stock coat. Looks only.`) -- or, instead, `O -- 222: <the game>\00HIGH\Model\chara\pl033_wep02_01_00.tmd2 is not
installed -- his wolves keep the stock coat in his second costume; the rest goes on.` (the first file missing) or `O --
222: <the game>\Fnames\filename.bin does not name the wolves' dark-blue model (pl033_wep02_01_00's two rows) -- ...`.
In a match: `O -- his wolves in his second costume (the battle, P1): Script\ObjectConfig\pl033_minion00_cos01.csv
(the model pl033_wep02_01_00, the fur's dark blue) in place of Script\ObjectConfig\pl033_minion00.csv.` (`a
summon`, `a menu's model`); with two Starrks in different costumes `O -- the battle's two Starrks wear different
costumes: Script\ObjectConfig\pl033_minion00_both.csv (both coats) in place of
Script\ObjectConfig\pl033_minion00.csv; each wolf is built in its own Starrk's.` -- those two kinds at most 8 a
session -- and for a summon `O -- P2's wolf (minion02; his costume row 1): its dark blue coat.` (`P1's wolf (minion02;
his costume row 0): its stock coat.`), twice a session for a player's wolves in one coat.

Since 223 E1's start line reads `E -- 223: his Gun SP2's beams end at its wall -- as each is made (the laser
constructor's call that sizes its hit shape, 0x54F469) the length it grows to is its own line's to the wall, from its
place along its front (its world matrix's copy in its sync struct; 221 measured along the shot's velocity): on the
opponent (no stick), 4 m beyond them (forward), halfway to them (back), half a metre inside it; never over the data's
20 m. A beam hits as far as it reaches.` (a check failing: `E -- 223: the laser's code ...`, as 221's). In a match,
for an SP2's first beam: `E -- P1's Gun SP2 (back): its beams end at its wall, halfway to the opponent -- they are
9.77 m apart; its first beam starts 0.62 m along the line from him to them (its cosine to that line 0.97) and is 4.91
m long (the data's 20).`, or `... its first beam keeps the data's 20 m -- it points away from its wall (they are 9.77
m apart; it starts 0.62 m along the line from him to them, its cosine to that line -0.12).` (`its wall is beyond its
reach`, `the two stand on one spot`, `its place and front are not read`), `... no opponent to measure to -- its beams
keep the data's 20 m.`; at most 60 a session. And for an SP2's later beams, the session's first 44 (four SP2s' worth):
`E -- P1's Gun SP2 (back), his frame 43: a beam 4.71 m long (it starts 0.58 m along the line, its cosine to it 0.99).`
or `... a beam keeps the data's 20 m -- it points away from its wall (it starts 0.58 m along the line, its cosine to
it -0.12).`

Since 227 S's start line names the new numbers: `S -- Base's Signature by Motivation: 0 the Taunt (600 frames, +50 if
it plays out), 1-49 the Lilynette Cero (500 + 5 x M), 50-99 the Cero (227: 1500 + 10 a point above 50, 1990 at 99),
100 the Cero Without Warning (3000, +5% fighting spirit) -- those two at any point of a combo (the data's
damage_guarantee); the Signature spends all of it. Lane +0x1A28.` In a match the Cero's start reads `S -- P1's
Signature at Motivation 63: the Cero (1500 + 10 x 13 = 1630 at any point of a combo); Motivation 63 -> 0.`, its hit `S
-- P1's Cero hits P2: 1500 x10867/10000 = 1630 damage (Motivation spent: 63).` -- the first number is what the game
handed the applier: 1500 whatever came before it in the combo -- and the Cero Without Warning's start `... at
Motivation 100: the Cero Without Warning (3000 at any point of a combo; +5% fighting spirit on its first hit);
Motivation 100 -> 0.` (its hit line as before, with 3000). The Lilynette Cero's lines are as they were.

Since 229 two X start lines follow 181's: `X -- 229: the rims the Kikon leaves -- at the cut, both in neutral, the
game's ClearAllRim (0x473500) on both fighters: their action rims off, every request gone (the Kikon's charge lights
the Hakugeki's red; in a match the round ends after a Kikon, and nothing clears it).` and `X -- 229: at the
protection's end and 300 / 1200 moving ticks after it, a battle layer drawn and lit with no request and no atmosphere
is cleared the same way. Log only: both fighters' action rims then, at the cut and in his cinematic.` (or `X -- 229:
the action rim's functions (0x10F160, 0x473500, 0x473430, 0x473590, 0x4785F0) are not the expected bytes (game
updated?) -- the rims are left as the Kikon leaves them; the rest goes on.`). In a match a line for each fighter at
each point, the Kikon's attacker first at the cut and the blocker first after it, in this form: `X -- 229, at the cut:
P1's action rim -- layer 0; battle 1.00 / 1.00, out 1.00 0.20 0.30, third 1.00 0.20 0.30; cinematic 0.00 / 0.00, out
0.00 0.00 0.00; atmosphere 0; requests 1.`, then a line for each of its first three requests (`X -- 229, at the cut:
P1's action-rim request 1: id 103, type 5, state 1.`), then `X -- 229, at the cut: both in neutral -- the game's
ClearAllRim (0x473500) on both: P1's action rim off with its 1 requests, P2's with 0 (-1: a list not readable, not
touched).`; the same lines `in his cinematic (its song's cue)`, `at the protection's end`, `5 s after the protection's
end (300 moving ticks)` and `20 s after the protection's end (1200 moving ticks)`, and where a rim was lit with no
request: `X -- 229, at the protection's end: P1's battle layer was lit with no request -- cleared (the game's
ClearAllRim).` (`... is not readable; atmosphere 0; requests 0.`: the getter gave no live component).

Since 239 a third follows them: `X -- 239: every moving tick of his in Reawakening outside the block's protection, his
battle rim layer lit in the Kikon's red (preset 0) with no request and no atmosphere behind it is cleared the same way
(229's rule at the block, now always). Log only: that red with requests while he is in neither a Kikon nor a Hakugeki.`;
when it fires, `X -- 239: P1's battle rim was lit red (0.80 / 0.80) with no request behind it -- cleared (the game's
ClearAllRim); his act rev_ntrl_loop.`, or `X -- 239: P1's battle rim is lit red (1.00 / 1.00) with 1 request(s) behind
it while his act is rev_ntrl_loop (no Kikon, no Hakugeki) -- left as it is.` and a line for each of its first three
requests.

Since 260 one more X start line follows 239's (its text since 261): `X -- 260: after the block the two face each other
-- at the cut the fighter whose Kikon it was is turned on the spot toward him; when the block's cinematic is over and
the battle has ended it for both (261: their +0xAB1, set after its end row's placement; or 30 moving ticks on) both are
turned, each toward the other; with no cinematic both at the cut. The game's SetWorldRotation (0x8B45B0, their vtables'
+0x30), the yaw as their own turn (0x4852A0) aims: atan2(dx, dz); X moves nobody.` (or `X -- 260: a fighter vtable's
+0x30 is not the game's SetWorldRotation (0x8B45B0) -- after the block a fighter of that kind is left facing as the
Kikon leaves him; the rest goes on.`). At a block, a line for each turn: `X -- 260, at the cut: P2 (whose Kikon it was)
turned on the spot to face P1 -- yaw -164 -> 12 degrees, the two 2.35 m apart.`, then, once his cinematic is over and
the battle has placed the two (261), `X -- 260, the block's cinematic over, the battle's end placement made: P2 (whose
Kikon it was) turned on the spot to face P1 -- yaw 12 -> 12 degrees, the two 8.00 m apart.` and `X -- 260, the block's
cinematic over, the battle's end placement made: P1 (the blocker) turned on the spot to face P2 -- yaw -168 -> -168
degrees, the two 8.00 m apart.` -- the same yaw twice and 8.00 m when the cinematic's own row has done its work; should
the battle's bytes not come, `the block's cinematic over, no end placement by the battle seen 30 moving ticks on`; with
no cinematic both at once, `at the cut (no cinematic)`; should the cinematic never be seen, `no cinematic seen 30 moving
ticks after the cut`. A turn not made says why: `X -- 260, at the cut: P2 (whose Kikon it was) NOT turned to face P1 --
the two stand on one spot: no direction.` (or `his +0x30 is not the game's SetWorldRotation`, `a place or his angles
could not be read`), and one left owing at the hold's end `X -- 260, at the protection's end: the turn after the block's
cinematic was not made (no rival to turn, or one of the two stopped all the while) -- dropped.` 60 lines a session,
their own count.

Since 230 Z's start lines are two, in place of 220's: `Z -- 230: on the SP menu his SP1 reads his names -- the SP1
row's append of its move's name (0x1E4ED0, in the rows' text lambda 0x1E4D70) gets his characters when the row's side
block shows a Starrk: Base Lilinette, Gun Form Cero Automático, form 2 Camarada with a wolf and Solo Combinación
without (after the Kikon block he has none); every other fighter keeps the game's text. Looks only.` and `Z -- 230: on
the SP menu his SP2 reads his names too -- the SP2 row's append (0x1E4F50): Base I Envy Your Weakness, Gun Form A
Thousand Shots, form 2 The Two of Us Make One, after the Kikon block Lilinette... I Can Still Fight. His Reverse
Action and Hoho rows keep the game's text. Looks only.` -- in place of the second, with one of Z2's ranges not the
game's: `Z -- 230: the SP menu's SP2 row (its branch 0x1E4EE0, its append 0x1E4F50; the first range that differs:
0x...) is not the expected code (game updated, or another plugin's hook?) -- his SP2 keeps the game's name there; his
SP1's and the rest go on.` Z's own failure line now ends `-- his SP names keep the game's text there; the rest goes
on.` In a match a line each time the name a side's row gets changes (24 in all): `Z -- P1's SP menu: his Spiritual
Pressure Move 1 reads Lilinette (Base).`, `Z -- P1's SP menu: his Spiritual Pressure Move 2 reads A Thousand Shots
(Gun Form).`, `Z -- P1's SP menu: his Spiritual Pressure Move 1 reads Camarada (Wolf Form, 3 wolves).`, `Z -- P1's SP
menu: his Spiritual Pressure Move 2 reads Lilinette... I Can Still Fight. (Sword Form, 0 wolves; after the Kikon
block).`

Since 233 E1's start lines are two: after 223's, `E -- 233: his Gun Signature's ceros end on the ground -- as each is
made (E1's call) a beam of evo_atk_ex04 / _f / _l / _r (its laser 1.0 wide; its hits, 0.45, keep their length) that
points down grows only to the ground (y 0, the floor every ground stage shares) along its own line, so its round end
shows where it meets it; never over the data's 12 m. Looks only.` E1's failure line now ends `-- his Gun SP2's beams
and his Gun Signature's keep the data's length; the rest goes on.` In a match, for each of a session's first 24
Signature beams: `E -- P1's Gun Signature (forward), his frame 20: a cero ends on the ground, 3.08 m along its line
(it starts 1.16 m up, its front 0.38 down; the data's 12 m).`, or `... a cero keeps the data's 12 m -- it does not
point down (it starts 1.20 m up, its front 0.00 down).` (`it starts on or under the ground`, `it meets the ground
beyond its reach`, `its place and front are not read`).

Since 235 W1's start lines are two: after the first, (since 259) `W1 -- 235 / 237 / 259: unique_combo 34 = his SP2 after
the Kikon block: form 2 and X's state done (lane +0x1A24), then the SP gauge as for 20 (0x507097) -- since 259 whatever
his rival is doing (239's test of a free rival is jumped over): the combo table's sp_atk02_x nodes, from neutral and in
his combos, Lilinette... I Can Still Fight. (rev_sp_atk02_x); 35 = form 2 and X's state not done, then the same -- the
SP2's own node in his combos, so after the block only the new move there.` (239's said 34 also needed his rival free and
called its node the one from neutral; 237's said 34 without the rival and called the node the one before the SP2's own.)

Since 263 a K start line more, after 226's: `K -- 263: beside him his wolves face as he does. Standing (the idle and
wolf_k_up, whose own turn the data now locks) K turns a wolf 5 degrees an update: to his facing, or to the opponent when
it is with them. Backing up (its point within 50 degrees of straight behind his facing: his walk back, his back steps;
while he stands within 2 m) it faces as he does. Running next to him it faces the way it goes, never more than a quarter
turn off his facing.` Nothing is logged in a match: a wolf's turning is seen, not written.

Since 273 a K start line more, after 263's: `K -- 273: next to him a wolf faces its aim -- his facing, or 45 degrees
toward his side while he walks with the stick to a side or steps to it (at 90 the near wolf's 3 m tail went through him)
-- and goes to its point: backing up when the point is within 85 degrees of straight behind its aim (his walk back, any
diagonal of it), else running; it swings to its aim 0.06 rad an update. K -- 273 lines (at most 400) show what K sees,
for his test.` And in a match, for a wolf next to him, the `K -- 273` lines ("Change 273").

Since 282 the K start line of 273 is: `K -- 282: next to him a wolf faces the way he goes -- his facing while he goes
within 45 degrees of it, stands or walks back; else his way (the stick's in his walk and his run, his side steps' side),
the wolf on that side never 60..100 degrees outward (its tail through him) -- and backs up only to a point behind that
(85 degrees), so running with him it runs. It swings to its aim 0.06 rad an update. K -- 282 lines (at most 400) show
what K sees, for his test.` And in a match, for a wolf next to him, the `K -- 282` lines ("Change 282").

Since 264 an R3 start line, after X's 239: `R3 -- 264: the red chain's watch, log only, every form: from the first tick
he or his rival is in a Kikon's act (sp_break) to %u of his moving ticks after the last, a line whenever what lights him
changes -- both rim layers, his requests and their fades, his status bits, the atmosphere bytes, the acts -- and one for
his cloth rim (%s). 239's clearing of a red rim with no request now runs in Base and Gun Form too.` (the count is
`R3_AFTER`; the last words say whether `0x10DF80` is the game's). In a match: the `R3 --` lines of "The red chain's
watch", only around a Kikon.

Since 291 an X2 start line, after Z2's 230 line: `X2 -- 291: his victory after the Kikon block -- the battle flow's call
of the victory's name (0x6B2FD7, 0x4B52B0) names ct_win_x_y when the winner is a Starrk in form 2 whose Kikon block has
happened and the game has Demo\pl033_rev_ct_win_x_y (CanAct): his Reawakening victory without the wolf, his
"Lilinette..." on frame 110; every other victory as the game names it. Looks only.` -- in its place, with one of X2's
ranges not the game's: `X2 -- 291: the battle flow's victory code (its call 0x6B2FD7 of the victory's name 0x4B52B0; the
first range that differs: 0x...) is not the expected one (game updated, or another plugin's hook?) -- after the Kikon
block his victory is the game's (with the wolf); the rest goes on.` In a match, each time the game names a Starrk's
victory (16 a session): `X2 -- P1's victory after the Kikon block: ct_win_x_y -- his Reawakening victory without the
wolf, his "Lilinette..." on frame 110.`, or `X2 -- P1's victory: the game's ct_win_y (Reawakening, before the Kikon
block).` (`Base`, `Gun Form`), `X2 -- P1's victory after the Kikon block: Demo\pl033_rev_ct_win_x_y is not among the
game's demos (not installed?) -- the game's ct_win_y (with the wolf).`, `X2 -- P1's victory after the Kikon block: the
game named ct_win01, not ct_win_y -- left.`

Since 292 the L start line ends `SP1's Lilynette fires her cero: no Motivation (292).` (from 079 to 291 it ended `...
fires her cero -> +25.`), the L2 site's description `... her SP1 cero: no Motivation (292)`, and her SP1 cero's line,
once a summon in every form: `L -- P1's Lilynette fires her SP1 cero (her frame 536.25): no Motivation (change 292).` --
the owner's 20:39 test had `... (her frame 536.25): Motivation 0 -> 25.` there. No other line changes.

Since 297 SP2's line with wolves ends `...; the burning wolf keeps burning.` (`W -- P1's SP2: +3 wolves -- wolves 3 ->
6; the burning wolf keeps burning.`; 149..296: `...; the burn waits 3 s.`), from none as before (`wolves 0 -> 3; Wolf
Form again; the burn waits 3 s.`), and the start's 149 line names the exception (`... after SP2's +3 from none (297:
with wolves the burning wolf burns on) and the Sword Form Signature's +4 ...`).

Since 299 the K start line of 282 reads `... his facing while he goes within 45 degrees of it, stands or walks back
(299: his run too); else his way ...` (the rest as in 282). In a match a `K -- 282` line of a wolf next to him in his
run back says `wolf_k_back` and `its aim 0` (282..298: `wolf_k_run`, `its aim 180`).

Since 300 a K start line more, after 282's: `K -- 300: with both wolves with the opponent each keeps to its own side of
the line from them to him -- the left wolf his left, the right one his right, at least 30 degrees off that line in front
of them and behind them -- and goes there when it is off it, so the two never stand on one spot (their points 1.8 m
apart at least); each gives way to its own side. One wolf with them: as before.`

Since 307 L's lines call her summon SP2 and M's the counter SP1, as the buttons are now (306): `L -- P1 calls Lilynette
(SP2): the Taunt, the Lilynette Cero and SP2 wait while his SP2 lasts and while she is on stage.`, `... is gone (after
SP2): the Taunt, the Lilynette Cero and SP2 are open again.`, `L -- P1's SP2 starts with a Lilynette still out ...`,
`... aims her SP2 cero ...`, `... Lilynette's SP2 cero leaves on this update ...`, `... backs off for her SP2 cero ...`;
her cero gives its +25 again: `L -- P1's Lilynette fires her SP2 cero (her frame 536.00): Motivation 40 -> 65.` (outside
Base `... no Motivation outside Base.`; 292-306: `... her SP1 cero ...: no Motivation (change 292).`). The start lines:
L's `... the Lilynette Cero's and Base SP2's): ...; SP2's Lilynette fires her cero -> +25 Motivation (307).`, 131's,
214's and 238's `SP2's Lilynette ...`, M's `... while Base's SP1 stance runs ...`, Z's `... Base I Envy Your Weakness,
Gun Form Cero Automático ...` and Z2's `... Base Lilinette, Gun Form A Thousand Shots ...`; in a match `Z -- P1's SP
menu: his Spiritual Pressure Move 1 reads I Envy Your Weakness (Base).` and `... Move 2 reads Lilinette (Base).`

Since 309 the Signature's line for the Lilynette Cero gives the data's 550 times the multiplier: `S -- P1's Signature at
Motivation 30: the Lilynette Cero (550 x 1.30 = 715); Motivation 30 -> 0.` (073-308: `... (500 + 5 x 30 = 650) ...`);
the start's S line says `1-49 the Lilynette Cero (309: 550 + 5.5 x M)`. Its hit's line is as before: the game's damage
(now from 550) times the multiplier.

Since 312, as his Awakening starts with a Lilynette on stage: `L -- P1's Lilynette (lily_sp1, her frame 300.00) sonidos
away: his Awakening starts (ct_evolve).`; the lock's end, 14 of his frames later in Base: `L -- P1's Lilynette is gone
(at his Awakening): ...`. The start line: `L -- 312: as his Awakening starts (ct_evolve / ct_evolve_evo), a Lilynette on
stage (...) sonidos away at once: minion01\lily_leave, ...`.

Since 315 a Z3 start line, after X2's 291 line (since 317 its number 317): `Z3 -- 317: the SP menu's rows lit by his
costs -- after the HUD's SP availability (0x1EE350, at its entry: every call), on a Starrk's side with Spiritual
Pressure Move 1 grey and Move 2 lit, Move 1 lit and Move 2 grey: SP1 from 50 EX, SP2 from 100 (...). Looks only.` -- in
its place, with Z off or one of Z3's ranges not the game's: `Z3 -- 317: the HUD's SP availability (0x1EE350; the first
range that differs: 0x..., 0 = Z off) is not the expected code (game updated, or another plugin's hook?) -- his SP
menu's rows are lit as the game has them; the rest goes on.` In a match, when a side's rows are set (16 a session): `Z3
-- P1's SP menu at 64 EX: his Spiritual Pressure Move 1 lit, Move 2 grey (SP1 from 50, SP2 from 100; the HUD had them
the other way round).`

Since 329 a D2 start line follows Z3's: `D2 -- 329: the Backward Signature does not follow a hoho -- from the tick the
opponent's act is a hoho ("syunpo" in its name) until its second cero (51) his turn rate is 0: the game's turn does
nothing at 0 and the data's RotateSpeed sets its 2.0 only as it starts, so he keeps his facing and both ceros leave
along it; an attack out of it ("atk") before 50 gives the data's 2.0 back.` -- or, with one of its five ranges not the
game's, `D2 -- 329: the RotateSpeed's code (its speed_rate 0x1458190, its start 0x3A2C5C, its end 0x3A2CE0) or the
fighters' turn (0x4854D9) is not the expected one (game updated, or another plugin's hook? the first range that
differs: 0x...) -- the Backward Signature follows a hoho as before; the rest goes on.` In a match (40 a session): `D2
-- 329: P1's Backward Signature, frame 20: P2's hoho (syunpo_in) -- his turn rate 2.00 -> 0: he keeps his facing, and
its ceros leave along it.` and `D2 -- 329: P1's Backward Signature, frame 30: P2 attacks out of the hoho
(sp_step_atk01) -- his turn rate back to the data's 2.00: he turns to them again.`

Since 331 E's lines for the other two inputs: `E -- 331: P1's Gun SP2: its wall is placed on the opponent -- they are
5.00 m apart.` and `E -- 331: P1's Forward Gun SP2: its wall is placed 4 m beyond the opponent -- they are 5.00 m
apart.` (`could not be placed`; `E -- P1's Forward Gun SP2: no opponent to measure to -- ...`); `E -- P1's Gun SP2:
he is not in it any more as its wall appears -- the wall stays where it is.` when his act is none of the three. And
E2's, from the same budget: `E2 -- 331: P1's Gun SP2 wall, its frame 40: P2's blue reverse (blk_boost) -- the wall
stops (gun_wall_off): no bomb of it goes off after this one.` (`its play is not the stock one: the wall goes on.`).

Since 335 an R5 and a C2 start line follow D2's: `R5 -- 335: his reverse after a step is white -- the Reverse colour's
three calls (its writers 0x47FAED and 0x481C95, the gate's 0x470622; the colour 0x470DB0, yellowrev.dll's when it is
there): for a live Starrk a yellow answer outside his attacks (types 5..8, 26, 40, 41, or +0x12F9) is white in a run, a
step or a dash and after one until his next attack or the end of the opponent's stun; his other reverses and every other
fighter's as the game has them.` -- or `R5 -- 335: the Reverse colour's code (the calls 0x47FAED / 0x481C95 / 0x470622
of 0x470DB0; the first range that differs: 0x...) is not the expected one (game updated, or another plugin's hook?) --
his reverse's colour is the game's, out of a step too; the rest goes on.` -- and `C2 -- 335: the Gun Signature's
blockstun from his clock -- at the hit reception's pick of the blockstun (0x499F9A): a block of a live Starrk's
Signature laser stuns 75.0 - his clock (at least 1), so the opponent is free on his 76 (-10) whatever the distance and
the laser; every other block and every hit as the game has them.` -- or `C2 -- 335: the hit reception's blockstun code
(its pick 0x499F9A; the first range that differs: 0x...) is not the expected one (game updated, or another plugin's
hook?) -- the Gun Signature's blockstun is the data's (each laser's by its frame); the rest goes on.` In a match (64 a
session): `R5 -- P1's reverse after his step (his act step_f): white -- the colour asked was yellow (the opponent in
hitstun); white until his next attack or the end of their stun.` and `R5 -- P1's step mark ends (his attack; his act
atk_lo01): his reverse's colour as the game has it.` (`the colour asked is white`, `the colour asked is blue`); and one
a Signature (40 a session): `C2 -- P1's evo_atk_ex04 blocked by P2 at its frame 31.50: blockstun 43.50 (the data's 45),
the opponent free on his 76: -10.`

Since 336 C2's start line (after R5's) is `C2 -- 336: the blockstun from his clock -- at the hit reception's block path,
its write of the stun timer from guard_fix_time (0x4A01D7): a block of a live Starrk's Signature laser stuns 75.0 - his
clock (the opponent free on his 76: -10 whatever the distance and the laser), of Base's light 3 53.0 - his clock (-4
whichever of its active frames meets them); at least 1; every other block and every hit as the game has them.` -- or `C2
-- 336: the hit reception's blockstun code (its block path 0x4A01D7; the first range that differs: 0x...) is not the
expected one (game updated, or another plugin's hook?) -- the Gun Signature's and light 3's blockstun are the data's;
the rest goes on.` (335's two lines are gone). In a match, one a move (40 a session): `C2 -- P1's evo_atk_ex04 blocked
by P2 at its frame 31.50: blockstun 43.50 (the data's 45), the opponent free on his 76: -10.` and `C2 -- P1's atk_lo03
blocked by P2 at its frame 20.00: blockstun 33.00 (the data's 32): -4 whichever of its active frames meets them.`; and
its diag lines (12 a session): `C2 -- 336 diag: the block path reached (its first call this session): the victim's
vtable 0x1463F70, the value 32.00.` and, for a block of his Signature or light 3 that keeps the game's value (one a
move), `C2 -- 336 diag: P1's atk_lo03, his frame 21.00, blocked by P2: the game's value kept (32.00) -- the hit record
names another action ('atk_lo02').` (`the value is not above 0`, `the hit record's name is unreadable`, `the hit record
is unreadable`, `his clock is unreadable`).
