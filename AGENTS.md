# EterniaCoop Switch Port — Technical Reference (as of 2026-12-24)

**Project:** Port the PC BepInEx mod EterniaCoop (2–4 player local co-op for *Tales of Eternia Remastered*) to Nintendo Switch, using dumped Switch memory images + Atmosphère/Breeze cheat/ASM hooks.

**Target build:** TID `010006E0230AC000`, ProgramId `0x010006e0230ac000`. GameNative base RVA `0x4c80e01000`, GameAssembly base RVA `0x4aec206000`. Module size `0x1559000` bytes (from `opencode/eternia_dump.zip` → `info.txt`).

---

## 1. Objective
Implement 2–4 player local co-op on Switch by injecting ARM64 ASM cheat code caves (Breeze) that:
- Patch player count from 1 → 4 in the input setup.
- Redirect per‑player InputObject slices to each controller’s button/stick state.
- Build each player’s pad via the game’s own low‑level builder (`GN+0x73eb0`) and write per‑slot command blocks (0x20 bytes: +0 held, +4 pressed, +8 raw pad bits) at actor `+0xE8`/`+0xF0`.
- Preserve slot 0’s pad/block exactly.

No BepInEx port — pure Atmosphère/Breeze cheat source.

---

## 2. Requirements (from PC mod `AGENTS.md`)
- Keep responses clear and concise; prefer dedicated tools over shell where possible.
- Reuse the game’s own native pad builder, command builder, and input setup with ARM64 stubs/patches rather than reimplementing PS1‑style logic.
- Persistent patch state needs writable memory (unused GameNative `.bss` or similar) because Breeze code‑cave pages are RX and not mutable data; static constants can live in cave data.
- Breeze dynamic‑module addressing uses `R1` from master code `{}` via type‑0 code `main+R1`, where `Main + R1 = dynamic module Main`; GameAssembly NSSO is likely addressable as `M+R1+offset`.
- Breeze‑managed code caves and `R1`‑relative addressing are planned for GameAssembly hooks; GameNative globals are reached through GOT‑like slots rather than hardcoded absolute addresses.

---

## 3. Decisions
- **Switch port as ARM64 patches/injected shellcode** delivered through Breeze cheat source / Atmosphère cheat files instead of a BepInEx port.
- **DevkitPro/devkitA64** (`aarch64-none-elf-gcc`, `objdump`, `readelf`) installed at `/c/devkitPro/devkitA64/bin`; Python 3.13 + capstone 5.0.9 available.
- **Persistent patch state** resides in GameNative writable segments (zero‑run holes at RVAs like `0x14217b0`, `0x1267020`, `0xa52a98`).
- **Breeze `R1`‑relative addressing** and dynamic‑module targeting still need confirmation (GA count store at `GA+0x1b1de08` = `mov w1,#1`; needs `main+R1` addressing).
- **Check‑switch‑tree.py** limit validation: Max 127 cheat slots, 0x400 total opcode words, 64 KB max cheat file, named `<BUILDID>.txt`.

---

## 4. Completed Work
- **Read** `opencode/switch_dump.py`; dumped `info.txt` from `eternia_dump.zip`: process `0x93` (`Application`), ProgramId `0x010006e0230ac000`, modules listed above.
- **Read** full EterniaCoop `AGENTS.md` and all source files (`Native.cs`, `NativePatches.cs`, `InputPatches.cs`, `CoopBattleInput.cs`, etc.).
- **Wrote** `opencode/re_tools.py` (raw segment loader, capstone ARM64 disassembler, ADRP+ADD/LDR/xref scans) and saved many scan outputs: `padrefs.txt`, `input_refs.txt`, `ctxrefs.txt`, `plt_map.pkl`, `plt_stubs.pkl`.
- **Mapped GameNative callback‑registration**: UnityInputFunctions → slots (`0x7d5ff8` InputObject var, `0x7d6560` InitializeInput, `0x7d6568` GetInputInfo, etc.), with cells resolving to GameAssembly wrappers.
- **InputObject layout confirmed**: count at `+0x10`; remap vec `+0x18` (24B×count); buttons `+0x30` (20B×count); sticks `+0x48` (20B×2count); slice pointers `+0x20/+0x38/+0x50` copied from `+0x18/+0x30/+0x48`; flag at `+0x60`.
- **InputObject singleton**: allocated at GN+0x213e0 (0x78 bytes), ctor `0x6bbd0`, stored via `[GN+0x8cdba8]` (GOT `0x7d5ff8`); lazy getter `0x213e0` reached via PLT stub `0x4645c0`.
- **PLT/import mapping**: 2063 stubs in `0x463b64..0x46bbf0`; 1563 unresolved import slots; 1974 resolve to GameNative targets (501 unique); 501 resolve into GameAssembly.
- **Pad system mapped**: low‑level builder `0x73eb0(padOut)` writes raw fields to `padOut+0x00..0x18`; full builder `0x245780(rate,flag)` hardcodes destination `pad+0x14` (padOut); global pad at GN+0xa39960 (0x144 bytes); wrappers `0x245740`/`0x245980` set flag 0/1.
- **Battle context (GOT `0x7d5fc8` → GN+0x8d22a0)**: per‑side actor arrays at `+0x298` (party) / `+0x2a0` (enemy), counts `+0x2a8`/`+0x2a9`, actor stride `0x248`; actor fields: `+0x10/+0x12` x/y, `+0x3C` kind (1=active), `+0x51` side (0=party,1=enemy), `+0x56` block, `+0x57` control, `+0xE8/+0xF0` ptr (command‑block/state).
- **Battle region functions**: `0x9f354`, `0x9f560`, `0x9f880`, `0xb5c90` (battle‑main‑like; reads battle context via `0x7d5fc8`, per‑side arrays, 13 actors; pad reads via `adrp 0xa39000; add #0x960` at `0xb67c0/b67d0`).
- **Pad page flag bytes** relative to `0xa39000`: off `0xa13` (only read at `0x195434`), `0xa14` (12 sites), `0xa15` (11 sites), `0xa16` (1 site) — gate battle/scene update branches.
- **PC mod strategy** (from `CoopBattleInput.cs`): for players 2‑4, build each player’s pad via game’s own pad builder (FUN_19DBC0 with that player’s InputObject slices), re‑run the battle command builder, store result into that slot’s command block (actor `+0xF0` pointer / CmdBlocks slot); slot 0 pad/block restored exactly.
- **Wrote** `opencode/switch_re_notes.md` consolidating confirmed RVAs/struct notes.
- **Wrote** `opencode/switch_port_tmp/eternia_coop_draft.txt` — draft only (GN count x2 + latch‑guard) with `<FILL_BUILD_ID>` placeholder; not deployed.
- **Wrote** `opencode/switch_port_tmp/NOTES.md` — confirmed vs missing items, including GA/module‑addressing caveat.

---

## 5. Active (in‑flight)
### 5.1 Player‑count immediates (GameNative)
- `GN+0x214BC` = `52800021` (`mov w1,#1`) → patch to `52800081` (`mov w1,#4`).
- `GN+0x2171C` = `52800021` → same patch.
- `GA+0x1b1de08` = `52800021` in GameAssembly — needs dynamic‑module `R1` addressing; not yet a plain main‑module write.

### 5.2 Latch guard (PC LatchGuard equivalent)
- `GN+0x6BF50` = `ldr w8,[x0,#0x10]; cmp w8,w1; b.ls ret` (runs per‑player from poll loop `0x6BE70` via PLT stub `0x465600`).
- Patch to player‑1‑only: `0x6BF54 6B01011F → 7100043F` (`cmp w1,#1`), `0x6BF58 54001269 → 54001262` (`b.hs`).
- Confirmed zero‑run scratch at `0x6c1b0`, `0x6cf10`, `0x6cf40`, `0x6cf90` (same pattern, used for players 2‑4 to skip).

### 5.3 Input‑system RVAs (confirmed)
- Poll loop `0x6be70` reads count `[x0,#0x10]`, loops players, calls latch helper `0x6bf50` via `0x465600`.
- Vector resize `0x6c260` stores count to `[x0,#0x10]`; reads remap `+0x18` (stride 0x1c) and sticks `+0x48` (stride 0x14).
- Input getters at `0x1550d18..0x1550d58` (GetInputInfo, GetStickInfo, etc.) via GOT slots `0x7d6560..0x7d6590`.

### 5.4 Pad system (confirmed)
- Global pad GN+0xa39960 (0x144 bytes); low builder `0x73eb0(padOut)` writes raw `+0..+0x18` from player‑0 slices.
- Full builder `0x245780(rate,flag)` hardcodes dest `pad+0x14` → per‑player injection needs save/restore of global pad or a wrapper around `0x73eb0` with redirected InputObject slices.
- Pad page flag bytes at `0xa39000+0xa13/0xa14/0xa15/0xa16` gate battle/scene updates.

### 5.5 Battle command builder (still missing — core co‑op feature)
- PC `FUN_1121E0` fills 0x20‑byte command blocks (slot 0 from global PSP pad; extra players built/re‑built).
- Switch equivalents **not yet located**. Key leads:
  - Battle‑main‑like `0xB5C90` reads pad `0xa39960` and battle context.
  - Pad‑global adrp/add refs found at RVAs `0xb114, 0xb65c8, 0xb67c0, 0xb6998, 0xb6b70, 0xb6d4c`.
  - Actor `+0xE8/+0xF0` command‑block ptrs: 342 total `str x0,[x8,#0xf0]` sites in `0xacb20..0xacd10` and battle-region hits at `0x19ca8, 0x5e8fc, 0x97d68…`.
- **Missing**: remap guard (PC `0x586CF`), stick/remap buffer‑size immediates (PC byte patterns don’t match Switch code), and the per-slot command‑block write loop.

### 5.6 Breeze cheat‑source packaging
- Draft `opencode/switch_port_tmp/eternia_coop_draft.txt` needs `<BUILDID>` (title‑id‑based filename `atmosphere/contents/010006E0230AC000/cheats/<BUILDID>.txt`).
- Cheat‑format rules: `[build <BID>]` sections, `code =` ASM caves, `hook =` site name, `pin =` cave address, `mod =` data slots.
- Limits: max 127 cheat entries, 0x400 total opcode words, 64 KB file, named `<BUILDID>.txt`.

---

## 6. Blocked
- **No Switch build‑version equivalence** to PC 2.1.0 and symbol map yet (raw dump has no ELF header/dynsym).
- **Battle command builder / battle main counterparts** not yet located (see §5.5).
- **Breeze can target GameAssembly dynamic module via `R1`** — still unconfirmed whether it supports ASLR‑safe hooks/data in NSSO loaded module; cave placement constraints for hooks into GameAssembly and GameNative simultaneously still open.
- **Unresolved lazy PLT import targets** (`0x463b60` resolver) cannot be named from raw dump; may need separate import resolution if helper semantics matter.
- **GameAssembly count store** at `GA+0x1b1de08` (`mov w1,#1`) needs `main+R1` or explicit cheat‑source `[build]` entry before it can be patched from 1→4.

---

## 7. Next Move
1. **Package SD‑tree cheat files** / install instructions without touching unrelated `p.patch`/FF Resonance cheats; test on hardware/dump as possible.
2. **Locate Switch battle command builder** by tracing pad‑global (`0xa39960`) readers that also write 0x20‑stride blocks / actor `+0xE8/+0xF0` targets (best lead: disassemble/trace around `0xB5C90`’s callees and the `actor+0xE8` users in `ctxrefs.txt`).
3. **Add per‑player pad‑build + command‑block copy hook** (Breeze code cave / ASM cheat source) once the command‑block writer is confirmed.
4. **Verify Breeze can target GameAssembly via `R1`** — test a minimal `main+R1+offset` hook into the GA count‑store site; if it works, add the `mov w1,#1 → mov w1,#4` patch there too.
5. **Confirm SHADOW / PADLEN / CAVE / CALL** values (see below) and re‑run hardware test after the OOB‑write fix (use a zero‑run inside the mapped image, e.g. `SHADOW=0x1421800`, `PADLEN=0xd98`, `CAVE=0x46bc00`).

### 7.1 SHADOW / PADLEN / CAVE / CALL — confirmed values from this dump
| Variable | Value (RVA relative to GameNative base `0x4c80e01000`) | Notes |
|---|---|---|
| **SHADOW** | `0x1421800` (aligned, inside zero‑run at `0x14217b0` len `0x100d1c`) | Scratch area for per‑player input; must satisfy `SHADOW + PADLEN ≤ 0x1559000`. |
| **PADLEN** | `0xd98` (3480) | Matches `4 × 0xd98` write in the patch; keep the assert `SHADOW‑0x1000+PADLEN ≤ 0x1559000`. |
| **CAVE** | `0x46bc00` (in trailing rx space, `0x46c000` segment end; satisfies `CAVE+len(code) ≤ 0x46d000`) | Code‑cave where injected ASM lives. |
| **CALL** | `0x6BF50` (latch helper start; the `add w9,w8,#0x3a` is at `0x6BF78`) | The instruction you’re replacing. **Verify exact opcode at this RVA in your dump** before patching; if your script uses a `+0x1000` offset convention, keep it consistent everywhere. |

If your `build.py` uses a different base‑convention (absolute file offsets vs. RVAs relative to `0x4c80e01000`), give me the exact numbers and I’ll sanity‑check the bounds immediately.

---

## 8. Relevant Files
- `opencode/EterniaCoop/AGENTS.md` — PC mod technical reference (addresses, architecture, patch list).
- `opencode/EterniaCoop/src/CoopBattleInput.cs` — PC battle‑input strategy (per‑player pad build/rebuild, stub bytes for copy/restore).
- `opencode/EterniaCoop/src/Native.cs` — PC RVAs, actor offsets, patch helpers.
- `opencode/EterniaCoop/src/NativePatches.cs` — input setup immediates, player‑count/helper patches list.
- `opencode/re_tools.py` — dump loader/disassembler/xref helpers.
- `opencode/ctxrefs.txt` — 931 refs to battle context GOT `0x7d5fc8` (and input/pad refs) — for finding battle functions.
- `opencode/pad_functions.txt`, `padrefs.txt` — pad global refs (`0xa39000` page) and users.
- `opencode/input_refs.txt`, `input_refs2.txt`, `input_fields2.txt` — InputObject GOT/field alias scans.
- `opencode/plt_map.pkl`, `plt_stubs.pkl` — PLT stub → GOT/import target map.
- `opencode/breeze_docs/` — Breeze cheat source/cave/VM/dynamic‑module documentation.
- `opencode/eternia_parts/` — extracted raw GameNative/GameAssembly memory segment binaries.
- `opencode/check_switch_tree.py` — dmnt/cheat‑file limit validation script (currently has an indentation error on line 423; validate manually).
- `opencode/switch_re_notes.md` — consolidated confirmed RVAs/struct notes.
- `opencode/switch_port_tmp/eternia_coop_draft.txt` — draft only (GN count x2 + latch‑guard) with `<FILL_BUILD_ID>` placeholder.
- `opencode/switch_port_tmp/NOTES.md` — confirmed vs missing, including GA/module‑addressing caveat.
- `switch/` — Atmosphère/Breeze config, diagnostics.

---

## 9. Important Context (addresses & globals)
| Symbol | Value (GameNative RVA) | Description |
|---|---|---|
| **GameNative base** | `0x4c80e01000` | Start of GN image; all RVAs below are relative to this. |
| **GameAssembly base** | `0x4aec206000` | Start of GA NSSO; GA RVAs = `abs - 0x4aec206000`. |
| **InputObject singleton ptr** | `0x7d5ff8 → 0x4c816ceba8` (RVA `0x8cdba8`) | GOT slot holding ptr to the InputObject alloc at GN+0x213e0. |
| **InputObject count** | `+0x10` from singleton | Currently hardcoded `1`; patch to `players`. |
| **InputObject remap vec** | `+0x18` (24 bytes × count) | Per‑player remap table; stride `0x1c`. |
| **InputObject buttons** | `+0x30` (20 bytes × count) | Per‑player button vector; stride `0xae` (174). |
| **InputObject sticks** | `+0x48` (20 bytes × 2×count) | Per‑player stick vector. |
| **InputObject flag** | `+0x60` | Global flag byte. |
| **Poll loop** | `GN+0x6be70` | Reads count, loops players, calls latch helper `0x6bf50`. |
| **Latch helper** | `GN+0x6bf50` | Guard `ldr w8,[x0,#0x10]; cmp w8,w1; b.ls ret`; patch to player‑1‑only. |
| **Vector resize** | `GN+0x6c260` | Stores count to `[x0,#0x10]`; reads remap/stick vectors. |
| **Low‑level pad builder** | `GN+0x73eb0(padOut)` | Reads InputObject via GOT `0x7d5ff8`, writes raw `+0..+0x18` to padOut. |
| **Full pad builder** | `GN+0x245780(rate,flag)` | Hardcodes dest `pad+0x14`; updates global pad state (0x144 B). |
| **Global pad** | `GN+0xa39960` (0x144 bytes) | Low‑level pad state; base rva `0xa39000` in GN address space. |
| **Battle context (GOT `0x7d5fc8`)** | `→ 0x4c816d32a0` (RVA `0x8d22a0`) | Per‑side actor arrays at `+0x298` (party) / `+0x2a0` (enemy), counts `+0x2a8/+0x2a9`, stride `0x248`. |
| **Actor +0xE8/+0xF0** | Command‑block / state ptr | 342 `str x0,[x8,#0xf0]` sites found in battle region. |
| **Battle‑main‑like** | `0xb5c90` | Reads battle context + pad fields; pad reads via `adrp 0xa39000; add #0x960`. |
| **Pad page flags** | `0xa39000+0xa13/0xa14/0xa15/0xa16` | Gate battle/scene update branches (off 0xa13 read only at `0x195434`; 0xa14 at 12 sites; 0xa15 at 11 sites; 0xa16 at 1 site). |
| **GameAssembly count store** | `GA+0x1b1de08` = `52800021` (`mov w1,#1`) | Needs `R1` dynamic‑module addressing to patch 1→4. |
| **Latch guard byte pattern** | `3B 51 10` (`cmp edx,[rcx+0x10]`) | PC site; Switch equivalents at GN RVAs `0x6bf50, 0x6c1b0, 0x6cf10, 0x6cf40, 0x6cf90`. |
| **Remap guard byte pattern** | `3B 51 10` (same) | PC site `0x586CF`; Switch equivalents not yet mapped. |
| **Module end** | `0x1557000` (per segment math) / `0x1559000` (per `info.txt` runtime end) | Both SHADOW and CAVE must be `<= 0x1559000` (or `< 0x1557000` if staying inside executable segments only). |
| **Zero‑run scratch holes** (good for SHADOW) | `0x14217b0` len `0x100d1c`; `0x1267020` len `0x3d40`; `0xa52a98` len `0x1c0030`; many smaller runs inside `0x8cd000..0x1557000`. | Pick aligned address; ensure `SHADOW + PADLEN ≤ 0x1559000`. |
| **Breeze cheat filename** | `atmosphere/contents/010006E0230AC000/cheats/<BUILDID>.txt` | `<BUILDID>` must match the game’s build ID (not present in dump; needs manual fill). |
| **Max cheat slots** | `0x80 - 1 = 127` (slot 0 = master cheat) | `dmnt MaxCheatCount`. |
| **Max opcode words per cheat** | `0x100` (16 bytes of `opcodes[0x100]`) | CheatDefinition limit. |
| **Max program opcode words** | `0x400` (1024) | `CheatVirtualMachine::MaximumProgramOpcodeCount`. |
| **Max cheat file size** | `64 KB` | `dmnt g_text_file_buffer`. |
| **FAT32 single‑file limit** | `4 GiB - 1` | Not usually binding. |

--- 

*End of AGENTS.md*