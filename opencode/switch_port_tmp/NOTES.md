# Eternia Switch co-op draft (NOT deploy-ready)

Dump: `opencode/eternia_dump.zip` / `opencode/eternia_parts` (TID 010006E0230AC000, process Application).
GameNative base 0x4c80e01000, GameAssembly base 0x4aec206000.

## Confirmed patches (GameNative, main module RVA)
- `GN+0x214BC`: `52800021` (mov w1,#1) -> `52800081` (mov w1,#4). InputObject alloc thunk sets player count.
- `GN+0x2171C`: `52800021` -> `52800081`. Second InputObject alloc thunk.
- `GN+0x6BF54`: `6B01011F` (cmp w8,w1) -> `7100043F` (cmp w1,#1)
- `GN+0x6BF58`: `54001269` (b.ls) -> `54001262` (b.hs). Makes latch helper run for player 0 only (PC LatchGuard equivalent), avoids camera-spin/latch corruption from p2-4.

## Still needed before this is a real co-op port
- **Build ID** for the cheat filename (`atmosphere/contents/010006E0230AC000/cheats/<BUILDID>.txt` / Breeze source). Not present in the dump's info.txt.
- **GameAssembly count store**: `GA+0x1B1DE08` is `mov w1,#1` (52800021) and should likely become mov w1,#4; needs GameAssembly dynamic-module addressing (Breeze `R1`/main+R1) or a Breeze cheat-source build entry.
- **Remap guard** (PC RemapGuard) not mapped on Switch yet; PC also patched it to player-1-only.
- **Stick/remap buffer sizing** (PC StickCmp/Mov/RemapCmp/Mov/Lea immediates) not found by PC byte patterns - Switch code differs; needs manual mapping in 0x6c260 / input-setup path.
- **Battle command builder hook** (core co-op feature): PC hooks battle command builder (FUN_1121E0) to build per-player pads and write per-slot command blocks (0x20 bytes: +0 held,+4 pressed,+8 raw). Switch equivalents not yet confirmed.
  - pad global GN+0xa39960 (0x144 bytes). low-level builder GN+0x73eb0(padOut) writes raw to +0x00..+0x18; full builder GN+0x245780(rate,flag) hardcodes dest pad+0x14.
  - battle context GOT 0x7d5fc8 -> GN+0x8d22a0; per-side actor arrays at +0x298/+0x2a0, counts +0x2a8/+0x2a9, stride 0x248; actor +0xE8/+0xF0 command ptr.
  - battle-main-like GN+0xb5c90 reads pad 0xa39960 and battle context.
- **Menu tab / slot mode / target switch / camera / radar / rumble** ports (lower priority after input+command builder).
- **Cave/state memory**: Breeze code cave is RX; mutable state must go in writable .bss (e.g. unused GameNative .bss) or stack-save pattern.

## Verification
- Do not deploy the draft .txt to SD until BUILDID is filled and opcodes are validated on hardware.
- `opencode/check_switch_tree.py` currently has an indentation error (repo-side); validate manually.
