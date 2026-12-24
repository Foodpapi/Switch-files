# Switch RE notes (GameNative/GameAssembly dumps)

Confirmed so far (Switch = Tales of Eternia Remastered Switch build, ARM64):

## Player-count immediate sites (PC NativePatches "Count" etc.)
- `mov w1,#1` at GN+0x214bc (in the 0x213e0 InputObject-alloc thunk; followed by `b #0x4645e0`, the InputObject ctor PLT stub)
- `mov w1,#1` at GN+0x2171c (in the 0x21650 InputObject-alloc thunk, same)
- `mov w1,#1` at GA+0x1b1de08 (GameAssembly)
These are the count immediates to change 1 -> players (PC "Count" site: mov [rdi+0x10],1).
NOT yet found in byte-pattern form: the count store (mov dword [rdi+0x10], 1) and the stick/remap immediates (cmp 2, mov 2, mov 0x1c, lea +0x2a0); the Switch build's input setup code differs from the PC patterns.

## Input system (GameNative)
- InputObject singleton: rva 0x213e0 (alloc thunk), count at +0x10, remap vec +0x18 (24B*count), buttons +0x30 (20B*count), sticks +0x48 (2*count), slice ptrs +0x20/+0x38/+0x50 (copied from +0x18/+0x30/+0x48), flag +0x60.
- InputObject singleton pointer global: rva 0x8cdba8 (GOT slot 0x7d5ff8 -> 0x4c816ceba8).
- Poll loop: rva 0x6be70 (reads count [x0,#0x10], loops players, calls latch helper 0x6bf50 via PLT stub 0x465600 per player).
- Latch helper: rva 0x6bf50: guard `ldr w8,[x0,#0x10]; cmp w8,w1; b.ls <ret>` (skip if player >= count); body reads buttons vec [x0,#0x30], per-player slice, sets global latch flags (writes to rva 0x8cd000+0xb88 etc).
- Vector resize helper: rva 0x6c260: stores count to [x0,#0x10]; reads remap vec [x0,#0x18]/stride 0x1c, sticks [x0,#0x48]/stride 0x14.
- Known PC patch semantics: LatchGuard/RemapGuard "player<count" -> "player==0" (only player 1 runs these helpers).
- Input getter wrapper fns at rva 0x1550d18..0x1550d58 (GetInputInfo, GetStickInfo, GetVectorInfo, GetGamePaddAllCount, ... via GOT slots 0x7d6560..0x7d6590).

## Pad system
- Pad builder low-level: rva 0x73eb0 (padOut): reads InputObject via GOT slot 0x7d5ff8, fields +0x10/+0x18/+0x30/+0x48/+0x60, uses player-0 slices, writes raw fields to padOut+0x00..0x18.
- Full pad builder: rva 0x245780 (rate,flag): hardcodes destination pad+0x14 (padOut), updates global pad state (0x144 bytes: held +0, pressed +4, raw +8, analog +0xc, arrays +0xa4/+0xc4/+0xe4).
- Global pad at GN+0xa39960 (base rva 0xa39000 in GN address space; adr/add refs found).
- Wrappers 0x245740 (flag 0) / 0x245980 (flag 1) return [pad]; helpers 0x2459c0/9d0/9e0.

## Battle context
- Battle context via GOT slot 0x7d5fc8 -> rva 0x8d22a0.
- Per-side actor arrays at ctx+0x298 (party) / +0x2a0 (enemy), counts at +0x2a8/+0x2a9, stride 0x248.
- Actor fields: +0x10/+0x12 x/y, +0x3C kind (1=active), +0x51 side (0=party,1=enemy), +0x56 block, +0x57 control, +0xE8 and +0xF0 pointers (command block/state), +0x63,+0x75,+0xBB.

## Key known RVAs (GN = GameNative image base 0x4c80e01000, RVA = addr - base)
- Battle region: 0x9e530.., 0x9f354, 0x9f560, 0x9f880, 0xb5c90 (battle main-like), 0x195420..0x195a68 (scene/actor update), 0x134880 (actor target fn).
- PLT stubs: 0x4645b0 (action map GN+0x21970), 0x4645c0 (InputObject singleton alloc GN+0x213e0), 0x4645e0 (InputObject ctor 0x6bbd0), 0x4645f0 (ctor 0x6bbd0), 0x465600 (latch 0x6bf50), 0x465820 (pad builder 0x73eb0).
- PC sites (from Sites.Generated.cs) still need Switch mapping (subagent task).
