#!/usr/bin/env python3
"""Original rule hooks for the German Pokémon Black Nuzlocke mod (final).
Requires Python 3, clang (ARMv5 Thumb target), and aletheia's standalone
MIT-licensed tools/blz.py (not game source). No ROM or save data included.
Usage: python3 NuzlockeRulesRouteFinal.py SOURCE.nds DEST.nds /path/to/aletheia/tools
Never modifies SOURCE or any save file. Destination must not already exist.
"""
import argparse, hashlib, pathlib, struct, subprocess, sys, tempfile, os, shlex

CLEAN_SHA = 'e29f811163e57651571bd071cedbdb5f06762eec6bf32b9b9dba43aead3626a5'
SOURCE_SHA = '8a08aa0e94c34a8250f83f4e40fcb91457a89fa8155adf4111ea8b05d1774cbe'
ITCM = 0x01ff8820
ASM = r'''
.syntax unified
.cpu arm946e-s
.thumb
.text
.macro call addr
 ldr r3, =\addr+1
 blx r3
.endm
.global capture_gate
.thumb_func
capture_gate:
 push {r4,r5,r6,lr}
 movs r4,r0
 call 0x021b85f8
 cmp r0,#0
 bne cap_done
 movs r0,r4
 call 0x021b84e0
 movs r5,r0
 movs r0,r4
 call 0x021b8688
 movs r6,r0
 bl is_gameover_party
 cmp r0,#0
 bne cap_blocked
 movs r0,r6
 call 0x02012f2c
 movs r1,#7
 call 0x02008dfc
 cmp r0,r5
 bhs cap_blocked
 movs r0,#0
 b cap_done
cap_blocked:
 movs r0,#1
cap_done:
 pop {r4,r5,r6,pc}
.ltorg
.balign 4
.global release_gate
.thumb_func
release_gate:
 push {r4,r5,r6,lr}
 movs r4,r0
 movs r5,r1
 call 0x0216ef20
 ldr r0,[r4,#8]
 ldr r0,[r0]
 cmp r0,#1
 bhi rel_done
 movs r0,r5
 call 0x02012934
 movs r4,r0
 bl party_has_marker
 cmp r0,#0
 beq rel_check_alive
 @ Strip any extra members left by prior builds. Preserve a surviving marker.
 movs r0,r4
 call 0x0201aa18
 movs r6,r0
rel_marker_trim:
 cmp r6,#1
 bls rel_check_alive
 subs r6,#1
 movs r0,r4
 movs r1,r6
 call 0x0201a9c8
 b rel_marker_trim
rel_check_alive:
 movs r0,r4
 call 0x0201aa50
 cmp r0,#0
 bne rel_has_alive
 b make_karpador
rel_has_alive:
 movs r0,r4
 call 0x0201aa18
 movs r5,r0
rel_loop:
 cmp r5,#0
 beq rel_done
 subs r5,#1
 movs r0,r4
 movs r1,r5
 call 0x0201ab28
 movs r6,r0
 call 0x0201ad40
 cmp r0,#0
 beq rel_loop
 movs r0,r6
 call 0x0201ad18
 cmp r0,#0
 bne rel_loop
 movs r0,r4
 movs r1,r5
 call 0x0201a9c8
 b rel_loop
rel_done:
 pop {r4,r5,r6,pc}
.ltorg
.balign 4

.thumb_func
game_over:
 ldr r0, =0x04000208
 movs r1,#0
 str r1,[r0]
 ldr r0, =0x04000240
 movs r2,#0x80
 strb r2,[r0]
 ldr r0, =0x04000000
 movs r2,#2
 lsls r2,#16
 str r2,[r0]
 ldr r0, =0x0400006c
 strh r1,[r0]
 ldr r0, =0x04001000
 str r1,[r0]
 ldr r0, =0x06800000
 ldr r2, =0x06818000
clear_fb:
 stmia r0!,{r1}
 cmp r0,r2
 blo clear_fb
 ldr r0, =0x0680aa40
 adr r1, game_bitmap
 movs r2,#7
bitmap_row:
 movs r3,#3
repeat_row:
 movs r4,#8
bitmap_byte:
 ldrb r6,[r1]
 adds r1,#1
 lsls r6,#24
 movs r5,#8
bitmap_bit:
 movs r7,#0
 lsls r6,#1
 bcc bitmap_black
 mvns r7,r7
bitmap_black:
 strh r7,[r0,#0]
 strh r7,[r0,#2]
 strh r7,[r0,#4]
 adds r0,#6
 subs r5,#1
 bne bitmap_bit
 subs r4,#1
 bne bitmap_byte
 adds r0,#128
 subs r3,#1
 beq row_done
 subs r1,#8
 b repeat_row
row_done:
 subs r2,#1
 bne bitmap_row
 ldr r0, =0x04000130
 movs r1,#1
key_up:
 ldrh r2,[r0]
 tst r2,r1
 beq key_up
key_down:
 ldrh r2,[r0]
 tst r2,r1
 bne key_down
 ldr r0, =0x04000208
 str r1,[r0]
 movs r0,#0
 ldr r3, =0x020354c4
 blx r3
 b .
.ltorg
.balign 4
game_bitmap:
 .byte 3,142,69,240,14,69,247,128
 .byte 4,81,109,0,17,69,4,64
 .byte 4,17,85,0,17,69,4,64
 .byte 5,223,85,224,17,69,231,128
 .byte 4,81,69,0,17,69,5,0
 .byte 4,81,69,0,17,41,4,128
 .byte 3,145,69,240,14,17,244,64
.balign 4

@ A marked Magikarp is the persistent game-over state. Never match an ordinary catch.
.thumb_func
is_gameover_party:
 push {r4,r5,r6,lr}
 call 0x02012934
 b marker_from_party
.thumb_func
party_has_marker:
 push {r4,r5,r6,lr}
marker_from_party:
 movs r4,r0
 call 0x0201aa18
 cmp r0,#0
 beq marker_no
 movs r0,r4
 movs r1,#0
 call 0x0201ab28
 movs r4,r0
 movs r1,#5
 movs r2,#0
 call 0x02017e1c
 cmp r0,#129
 bne marker_no
 movs r0,r4
 movs r1,#7
 movs r2,#0
 call 0x02017e1c
 ldr r1, =0x4e5a4c4b
 cmp r0,r1
 bne marker_no
 movs r0,#1
 pop {r4,r5,r6,pc}
marker_no:
 movs r0,#0
 pop {r4,r5,r6,pc}
.ltorg
.balign 4
@ Reuse the existing slot to avoid an empty party. r4=party, r5=gameData.
.thumb_func
make_karpador:
 movs r0,r4
 call 0x0201aa18
 movs r6,r0
 cmp r6,#0
 beq karp_fail
karp_remove:
 cmp r6,#1
 beq karp_create
 subs r6,#1
 movs r0,r4
 movs r1,r6
 call 0x0201a9c8
 b karp_remove
karp_create:
 movs r0,r4
 movs r1,#0
 call 0x0201ab28
 @ ABI: retail SDK routine takes OT low in r3 and high on stack.
 sub sp,#8
 movs r1,#0
 str r1,[sp]
 movs r1,#129
 movs r2,#1
 ldr r3, =0x4e5a4c4b
 ldr r6, =0x0201756d
 blx r6
 add sp,#8
 @ The verified level-1 learnset contains only Splash (150).
 movs r0,r5
 call 0x02012dac
karp_save_loop:
 movs r0,r5
 call 0x02012dd0
 cmp r0,#2
 beq karp_success
 cmp r0,#3
 beq karp_fail
 cmp r0,#4
 bhs karp_fail
 movs r0,#1
 movs r1,#1
 ldr r3, =0x0208451c
 blx r3
 b karp_save_loop
karp_success:
 b game_over
karp_fail:
 @ No reset if the game reports a save error.
 pop {r4,r5,r6,pc}
.ltorg
.balign 4
.global splash_hook
.thumb_func
splash_hook:
 push {r4,r5,r6,lr}
 movs r4,r1
 movs r5,r2
 call 0x021e0d04
 movs r0,#3
 call 0x021d769c
 cmp r0,r5
 bne splash_end
 ldr r4,[r4,#4]
 movs r0,r4
 call 0x021b85f8
 cmp r0,#1
 bhi splash_end
 movs r0,r5
 call 0x021b8c48
 movs r6,r0
 movs r0,r4
 call 0x021b8f34
 cmp r0,r6
 bne splash_end
 movs r0,r4
 call 0x021b8688
 bl is_gameover_party
 cmp r0,#0
 beq splash_end
 adr r0, pending_flag
 movs r1,#1
 str r1,[r0]
splash_end:
 pop {r4,r5,r6,pc}
.ltorg
.balign 4
.global splash_message_hook
.thumb_func
splash_message_hook:
 push {r4,r5,r6,r7,lr}
 sub sp,#4
 movs r4,r0
 movs r5,r1
 movs r6,r2
 ldr r0,[r6]
 ldr r1,=0x7ffe
 cmp r0,r1
 beq cap_message
 cmp r0,#102
 bne splash_original
 adr r0,pending_flag
 ldr r0,[r0]
 cmp r0,#1
 bne splash_original
 ldr r7,[r4,#0x54]
 cmp r7,#0
 beq splash_original
 @ Require the actual player's client, not an NPC or a replay.
 ldr r0,[r4]
 call 0x021b8f34
 ldr r1,=0x1a6
 ldrb r1,[r4,r1]
 cmp r0,r1
 bne splash_original
 ldr r0,[r5]
 cmp r0,#2
 beq splash_wait_prompt
 cmp r0,#3
 beq splash_poll
 movs r0,r4
 movs r1,r5
 movs r2,r6
 call 0x021d1dac
 cmp r0,#1
 bne splash_result
 @ The ordinary move message has completed; print our own German question.
 movs r0,r7
 adds r0,#0xac
 ldr r0,[r0]
 adr r1,prompt_text
 ldr r3,=0x020458a4
 blx r3
 movs r0,r7
 call 0x021ea540
 movs r0,#2
 str r0,[r5]
 b splash_wait
splash_wait_prompt:
 movs r0,r7
 call 0x021ea650
 cmp r0,#0
 beq splash_wait
 movs r0,r4
 adds r0,#0x58
 movs r1,#3
 movs r2,#8
 call 0x021eae58
 movs r0,r4
 adds r0,#0x7c
 movs r1,#3
 movs r2,#9
 call 0x021eae58
 movs r0,r7
 movs r1,r4
 adds r1,#0x58
 movs r2,r4
 adds r2,#0x7c
 movs r3,#1
 ldr r6,=0x021eab05
 blx r6
 movs r0,#3
 str r0,[r5]
 b splash_wait
splash_poll:
 movs r0,r7
 mov r1,sp
 call 0x021eab94
 cmp r0,#0
 beq splash_wait
 adr r0,pending_flag
 movs r1,#0
 str r1,[r0]
 ldr r0,[sp]
 cmp r0,#0
 bne splash_no
 @ Only explicit YES invalidates both redundant main-save records.
 @ Do not reinitialise save work while the battle still owns its pointers.
 call 0x020070a4
 ldr r6,[r0,#0x10]
 movs r0,r6
 movs r1,#1
 ldr r3,=0x02033180
 blx r3
 cmp r0,#1
 bne splash_no
 movs r0,r6
 movs r1,#2
 ldr r3,=0x02033180
 blx r3
 cmp r0,#1
 bne splash_no
 movs r0,#0
 ldr r3,=0x02087b4c
 blx r3
 b .
splash_no:
 movs r0,#1
 b splash_result
splash_wait:
 movs r0,#0
 b splash_result
splash_original:
 movs r0,r4
 movs r1,r5
 movs r2,r6
 call 0x021d1dac
splash_result:
 add sp,#4
 pop {r4,r5,r6,r7,pc}
@ Special side-message from our own server. Never hand a synthetic ID to retail.
.thumb_func
cap_message:
 ldr r7,[r4,#0x54]
 cmp r7,#0
 beq cap_message_done
 ldr r0,[r5]
 cmp r0,#0
 bne cap_message_wait
 movs r0,r4
 call 0x021cd920
 cmp r0,#0
 bne cap_message_done
 movs r0,r7
 adds r0,#0xac
 ldr r0,[r0]
 adr r1,cap_text
 ldr r3,=0x020458a4
 blx r3
 movs r0,r7
 call 0x021ea540
 movs r0,#1
 str r0,[r5]
 b splash_wait
cap_message_wait:
 movs r0,r7
 call 0x021ea650
 b splash_result
cap_message_done:
 movs r0,#1
 b splash_result
.ltorg
.balign 4
cap_text:
 .hword CAP_TEXT
.balign 4


.ltorg
.balign 4
pending_flag:
 .word 0
prompt_text:
 .hword PROMPT_TEXT
.balign 4

.global starter_main_gate
.thumb_func
starter_main_gate:
 push {r4,r5,r6,r7,lr}
 sub sp,#4
 movs r4,r0
 movs r5,r1
 movs r6,r2
 movs r7,r3
 ldr r0,[r5]
 cmp r0,#0
 bne starter_main_original
 call 0x020070a4
 movs r1,#0x1a
 call 0x020071cc
 bl party_has_marker
 cmp r0,#0
 beq starter_main_original
 @ No screens or animations have been allocated in PSEL_Main state zero.
 @ The ordinary exit routine can safely consume the neutral index.
 movs r0,#0
 ldr r1,=0x228
 str r0,[r7,r1]
 adds r1,#4
 str r0,[r7,r1]
 movs r0,#1
 b starter_main_done
starter_main_original:
 movs r0,r4
 movs r1,r5
 movs r2,r6
 movs r3,r7
 ldr r7,=0x021b9621
 blx r7
starter_main_done:
 add sp,#4
 pop {r4,r5,r6,r7,pc}
.ltorg
.balign 4

.global script_gift_gate
.thumb_func
script_gift_gate:
 push {r4,r5,r6,lr}
 movs r4,r0
 movs r5,r1
 bl is_gameover_party
 cmp r0,#0
 beq script_gift_original
 @ Report success so the story script can progress, without adding a new mon.
 movs r0,#1
 pop {r4,r5,r6,pc}
script_gift_original:
 movs r0,r4
 movs r1,r5
 call 0x0215c450
 pop {r4,r5,r6,pc}
.ltorg
.balign 4


.global splash_priority
.thumb_func
splash_priority:
 push {r4,r5,r6,lr}
 movs r4,r1
 movs r5,r2
 call 0x021bc82c
 movs r6,r0
 cmp r4,#150
 bne priority_original
 ldr r4,[r5]
 cmp r4,#0
 beq priority_original
 movs r0,r4
 movs r1,#5
 movs r2,#0
 call 0x02017e1c
 cmp r0,#129
 bne priority_original
 movs r0,r4
 movs r1,#7
 movs r2,#0
 call 0x02017e1c
 ldr r1,=0x4e5a4c4b
 cmp r0,r1
 bne priority_original
 @ Give the marked level-one Magikarp's Splash priority +6 so a faster
 @ opponent cannot knock it out before the restart question appears.
 movs r6,#13
priority_original:
 movs r0,r6
 pop {r4,r5,r6,pc}
.ltorg
.balign 4

@ Split run identity from the ordinary battle RNG; deterministic for one save.
.thumb_func
run_seed:
 push {r4,lr}
 call 0x020070a4
 call 0x02008730
 call 0x02008530
 ldr r1,=0x9e3779b9
 eors r0,r1
 pop {r4,pc}
.ltorg

@ 32-bit avalanche, no dependence on platform clock.
.thumb_func
mix32:
 lsrs r1,r0,#16
 eors r0,r1
 ldr r1,=0x7feb352d
 muls r0,r1,r0
 lsrs r1,r0,#15
 eors r0,r1
 ldr r1,=0x846ca68b
 muls r0,r1,r0
 lsrs r1,r0,#16
 eors r0,r1
 bx lr
.ltorg

@ Convert the top 16 bits to an index by multiplying, avoiding division.
.thumb_func
pick_safe:
 push {r4,lr}
 bl mix32
 lsrs r0,r0,#16
 ldr r1,=POOL_COUNT
 muls r0,r1,r0
 lsrs r0,r0,#16
 lsls r0,r0,#1
 adr r1, safe_pool
 ldrh r0,[r1,r0]
 pop {r4,pc}
.ltorg
.balign 4
safe_pool:
 .hword POOL_DATA
.balign 4

.thumb_func
pick_any:
 push {r4,lr}
 bl mix32
 lsrs r0,r0,#16
 ldr r1,=649
 muls r0,r1,r0
 lsrs r0,r0,#16
 adds r0,#1
 pop {r4,pc}
.ltorg


@ National species IDs, including mythical species and Phione.
.thumb_func
is_legendary:
 adr r1,legendary_ids
legendary_check:
 ldrh r2,[r1]
 cmp r2,#0
 beq legendary_no
 cmp r0,r2
 beq legendary_yes
 adds r1,#2
 b legendary_check
legendary_no:
 movs r0,#0
 bx lr
legendary_yes:
 movs r0,#1
 bx lr
.balign 4
legendary_ids:
 .hword 144,145,146,150,151,243,244,245,249,250,251
 .hword 377,378,379,380,381,382,383,384,385,386
 .hword 480,481,482,483,484,485,486,487,488,489,490,491,492,493,494
 .hword 638,639,640,641,642,643,644,645,646,647,648,649,0
.balign 4

.thumb_func
get_starters:
 push {r4,r5,r6,lr}
 bl run_seed
 movs r4,r0
 adr r5, starter_table
 movs r6,#0
starter_next:
 ldr r0,=0xa511e9b3
 adds r4,r4,r0
 movs r0,r4
 bl pick_safe
 push {r0,r1}
 bl is_legendary
 cmp r0,#0
 pop {r0,r1}
 bne starter_next
 cmp r6,#0
 beq starter_store
 ldrh r1,[r5,#0]
 cmp r0,r1
 beq starter_next
 cmp r6,#2
 bne starter_store
 ldrh r1,[r5,#2]
 cmp r0,r1
 beq starter_next
starter_store:
 lsls r1,r6,#1
 strh r0,[r5,r1]
 adds r6,#1
 cmp r6,#3
 bne starter_next
 movs r0,r5
 pop {r4,r5,r6,pc}
.ltorg
.balign 4
starter_table:
 .hword 0,0,0,0

.global starter_init
.thumb_func
starter_init:
 push {r4,r5,r6,lr}
 movs r4,r0
 movs r5,r1
 movs r6,r2
 bl get_starters
 ldr r1,=0x021bc650
 ldr r2,[r0]
 str r2,[r1]
 ldrh r2,[r0,#4]
 strh r2,[r1,#4]
 movs r0,r4
 movs r1,r5
 movs r2,r6
 call 0x021b9548
 pop {r4,r5,r6,pc}
.ltorg

.global starter_sprite
.thumb_func
starter_sprite:
 push {r4,r5,r6,r7,lr}
 sub sp,#4
 movs r4,r1
 subs r4,#12
 lsls r4,r4,#1
 ldr r0,=0x021bc650
 ldrh r4,[r0,r4]
 movs r5,#20
 muls r4,r5,r4
 ldr r5,[sp,#24]
 movs r0,r5
 call 0x0202d748
 movs r6,r0
 str r5,[sp]
 movs r1,r4
 movs r2,#1
 movs r3,#1
 ldr r7,=0x0204a648
 blx r7
 movs r4,r0
 movs r0,r6
 ldr r7,=0x020491b8
 blx r7
 movs r0,r4
 add sp,#4
 pop {r4,r5,r6,r7,pc}
.ltorg

.global starter_scripts
.thumb_func
starter_scripts:
 push {r4,r5,r6,r7,lr}
 sub sp,#4
 movs r4,r0
 call 0x02158cb8
 movs r5,r0
 ldr r0,=782
 cmp r4,r0
 beq script_782
 ldr r0,=304
 cmp r4,r0
 bne script_done
 adr r6, offsets_304
 movs r7,#6
 b script_loop_init
script_782:
 adr r6, offsets_782
 movs r7,#12
script_loop_init:
 bl get_starters
 movs r4,r0
script_loop:
 ldrh r0,[r6,#0]
 ldrh r1,[r6,#2]
 ldrh r1,[r4,r1]
 strb r1,[r5,r0]
 adds r0,#1
 lsrs r1,r1,#8
 strb r1,[r5,r0]
 adds r6,#4
 subs r7,#1
 bne script_loop
 @ For starter-room script only, override the species-name operands
 @ if the persistent game-over marker is already present. Do not change
 @ the selected species variables or rival starter assignments.
 @ r6 has advanced past all offsets; distinguish by the end label.
 adr r0,offsets_782_end
 cmp r6,r0
 bne script_done
 call 0x020070a4
 movs r1,#0x1a
 call 0x020071cc
 bl party_has_marker
 cmp r0,#0
 beq script_done
 movs r1,#129
 ldr r0,=644
 strb r1,[r5,r0]
 adds r0,#1
 movs r2,#0
 strb r2,[r5,r0]
 ldr r0,=692
 strb r1,[r5,r0]
 adds r0,#1
 strb r2,[r5,r0]
 ldr r0,=721
 strb r1,[r5,r0]
 adds r0,#1
 strb r2,[r5,r0]
script_done:
 movs r0,r5
 add sp,#4
 pop {r4,r5,r6,r7,pc}
.ltorg
.balign 4
offsets_782:
 .hword 639,0,644,0,0x361,0,0x5fd,0,687,2,692,2,0x356,2,0x5f2,2,716,4,721,4,0x338,4,0x5d4,4
offsets_782_end:
offsets_304:
 .hword 0xf9,0,0x19c,0,0x11c,2,0x1c4,2,0x12c,4,0x1d9,4

.global wild_hook
.thumb_func
wild_hook:
 @ Caller FIELD_ENCOUNT_SetupWildBattle stores FieldEncount at sp+8;
 @ FieldEncount's first word is the FieldMap. Get its current zone ID.
 ldr r3,[sp,#8]
 push {r4,r5,r6,r7,lr}
 sub sp,#4
 movs r4,r0
 movs r5,r1
 movs r6,r2
 ldr r0,[r3]
 call 0x02188bdc
 movs r7,r0
 bl run_seed
 ldr r1,=0x45d9f3b
 muls r7,r1,r7
 eors r0,r7
 @ Select route-specific pool base, uniformly over the existing safe list.
 bl mix32
 movs r7,r0
 lsrs r0,r0,#16
 ldr r1,=POOL_COUNT
 muls r0,r1,r0
 lsrs r0,r0,#16
 str r0,[sp]
 @ Original species chooses one of four persistent slots. Level and
 @ encounter method never change the pool for this zone or save.
 ldrh r0,[r6,#0]
 eors r0,r7
 bl mix32
 lsrs r0,r0,#30
 movs r1,#149
 muls r0,r1,r0
 ldr r1,[sp]
 adds r0,r0,r1
 ldr r1,=POOL_COUNT
 cmp r0,r1
 blo route_index_ok
 subs r0,r0,r1
route_index_ok:
 lsls r0,r0,#1
 adr r1,route_pool_anchor
 ldr r2,[r1]
 adds r1,r1,r2
 ldrh r0,[r1,r0]
wild_apply:
 strh r0,[r6,#0]
 movs r0,#0
 strb r0,[r6,#5]
 strb r0,[r6,#7]
 strb r0,[r6,#16]
 movs r0,r4
 movs r1,r5
 movs r2,r6
 call 0x021a95f8
 add sp,#4
 pop {r4,r5,r6,r7,pc}
.ltorg
.balign 4
route_pool_anchor:
 .word safe_pool-route_pool_anchor
.balign 4

.global trainer_hook
.thumb_func
trainer_hook:
 push {r4,r5,r6,r7,lr}
 sub sp,#20
 movs r4,r0
 movs r5,r1
 call 0x0202a434
 bl run_seed
 ldr r1,=0x6d2b79f5
 muls r4,r1,r4
 eors r0,r4
 str r0,[sp,#4]
 movs r0,r5
 call 0x0201aa18
 movs r6,r0
 movs r7,#0
trainer_next:
 cmp r7,r6
 bhs trainer_done
 movs r0,r5
 movs r1,r7
 call 0x0201ab28
 movs r4,r0
 movs r1,#0x9e
 movs r2,#0
 call 0x02017e1c
 str r0,[sp,#8]
 movs r0,r4
 movs r1,#6
 movs r2,#0
 call 0x02017e1c
 str r0,[sp,#12]
 ldr r0,[sp,#4]
 ldr r1,=0xa511e9b3
 adds r0,r0,r1
 str r0,[sp,#4]
 ldr r1,[sp,#8]
 cmp r1,#5
 bhi trainer_any
 bl pick_safe
 b trainer_apply
trainer_any:
 bl pick_any
trainer_apply:
 movs r1,r0
 movs r0,r4
 ldr r2,[sp,#8]
 movs r3,#0
 mvns r3,r3
 str r3,[sp]
 movs r3,#0
 ldr r3,=0x0201756d
 @ r3 is both the potential OT low argument and call scratch. use r12 instead.
 mov r12,r3
 movs r3,#0
 blx r12
 movs r0,r4
 movs r1,#6
 ldr r2,[sp,#12]
 call 0x02017e40
 adds r7,#1
 b trainer_next
trainer_done:
 add sp,#20
 pop {r4,r5,r6,r7,pc}
.ltorg
.balign 4

@ Load the selected species' own normal palette for the starter-menu fade.
@ The caller's dark silhouette palette is unchanged.
.global starter_palette
.thumb_func
starter_palette:
 push {r4,r5,r6,r7,lr}
 sub sp,#4
 movs r4,r1
 movs r5,r2
 movs r6,r3
 ldr r0,=0x021bc650
 ldrh r4,[r0,r4]
 movs r7,#20
 muls r4,r7,r4
 adds r4,#18
 movs r0,r6
 call 0x0202d748
 str r0,[sp]
 movs r1,r4
 movs r2,r5
 movs r3,r6
 ldr r7,=0x02049ef8
 blx r7
 movs r4,r0
 ldr r0,[sp]
 ldr r7,=0x020491b8
 blx r7
 movs r0,r4
 add sp,#4
 pop {r4,r5,r6,r7,pc}
.ltorg
.balign 4

.global starter_dialog_words
.thumb_func
starter_dialog_words:
 push {r4,r5,r6,lr}
 movs r4,r0
 call 0x0215a550
 cmp r0,#30
 bne dialog_return
 movs r0,r4
 call 0x0215a534
 call 0x02158eb4
 movs r5,r0
 bl get_starters
 movs r6,r0
 movs r0,r5
 movs r1,#0
 ldrh r2,[r6,#0]
 call 0x0201ee10
 movs r0,r5
 movs r1,#1
 ldrh r2,[r6,#4]
 call 0x0201ee10
 movs r0,r5
 movs r1,#2
 ldrh r2,[r6,#2]
 call 0x0201ee10
dialog_return:
 movs r0,r4
 call 0x0215a54c
 pop {r4,r5,r6,pc}
.ltorg
.balign 4

@ Level cap by badges. League cap stays at 50 after the eighth badge.
.thumb_func
badge_cap:
 cmp r0,#8
 bls cap_index_ok
 movs r0,#8
cap_index_ok:
 adr r1,level_caps
 ldrb r0,[r1,r0]
 bx lr
.balign 4
level_caps:
 .byte 14,20,23,27,31,35,39,43,50,0,0,0

.thumb_func
save_cap:
 push {r4,lr}
 call 0x020070a4
 call 0x0200c0e8
 call 0x0200c258
 bl badge_cap
 pop {r4,pc}
.ltorg

@ Server ApplyPartyExp call site: r4 battle mon, r5 flow, r7 pending EP.
@ Intentionally adjust r7 (caller local), preserving all other callee-saved registers.
.global cap_exp
.thumb_func
cap_exp:
 push {r4,r5,r6,lr}
 ldr r0,[r5,#4]
 call 0x021b84e0
 bl badge_cap
 movs r6,r0
 ldrb r0,[r4,#0x18]
 cmp r0,r6
 bhs exp_zero
 ldrh r0,[r4,#0xc]
 ldr r1,=0x141
 ldrb r1,[r4,r1]
 movs r2,r6
 call 0x02018584
 ldr r1,[r4,#8]
 cmp r0,r1
 bls exp_zero
 subs r0,r0,r1
 cmp r7,r0
 bls exp_ret
 movs r7,r0
 b exp_ret
exp_zero:
 movs r7,#0
exp_ret:
 movs r0,r4
 call 0x021d5380
 pop {r4,r5,r6,pc}
.ltorg

@ After the real EP command, queue a custom notice if the level is at the cap.
.global cap_notice
.thumb_func
cap_notice:
 push {r4,r5,r6,lr}
 movs r6,r0
 ldr r0,=0x021cd3f1
 mov r12,r0
 movs r0,r6
 blx r12
 ldr r0,[r5,#4]
 call 0x021b84e0
 bl badge_cap
 ldrb r1,[r4,#0x18]
 cmp r1,r0
 blo notice_done
 movs r0,r6
 movs r1,#0x5a
 ldr r2,=0x7ffe
 ldr r3,=0xffff0000
 ldr r4,=0x021cd58d
 blx r4
notice_done:
 pop {r4,r5,r6,pc}
.ltorg

@ Battle bag confirmation: keep medicine visible, but do not consume it.
.global heal_gate
.thumb_func
heal_gate:
 push {r4,r5,r6,lr}
 movs r4,r0
 ldr r5,[r4]
 ldr r0,[r5,#8]
 cmp r0,#1
 beq heal_original
 cmp r0,#2
 beq heal_original
 ldrh r0,[r5,#0x16]
 adr r1,heal_items
heal_loop:
 ldrh r2,[r1]
 cmp r2,#0
 beq heal_original
 cmp r2,r0
 beq heal_blocked
 adds r1,#2
 b heal_loop
heal_blocked:
 ldr r0,[r4,#0x14]
 adr r1,heal_text
 ldr r3,=0x020458a4
 blx r3
 movs r0,r4
 call 0x0220b844
 ldr r0,=0x531
 movs r1,#0xd
 strb r1,[r4,r0]
 movs r0,#0xe
 pop {r4,r5,r6,pc}
heal_original:
 movs r0,r4
 call 0x0220d05c
 pop {r4,r5,r6,pc}
.ltorg
.balign 4
heal_items:
 .hword HEAL_ITEMS,0
.balign 4
heal_text:
 .hword HEAL_TEXT
.balign 4

@ Rare Candy: the ordinary party-item validation prevents consumption at cap.
.global candy_gate
.thumb_func
candy_gate:
 push {r4,r5,r6,r7,lr}
 sub sp,#4
 movs r4,r0
 movs r5,r1
 movs r6,r2
 movs r7,r3
 cmp r5,#50
 bne candy_original
 bl save_cap
 str r0,[sp]
 movs r0,r4
 movs r1,#0x9e
 movs r2,#0
 call 0x02017e1c
 ldr r1,[sp]
 cmp r0,r1
 bhs candy_no
candy_original:
 movs r0,r4
 movs r1,r5
 movs r2,r6
 movs r3,r7
 ldr r4,=0x021bdcb9
 blx r4
 b candy_end
candy_no:
 movs r0,#0
candy_end:
 add sp,#4
 pop {r4,r5,r6,r7,pc}
.ltorg

@ Daycare withdrawal: limit the gain, never lower already existing EXP.
.global daycare_cap
.thumb_func
daycare_cap:
 push {r4,r5,r6,r7,lr}
 sub sp,#4
 movs r4,r0
 movs r5,r1
 bl save_cap
 movs r6,r0
 movs r0,r4
 movs r1,#5
 movs r2,#0
 call 0x02017e1c
 movs r7,r0
 movs r0,r4
 movs r1,#0x6f
 movs r2,#0
 call 0x02017e1c
 movs r1,r0
 movs r0,r7
 movs r2,r6
 call 0x02018584
 movs r6,r0
 movs r0,r4
 movs r1,#8
 movs r2,#0
 call 0x02017e1c
 cmp r6,r0
 bls daycare_zero
 subs r6,r6,r0
 cmp r5,r6
 bls daycare_original
 movs r5,r6
 b daycare_original
daycare_zero:
 movs r5,#0
daycare_original:
 movs r0,r4
 movs r1,r5
 call 0x021c3464
 add sp,#4
 pop {r4,r5,r6,r7,pc}
.ltorg
.balign 4

'''

def u32(a,o): return struct.unpack_from('<I',a,o)[0]
def p32(a,o,v): struct.pack_into('<I',a,o,v)
def require(condition, msg):
    if not condition: raise ValueError(msg)

def assemble(pool,heal_items,language='de'):
    with tempfile.TemporaryDirectory() as td:
        src=pathlib.Path(td)/'rules.s'; obj=src.with_suffix('.o')
        def encode(lines):
            words=[]
            for i,line in enumerate(lines):
                if i: words.append(65534)
                words.extend(map(ord,line))
            return ','.join(map(str,words+[65535]))
        english=language=='en'
        replacements={
            "POOL_COUNT":str(len(pool)),
            "POOL_DATA":",".join(map(str,pool)),
            "HEAL_ITEMS":",".join(map(str,heal_items)),
            "CAP_TEXT":encode(("Level cap reached!","No more EXP can be gained.") if english else ("Levelgrenze erreicht!","Keine weiteren EP möglich.")),
            "HEAL_TEXT":encode(("No healing items","allowed in battle!") if english else ("Keine Heilitems","im Kampf erlaubt!")),
            "PROMPT_TEXT":encode(("Nothing happened.","Start the game over?") if english else ("Es passiert nichts.","Lieber Spiel von vorne beginnen?")),
        }
        code=ASM
        for key,value in replacements.items(): code=code.replace(key,value)
        src.write_text(code)
        subprocess.run(['clang','-target','armv5te-none-eabi','-c',str(src),'-o',str(obj)],check=True)
        elf=obj.read_bytes()
    require(elf[:6]==b'\x7fELF\x01\x01','Unexpected ELF format')
    shoff=u32(elf,32); entsize,num,names=struct.unpack_from('<HHH',elf,46)
    sections=[struct.unpack_from('<10I',elf,shoff+i*entsize) for i in range(num)]
    ns=sections[names]; namebytes=elf[ns[4]:ns[4]+ns[5]]
    def label(buf,offset): return buf[offset:buf.index(b'\0',offset)].decode()
    text_idx=next(i for i,s in enumerate(sections) if label(namebytes,s[0])=='.text')
    tx=sections[text_idx]; code=elf[tx[4]:tx[4]+tx[5]]
    sy=next(s for s in sections if s[1]==2); st=sections[sy[6]]; strings=elf[st[4]:st[4]+st[5]]
    symbols={}
    for i in range(sy[4],sy[4]+sy[5],sy[9]):
        name,addr,size,info,other,idx=struct.unpack_from('<IIIBBH',elf,i)
        if idx==text_idx and name: symbols[label(strings,name)]=addr&~1
    require(not any(s[1] in (4,9) and s[7]==text_idx and s[5] for s in sections),'Unexpected unresolved relocations')
    return code,symbols

def bl(src,dst):
    d=dst-src-4
    require(d%2==0 and -(1<<22)<=d<(1<<22),'Thumb branch out of range')
    return struct.pack('<HH',0xf000|((d>>12)&2047),0xf800|((d>>1)&2047))

def crc16(data):
    crc=0xffff
    for ch in data:
        crc^=ch
        for _ in range(8): crc=(crc>>1)^(0xa001 if crc&1 else 0)
    return crc

def patch_messages(rom, clean=False, language="de"):
    """Edit only verified message records, keeping every archive and ROM offset fixed."""
    fnt,fat=u32(rom,0x40),u32(rom,0x48)
    files={}
    def walk(directory,prefix):
        off,idx,_=struct.unpack_from('<IHH',rom,fnt+8*(directory&0xfff)); pos=fnt+off
        while rom[pos]:
            n=rom[pos];pos+=1;name=bytes(rom[pos:pos+(n&127)]).decode('ascii');pos+=n&127
            if n&128:
                child=struct.unpack_from('<H',rom,pos)[0];pos+=2;walk(child,prefix+name+'/')
            else:
                files[prefix+name]=struct.unpack_from('<II',rom,fat+idx*8);idx+=1
    walk(0xf000,'')
    def bank(path,index):
        s,e=files[path];require(rom[s:s+4]==b'NARC','Unexpected text archive')
        fn=s+16+u32(rom,s+20);im=fn+u32(rom,fn+4)+8
        a,b=struct.unpack_from('<II',rom,s+28+8*index)
        return im+a,im+b
    def replace(path,b,i,expected_units,lines,wait=True,raw_words=None):
        s,e=bank(path,b);sec=s+u32(rom,s+12);off,n,flags=struct.unpack_from('<IHH',rom,sec+4+i*8)
        require(n==expected_units and sec+off+2*n<=e,'Unexpected message length')
        pos=sec+off;old=struct.unpack_from(f'<{n}H',rom,pos);key=old[-1]^0xffff
        words=[]
        for j,line in enumerate(lines):
            if j: words.append(0xfffe)
            words.extend(ord(c) for c in line)
        if wait: words.extend([0xf000,0xbe01,0])
        words.append(0xffff)
        if raw_words is not None: words=raw_words.copy()
        require(len(words)<=n,f'Message too long: {b}/{i}: {len(words)} > {n}')
        words.extend([0xffff]*(n-len(words)))
        enc=[0]*n;k=key
        for j in range(n-1,-1,-1):
            enc[j]=words[j]^k;k=((k>>3)|(k<<13))&65535
        struct.pack_into(f'<{n}H',rom,pos,*enc)
        # Verify inverse encryption and unchanged record length.
        k=key;assert all(0<=v<=65535 for v in enc)
        for j in range(n-1,-1,-1):
            assert (struct.unpack_from('<H',rom,pos+2*j)[0]^k)==words[j];k=((k>>3)|(k<<13))&65535
    english=language=='en'
    badges=[(12,20,38,'Triorden','Trio Badge'),(12,21,39,'Triorden','Trio Badge'),(12,22,39,'Triorden','Trio Badge'),(24,2,40,'Grundorden','Basic Badge'),(34,2,41,'Käferorden','Insect Badge'),(68,2,42,'Voltorden','Bolt Badge'),(102,2,44,'Seismo-Orden','Quake Badge'),(113,2,43,'Jetorden','Jet Badge'),(119,2,44,'Eiszapforden','Freeze Badge'),(126,2,44,'Legendenorden','Legend Badge'),(126,10,47,'Legendenorden','Legend Badge')]
    for b,i,n,de,en in badges:
        replace('a/0/0/3',b,i,n,[en+'!','1 new catch allowed!'] if english else [de+'!','1 neuer Fang erlaubt!'])
    replace('a/0/0/2',15,67,55,['Catching is not allowed!','Check your catch limit.'] if english else ['Fangen ist nicht erlaubt!','Prüfe dein Fangrecht.'])
    replace('a/0/0/2',15,54,44,['GAME OVER','Your whole team has fainted!'] if english else ['GAME OVER','Dein ganzes Team ist besiegt!'])
    replace('a/0/0/2',15,57,36,['Nuzlocke ended.','A: Restart'] if english else ['Nuzlocke beendet.','A: Neustart'],False)
    # Only the own-Pokémon faint message (enemy and wild texts untouched).
    words=[0xf000,0x0102,1,0]+list(map(ord,' released!' if english else ' freigelassen!'))+[0xffff]
    replace('a/0/0/2',14,0,20,[],False,raw_words=words)
    # Finished introduction with the implemented rules and restart flow.
    pages=[
        ('Your Nuzlocke begins!','Starters, wild Pokémon and'),
        ('trainer teams are randomized.','Up to 4 wild species per area.'),
        ('Starters are never legendary','or mythical.'),
        ('If a Pokémon reaches 0 HP,','it is automatically released.'),
        ('Each new Badge allows you','to catch one more Pokémon.'),
        ('If your whole team faints,','your adventure is over.'),
        ('No healing items in battle.','Held Berries are allowed.'),
        ('The level cap is the next',"Gym Leader's highest level."),
        ('After 8 Badges, the cap is 50.',),
        ('Every Pokémon can learn','every HM.',),
        ('Good luck on your journey!',),
    ] if english else [
        ('Deine Nuzlocke beginnt!','Starter, wilde Pokémon und'),
        ('Trainerteams sind zufällig.','Je Gebiet bis zu 4 wilde Arten.'),
        ('Starter sind nie legendär','oder mysteriös.'),
        ('Fällt ein Pokémon auf 0 KP,','wird es automatisch freigelassen.'),
        ('Pro neuem Orden darfst du genau','ein weiteres Pokémon fangen.'),
        ('Ist dein ganzes Team besiegt,','ist dein Abenteuer vorbei.'),
        ('Heilitems im Kampf sind verboten.','Getragene Beeren sind erlaubt.'),
        ('Levelgrenze ist das höchste Lv.','des nächsten Arenaleiters.'),
        ('Nach dem 8. Orden gilt Lv. 50.',),
        ('Jedes Pokémon kann jede','VM erlernen.'),
        ('Viel Glück bei deiner Reise!',),
    ]
    words=[]
    for page in pages:
        words.extend(list(map(ord,page[0]))+([0xfffe]+list(map(ord,page[1])) if len(page)>1 else [])+[0xf000,0xbe01,0,0xfffe])
    words=words[:-1]+[0xffff]
    replace('a/0/0/2',44,26,668,[],False,raw_words=words)
    # Stratos City: the quiz's three choices correspond to the grass,
    # water, and fire slots of the original story. Fill the fields at
    # runtime from the same deterministic table used by the starter UI.
    pause=[0xf000,0xbe01,0]
    for slot,reply_len,choice_len,confirm_len,type_name in [
        (0,177,9,21,'Grass' if english else 'Pflanze'),(1,174,7,19,'Water' if english else 'Wasser'),(2,173,7,19,'Fire' if english else 'Feuer')]:
        tag=[0xf000,0x0101,1,slot]
        replace('a/0/0/3',30,7+slot,choice_len,[],False,raw_words=tag+[0xffff])
        replace('a/0/0/3',30,11+slot,confirm_len,[],False,
                raw_words=list(map(ord,'Was it ' if english else 'War es '))+tag+[ord('?'),0xffff])
        words=list(map(ord,'Ah, your starter was' if english else 'Ah, dein Starter war also'))+[0xfffe]+tag+[ord('!')]+pause+[0xfffe]
        words+=list(map(ord,'Here is a gift for you!' if english else 'Hier ist ein Geschenk für dich!'))+pause+[0xfffe]
        words+=list(map(ord,'This item boosts moves' if english else 'Dieses Item verstärkt Attacken'))+[0xfffe]+list(map(ord,('of the '+type_name+' type.') if english else ('vom Typ '+type_name+'.')))+pause+[0xffff]
        replace('a/0/0/3',30,3+slot,reply_len,[],False,raw_words=words)
    if clean:
        replace('a/0/0/3',430,26,123,['Cheren: I will take the other.','Let us see how strong it is!'] if english else ['Cheren: Dann nehme ich das andere.','Mal sehen, wie stark es ist!'])
        replace('a/0/0/3',430,53,125,['Our first battle begins now!','Show me what you can do!'] if english else ['Jetzt beginnt unser erstes Duell!','Zeig mir, was du kannst!'])
    print('Badge, game-over, release, intro and starter quiz updated',flush=True)

def u16(b,p):return struct.unpack_from('<H',b,p)[0]
def u32(b,p):return struct.unpack_from('<I',b,p)[0]

def enable_hms(rom):
    if len(rom)!=0x10000000 or rom[12:16]!=b'IRBD': raise ValueError('Wrong ROM layout')
    fnt,fat=u32(rom,0x40),u32(rom,0x48); files={}
    def walk(directory,prefix):
        off,idx,_=struct.unpack_from('<IHH',rom,fnt+8*(directory&0xfff));p=fnt+off
        while rom[p]:
            n=rom[p];p+=1;name=bytes(rom[p:p+(n&127)]).decode('ascii');p+=n&127
            if n&128:
                child=u16(rom,p);p+=2;walk(child,prefix+name+'/')
            else:
                files[prefix+name]=struct.unpack_from('<II',rom,fat+idx*8);idx+=1
    walk(0xf000,'')
    s,e=files['a/0/1/6']; a=rom[s:e]
    if a[:4]!=b'NARC' or a[16:20]!=b'BTAF':raise ValueError('Bad personal archive')
    n=u16(a,24);fn=16+u32(a,20);im=fn+u32(a,fn+4)
    if n!=669 or a[im:im+4]!=b'GMIF':raise ValueError('Unexpected personal archive')
    count=0;changed=0
    for i in range(1,n-1):
        start,end=struct.unpack_from('<II',a,28+8*i)
        if end-start!=60:raise ValueError(f'Unexpected record size: {i}: {end-start}')
        pos=s+im+8+start
        # 95 TMs, then 6 HMs. Bit indices are zero-based: 95..100.
        for bit in range(95,101):
            k=pos+40+(bit//8);mask=1<<(bit%8)
            if not rom[k]&mask:changed+=1
            rom[k]|=mask
        count+=1
    print(f'{count} species/form records verified; {changed} HM flags changed.')
    return count,changed

def narc_members(rom, path):
    fnt,fat=u32(rom,0x40),u32(rom,0x48)
    files={}
    def walk(directory,prefix):
        off,idx,_=struct.unpack_from('<IHH',rom,fnt+8*(directory&0xfff)); pos=fnt+off
        while rom[pos]:
            n=rom[pos];pos+=1;name=bytes(rom[pos:pos+(n&127)]).decode('ascii');pos+=n&127
            if n&128:
                child=u16(rom,pos);pos+=2;walk(child,prefix+name+'/')
            else:
                files[prefix+name]=struct.unpack_from('<II',rom,fat+idx*8);idx+=1
    walk(0xf000,'')
    s,e=files[path]; a=rom[s:e]
    require(a[:4]==b'NARC' and a[16:20]==b'BTAF','Bad NARC')
    n=u16(a,24); fn=16+u32(a,20); im=fn+u32(a,fn+4)+8
    return [(s+im+x,s+im+y) for x,y in (struct.unpack_from('<II',a,28+8*i) for i in range(n))]

def safe_pool(rom):
    learn=narc_members(rom,'a/0/1/8')
    moves=[rom[s:e] for s,e in narc_members(rom,'a/0/2/1')]
    pool=[]
    for species in range(1,650):
        s,e=learn[species]
        known=[m for m,l in struct.iter_unpack('<HH',rom[s:e]) if l<=5 and 0<m<len(moves)][-4:]
        if any(moves[m][2] in (1,2) and moves[m][3]>1 for m in known):
            pool.append(species)
    require(len(pool)==591,'Unexpected starter pool')
    return pool

CPP_CODEC = r'''
#include <cstdio>
#include <vector>
#include <cstdint>
#include <algorithm>
int main(int argc,char**argv){
 FILE *f=fopen(argv[1],"rb"); fseek(f,0,SEEK_END); int n=ftell(f);rewind(f);
 std::vector<unsigned char>b(n);fread(b.data(),1,n,f);fclose(f);
 std::vector<int> head(1<<20,-1),prev(n,-1);
 std::vector<uint8_t> ml(n,0);std::vector<uint16_t> md(n,0);
 for(int i=0;i+2<n;i++){
   unsigned key=((b[i]*65536u+b[i+1]*256u+b[i+2])*2654435761u)>>(32-20);
   int best=2,disp=0;
   for(int j=head[key];j>=0&&i-j<=4098;j=prev[j]){
     int d=i-j; if(d<3)continue;
     int lim=std::min({18,d,n-i}); if(lim<=best || b[j]!=b[i] || b[j+1]!=b[i+1] || b[j+2]!=b[i+2]) continue;
     int l=3;while(l<lim&&b[i+l]==b[j+l])l++;
     if(l>best){best=l;disp=d;if(l==18)break;}
   }
   if(best>=3){ml[i]=best;md[i]=disp;}
   prev[i]=head[key];head[key]=i;
 }
 std::vector<int> cost(n+1);std::vector<uint8_t> choice(n,1);
 for(int i=n-1;i>=0;i--){
  int c=9+cost[i+1];int best=1;
  for(int l=3;l<=ml[i];l++){int v=17+cost[i+l];if(v<=c){c=v;best=l;}}
  cost[i]=c;choice[i]=best;
 }
 f=fopen(argv[2],"wb");for(int i=0;i<n;){uint16_t l=choice[i],d=l==1?0:md[i];fwrite(&l,2,1,f);fwrite(&d,2,1,f);i+=l;}fclose(f);
}
'''

def compact_arm9(arm, base, bi, blz):
    rev=bytes(arm[0x4000:][::-1])
    with tempfile.TemporaryDirectory() as td:
        td=pathlib.Path(td)
        (td/'codec.cpp').write_text(CPP_CODEC)
        (td/'rev.bin').write_bytes(rev)
        subprocess.run(shlex.split(os.environ.get('CXX','clang++'))+['-O3',str(td/'codec.cpp'),'-o',str(td/'codec')],check=True)
        subprocess.run([str(td/'codec'),str(td/'rev.bin'),str(td/'tokens.bin')],check=True)
        toks=list(struct.iter_unpack('<HH',(td/'tokens.bin').read_bytes()))
    bounds=blz._boundaries(toks);at=blz._split_point(bounds);prod,pak=bounds[at]
    stream=blz.emit(rev,toks)[:pak];dec=len(arm)-prod;pad=(-(dec+pak))%4;hdr=8+pad;size=dec+pak+hdr
    require(bi+0x18<dec,'Compressed module parameters')
    p32(arm,bi+0x14,base+size)
    packed=bytes(arm[:dec])+stream[::-1]+b'\xff'*pad+struct.pack('<II',(hdr<<24)|(pak+hdr),len(arm)-size)
    require(blz.decompress(packed)==arm,'Compact ARM9 round-trip mismatch')
    return packed

def patch(source,dest,toolsdir,language="de"):
    require(language in ("de","en"),"Unsupported message language")
    sys.path.insert(0,str(toolsdir)); import blz
    rom=bytearray(source.read_bytes())
    source_sha=hashlib.sha256(rom).hexdigest()
    require(source_sha in (SOURCE_SHA,CLEAN_SHA),'Wrong source ROM; refusing to patch')
    clean=source_sha==CLEAN_SHA
    require(language=="de" or clean,"English mod messages require the clean German source")
    require(not dest.exists(),'Destination exists; refusing to overwrite')
    pool=safe_pool(rom)
    s,e=narc_members(rom,"a/2/3/2")[0]
    require(e-s==627,"Unexpected battle item flags")
    heal_items=[i for i in range(1,e-s) if rom[s+i]&12]
    require(17 in heal_items and 23 in heal_items and 54 in heal_items and 4 not in heal_items,"Unexpected recovery item flags")
    code,symbols=assemble(pool,heal_items,language)
    print('Custom ITCM code:',len(code),'bytes; hooks:',symbols,flush=True)
    aoff,base,oldsize=u32(rom,0x20),u32(rom,0x28),u32(rom,0x2c)
    arm=bytearray(blz.decompress(rom[aoff:aoff+oldsize]))
    bi=u32(rom,0x88); istart,iend,blocks,bssstart=struct.unpack_from('<4I',arm,bi)
    require((istart,iend,blocks,bssstart)==(0x20aa6c0,0x20aa700,0x20a9dc0,0x20a9dc0),'Unexpected ARM9 autoload layout')
    e=istart-base; destaddr,lsize,init,bss=struct.unpack_from('<4I',arm,e)
    require((destaddr,lsize,init,bss)==(0x1ff8000,0x820,0x1ff8000,0),'Unexpected ITCM block')
    require(ITCM+len(code)<0x02000000,'ITCM overflow')
    arena=0x20866d4-base
    require(u32(arm,arena)==ITCM,'Unexpected ITCM arena literal')
    p32(arm,arena,ITCM+len(code)); p32(arm,e+4,lsize+len(code))
    p32(arm,bi,istart+len(code)); p32(arm,bi+4,iend+len(code))
    off=blocks-base+lsize; arm[off:off]=code
    site=0x20132c8
    pos=site-base
    require(arm[pos:pos+4]==bytes.fromhex('17f0b4f8'),'Trainer hook mismatch')
    arm[pos:pos+4]=bl(site,ITCM+symbols['trainer_hook'])
    print('Compressing ARM9...',flush=True)
    packed=compact_arm9(arm,base,bi,blz)
    old_table=u32(rom,0x50);table_size=u32(rom,0x54)
    require(old_table==0x73a00 and table_size==0x1da0,'Unexpected original overlay table')
    require(aoff+len(packed)<=old_table,'ARM9 exceeds original layout')
    print('Original DS layout retained; ARM9 compressed to',hex(len(packed)),flush=True)
    rom[aoff:aoff+max(oldsize,len(packed))]=packed+b'\xff'*max(0,oldsize-len(packed))
    p32(rom,0x2c,len(packed))
    fat,table=u32(rom,0x48),u32(rom,0x50)
    starts=[u32(rom,i) for i in range(fat,fat+u32(rom,0x4c),8)]
    def hook(overlay,address,expected,target):
        row=table+32*overlay
        oid,ram,size,bss,si,se,fid,flags=struct.unpack_from('<8I',rom,row)
        start,end=struct.unpack_from('<II',rom,fat+fid*8)
        require(oid==overlay and flags>>24&1,'Unexpected overlay metadata')
        raw=bytearray(blz.decompress(rom[start:end],expect_size=size)); pos=address-ram
        require(raw[pos:pos+4]==expected,'Original hook bytes mismatch')
        raw[pos:pos+4]=bl(address,target)
        if overlay==93:
            for site,original,custom in [(0x21f2640,0x21e0d05,'splash_hook'),(0x21f0020,0x21d1dad,'splash_message_hook')]:
                require(u32(raw,site-ram)==original,'Unexpected handler table pointer')
                p32(raw,site-ram,(ITCM+symbols[custom])|1)
        def branch(site, original, sym):
            require(raw[site-ram:site-ram+4]==bytes.fromhex(original),'Unexpected secondary hook')
            raw[site-ram:site-ram+4]=bl(site,ITCM+symbols[sym])
        if overlay==93:
            branch(0x21c52dc,bl(0x21c52dc,0x21d5380).hex(),'cap_exp')
            branch(0x21c5334,bl(0x21c5334,0x21cd3f0).hex(),'cap_notice')
            for site in (0x21bc0a4,0x21bc6d2):
                branch(site,bl(site,0x21bc82c).hex(),'splash_priority')
        if overlay==10:
            branch(0x2158ba8,'00f086f8','starter_scripts')
            for site in (0x215bb02,0x215bbd2):
                branch(site,bl(site,0x215c450).hex(),'script_gift_gate')
        if overlay==21:
            branch(0x21c31cc,bl(0x21c31cc,0x21c3464).hex(),'daycare_cap')
            for site in (0x21b01e4,0x21b0260,0x21b0350,0x21b04a4,0x21b0b04,0x21b1092,0x21b121a,0x21b12ac,0x21b1572):
                branch(site,bl(site,0x215a54c).hex(),'starter_dialog_words')
        if overlay==197:
            branch(0x220d4f0,bl(0x220d4f0,0x220d05c).hex(),'heal_gate')
        if overlay==91:
            for site in (0x21b94de,0x21bc146):
                branch(site,bl(site,0x21bdcb8).hex(),'candy_gate')
        if overlay==223:
            require(u32(raw,0x21bc804-ram)==0x21b9549,'Starter init pointer mismatch')
            p32(raw,0x21bc804-ram,ITCM+symbols['starter_init']+1)
            require(u32(raw,0x21bc808-ram)==0x21b9621,'Starter main pointer mismatch')
            p32(raw,0x21bc808-ram,ITCM+symbols['starter_main_gate']+1)
            branch(0x21bb4b6,'8ef620ed','starter_palette')
        print('Compressing overlay',overlay,flush=True)
        enc=blz.compress(raw)
        require(blz.decompress(enc,expect_size=size)==bytes(raw),'Overlay compression round-trip mismatch')
        require(start+len(enc)<=min(v for v in starts if v>start),'Overlay exceeds original layout')
        rom[start:start+max(end-start,len(enc))]=enc+b'\xff'*max(0,end-start-len(enc))
        p32(rom,fat+fid*8+4,start+len(enc)); p32(rom,row+28,(flags&0xff000000)|len(enc))
    hook(197,0x220d004,bl(0x220d004,0x220d05c),ITCM+symbols['heal_gate'])
    hook(91,0x21b7ca0,bl(0x21b7ca0,0x21bdcb8),ITCM+symbols['candy_gate'])
    hook(93,0x21cb9e6,bytes.fromhex('ecf707fe'),ITCM+symbols['capture_gate'])
    hook(10,0x216ebbc,bytes.fromhex('00f0b0f9'),ITCM+symbols['release_gate'])
    hook(21,0x21aa418,bytes.fromhex('fff7eef8'),ITCM+symbols['wild_hook'])
    hook(223,0x21b9df8,bytes.fromhex('90f626ec'),ITCM+symbols['starter_sprite'])
    # Restore a runtime species-name tag, rather than a fixed species/type string.
    s,e=narc_members(rom,'a/0/0/3')[430]
    sec=s+u32(rom,s+12)
    for i,n in ([(16,27),(17,25),(18,28)] if clean else [(16,31),(17,31),(18,29)]):
        off,nn,flags=struct.unpack_from('<IHH',rom,sec+4+i*8)
        require(n==nn and sec+off+2*n<=e,'Starter label mismatch')
        pos=sec+off
        key=u16(rom,pos+2*(n-1))^65535
        words=[0xf000,0xbe02,0]+list(map(ord,'Random' if language=='en' else ('Zufallsmon' if clean else 'Zufalls-Pokémon')))+[0xfffe,0xf000,0xbe02,0,0xf000,0x0101,1,1,0xffff]
        require(len(words)<=n,'Starter label overflow')
        words += [65535]*(n-len(words))
        for j in range(n-1,-1,-1):
            struct.pack_into('<H',rom,pos+2*j,words[j]^key)
            key=((key>>3)|(key<<13))&65535

    patch_messages(rom, clean, language)
    enable_hms(rom)
    struct.pack_into('<H',rom,0x15e,crc16(rom[:0x15e]))
    with dest.open('xb') as f: f.write(rom)
    print('Created',dest,'SHA256',hashlib.sha256(rom).hexdigest(),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('source',type=pathlib.Path); p.add_argument('destination',type=pathlib.Path); p.add_argument('blz_tools',type=pathlib.Path)
    p.add_argument("--messages", choices=("de","en"),default="de",help="Language of the new mod messages; the original game remains German")
    args=p.parse_args(); patch(args.source,args.destination,args.blz_tools,args.messages)
