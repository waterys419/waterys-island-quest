# Waterys Island Quest: design (short, phase 1, WIP)

Cozy and funny, with an epic finale. SNES first, Genesis port later. All art, music, names are original; only Waterys Island's own characters/NPCs/quest stories appear. It stays WIP because the server questlines are WIP.

## Game loop
- **Hub town** ("Waterys Island Square" [AUDREY DECIDES name]): Higher Priestess Waterys hands out quests, signs show what is coming. Walk off the east edge to leave town.
- **One zone per quest chain.** Each zone is a few single-screen maps chained left to right, with a class "gate" puzzle, one fight, and a story stop. The Coldmountain chain = Emerald Grove, then the Sand Ruins (slice), later four more stops for quest 59000.
- **Quest state** is one number per chain (not started / whistle taken / stop done / finale done / turned in). Talking to the giver always shows the right scene.
- **Follower dog**: while the whistle quest is active, Coldmountain (as a dog) trots behind you.

## Turn-based combat
Single enemy, menu of 4 abilities (up/down + A). Energy (EN) pays for abilities; it refills 1 per turn. Kinds: damage, heal, guard, weaken, pep (next hit +50%). Losing is cozy: Waterys's tea heals you and the fight restarts. No game over.

| Class | HP / EN | Abilities (EN cost) |
|---|---|---|
| Mage | 20 / 12 | Spark (0), Frost Nip: weakens foe (2), Warm Tea: heal (3), Big Fizz: big damage (5) |
| Warrior | 32 / 6 | Slam (0), Shield Up: half damage (1), Battle Cry: weakens foe (2), Snack Break: heal (2) |
| Rogue | 24 / 8 | Poke Poke (0), Sneaky Stab (3), Smoke Puff: dodge next hit (2), Pocket Pie: heal (2) |
| Priest | 26 / 12 | Glow (0), Mend: heal (3), Pep Talk: next hit +50% (2), Halo Bonk (3) |

Numbers are placeholders [AUDREY DECIDES] balance and ability names.

## Class-specific quest step (the vine gate in the Emerald Grove)
| Class | How the gate opens |
|---|---|
| Mage | a tiny spark: the vines "have places to be" |
| Warrior | flexes; the vines think it over and move |
| Rogue | finds the knot, pulls one thread |
| Priest | hums a blessing; the vines nod off |

Same result, four jokes. Every future chain gets one such step per class.

## Save system
Battery SRAM, 8 bytes: signature "WQ", version, class, quest state, flags (gate open, foe beaten, dog coat), XOR checksum. Saves automatically at every quest step and after the fight. Title shows CONTINUE only when the record is valid; a corrupted record is ignored (tested).

## Finale idea (epic but cozy) [AUDREY DECIDES]
Not decided. Three options, none uses facts about real friends:
1. **The Great Walkies**: every chain's reward companion joins one huge parade; the final fight is against "The Big Quiet" (a boredom monster) that is beaten by everyone doing their silly thing at once.
2. **Bonfire Summit**: all hub NPCs gather at night; a giant storm cloud ("The Maintenance Window") must be out-cheered; epic music, then a marshmallow credits roll.
3. **Coldmountain's Last Walk**: the chain that started it all: the dog finally leads the player to the one place nobody expected (the hub), where everyone is waiting.
The Pupper Pals' real roles in the finale are Audrey's to write.

## Technical notes
PVSnesLib 4.7.0, Mode 1, LoROM, 256 KB, 2 KB SRAM, no coprocessor. Same tile/OAM upload pattern as Bot Manager. Music/SFX are not in the slice (planned: one tracker song per zone, as in Bot Manager).

## Phase 3: world skeleton and 16-bit art (Nov 19)
- **World**: tools/world.py generates everything from one source: 3 overworlds (64x56 tiles, scrolling) with the same island outline per era, 22 locations (32x28), entrances, X exit pads, the Time Portal Hub, 41 field enemies, signs. It checks every entrance, exit, enemy and sign is reachable with the game's own movement rules before it writes anything. Names are placeholders (docs/world-map.md).
- **Movement/triggers**: walking onto an entrance icon enters; each location's X pad returns you onto that icon (latched, so you can step off in any direction). Diagonal movement no longer corner-slides (that cancelled steps at pillar/shore corners).
- **Battles happen in place** on the field (no battle screen): panels on the overlay layer, party and foe at their field spots. Party of up to 3: hero (your pick), Waterys (auto: heal / Holy Splash), Gamersnacks (auto: Crunchblade / Snack Break). Losing is still cozy.
- **Save v2**: 16 bytes, map + position + party; v1 saves still load.
- **16-bit art pass** (tools/gfx.py, all original, generated in code): 8 BG + 8 sprite palettes with shade ramps; auto-tiled terrain (round tree canopies with trunks, mountain ranges with snow tips, shoreline foam, path rims blending into grass, bricks, shingled roofs, snow, ice, metal); 16x32 characters (3 directions x 2 walk frames) with outlines and light from the top-left; shaded 16x16 creatures, props and entrance icons; bevelled UI box with an HDMA vertical gradient; drop-shadow font; water shimmer by palette cycling; drifting cloud shadows on BG3 (colour math, overworlds only).
- **Hardware**: Mode 1, LoROM SlowROM, no special chips, 256 KB (about 5.5 of 8 banks used), 2 KB SRAM. Map loads are one DMA from ROM. 60 fps with the full party and enemies on screen (sprites written straight into the OAM shadow).

## Phase 4: make it fun to play (Nov 19)
- **Sound** (tools/music.py, original, generated in code): 7 snesmod modules (title, town, overworld, field, dungeon, battle + victory fanfare + game over, boss + fanfare), one 32 KB ROM bank each (banks 9-15). Sound effects (move, confirm, cancel, hit, heal, door, chest, level up) are module 0 of every soundbank and play with spcEffect. Streamed effects (spcPlaySound) were dropped: they could hang snesmod's song load for good.
- **Interaction**: A on anything: NPCs, chests, signs, doors (Tea House door enters), entrance icons, and "look" lines for water, trees, walls, pillars, ice, altars. On the overworld, standing on a place shows its name.
- **Per-area sprite sets**: atlas rows 12-15 (4 KB) and three palettes are swapped in with each map, so NPCs, new enemies, 32x32 mini-bosses and the 48x48 Drill Foreman fit in the OBJ space.
- **Battles**: party of up to 3, each picks an action (skills, Guard, Item, Run); groups of up to 3 foes with targets; XP / levels / gold / drops; gear (smith + chests); Sea Shells = 4-turn party boosts; enemy behaviours (snatch gold, drain, heal a friend, call help, complaint); the Drill Foreman's pattern: drill, wind up, MEGA DRILL (everyone; Guard!), call a drone. Game over -> retry from the last save. The battle panel sits at the top or bottom, away from the fight.
- **Teachers / shops**: Akhir heals for free, teaches Mend / Kind Light (Waterys or a Priest) and shares wisdom; Deified teaches Sunder (6 enemy turns of forced target) to you and Gamersnacks; Meril sells the 6 Sea Shells; Mabel rests + sells consumables; Brindle sells gear.
- **Save v3** (64 bytes): map, position, party levels/XP/HP/EN, flags, chests, gold, gear, items. v1/v2 still load.
- **Present story path**: Coldmountain (slice) -> Waterys joins -> Gull Captain at Coast G -> Gamersnacks joins -> Tuck's mine quest: King Bat (Cave D, lantern), Shade Warden (Shrine F, Warm Ember), Mine E (ice wall, ladder) -> Drill Foreman -> Snowstorm memo + Time Crystal -> the portal door opens. The Start menu always shows the next goal; Pip gives the same hint.
- **Tests**: tests/play.py plays the whole path with a scripted player (path-finding over the map data + real pad input, menus, shops, every fight); tests/gameover.py loses on purpose and retries.

## Phase 5: art and readability (Nov 19)
- **ROM:** 1 MB LoROM (32 banks). Songs stay in banks 9-15.
- **BG tiles:** fixed tiles 0..FIX_TILES-1 (464) hold the two small fonts, the window pieces, the 8x16 dialogue font (UI_BIG0) and the gold name-tag capitals (UI_GOLD0). Every map (and the title) has its own terrain tileset at FIX_TILES..1023 (up to 560 tiles) and its own BG palettes 1-7. `uploadTiles()` loads both with the map, in forced blank.
- **CGRAM safety:**
  - The panel gradient HDMA (channel 6) writes CGADD every 4 lines, even in forced blank. It is switched off ($420C=0) before every CGRAM DMA; `armHdma` turns it back on each frame.
  - `palBusy` stops the NMI's water and flower palette animation from touching CGADD during those DMAs.
- **Palette roles:** tools/terrain.py. P1 nature (canopy 12-15 is darker and bluer than grass 3-6, 2 = cast shadow), P2 shore, P3 earth, P4 frost, P5 town, P6 inside (wall top / wall face / floor / moss, one style per area kind), P7 magic. Palette 0 colours 12-15 = the overworld cloud shadows (BG3 palette 3).
- **Fonts:** tools/font.py, hand-drawn.
  - BIG: 8x16, used for dialogue, choices and battle messages via `textBig`. Capitals are 9 px, x-height 6, descenders 3.
  - SMALL: 8x8, used for menus and the HUD via `text`.
  - Name tags: `nameTag`, gold small capitals.
- **Shadows:** world.py `cellword` passes (north blocker, west blocker) to walkable cells. Tall blockers (walls, houses, mountains) cast a deeper shadow.
- **Before/after shots:** tests/tour.py TAG [core] -> shots/phase5/. Contact sheets: tools/sheet.py.

## Phase 6: the Future (Nov 20)
- **Content.** The Future path is about 30-45 minutes of play (party level 6 to 11).
  - Frozen Town A: 7 people, the Hearth, a loudspeaker, the Warming Hut.
  - Three quests, each ending in a mini-boss with a pattern: the Frost Overseer (scan, then LASER the marked target, then call a drone), the Season Golem (slam, Battle Pass heal +30, warning, SEASON FINALE on everyone) and the HR Shade (draining memo, REVIEW: -3 EN for everyone, call a manager).
  - Snowstorm Tower, 4 floors: keycard gate, two switches, a password terminal, a save crystal, chests.
  - VP Frostbyte, 2 phases in one fight. Phase 1: cost cutting (ends your Sea Shell), call security, Q3 freeze. Phase 2, Frostbyte EX: takeover, charge, Q4 PROJECTION on everyone, layoff laser on the weakest.
  - After the win, you return to a sunny town, and the Past's sealed door opens.
- **Engine** (src/main.c, generated tables in src/world.h):
  - Gates `G`/`J` per map (gateA/gateB = a story flag) and the Past seal `E`.
  - Tile patches: floor words DMA'd over opened gates; the Mine E ice wall uses them too.
  - A stairs table (`Z` ladders, `z` stairs).
  - Boss after-scenes from a table.
  - NPC props with a second look once a flag is set (the lit Hearth, a switch pulled down).
  - Nell's two shops; scrolling item lists; Spring Rain (skill kind 10: heal everyone and revive); the Reboot Kit (item kind 5); items now come from tables (itKind / itAmt).
  - The NPC/chest hitbox is now exactly their tile.
  - A third sprite-set bank (up to 24 sets). The Future maps have their own sets: tower floors 1-3 share one, and the coast and shrine share one.
- **Save**: still v3, 64 bytes. Flags grew to 48 (bytes 53-54), chests to 48 (55-56), and items 10-12 use bytes 57-59. Old saves have zeros there, so they load unchanged. A save standing in a redrawn Future map starts at that map's entrance.
- **Music**:
  - "Frozen Future" (B minor) plays in the Future town and overworld.
  - "Corporate Ladder" (C minor) plays in the tower. It has a faster boss section (order TOWER_BOSS, tempo 150) and its own fanfare (TOWER_WIN).
  - Both songs fit one bank each (banks 16-17).
- **Data / tools**:
  - tools/future.py: the hand-made layouts.
  - tools/world.py: content tables, plus checks that each gate opens in story order using the game's own movement.
  - tools/terrain.py: laser, paywall, stairs, desk, rack, cabinet, carpet, table, seal; the 'office' and 'icecave' palettes.
  - tools/gfx.py: 7 townsfolk, 6 creatures, 10 props, 4 bosses plus the 48x48 Q4 Mech.
  - tools/render_maps.py now renders with the per-map tilesets.
- **Tests**:
  - tests/future.py plays the Present and then the whole Future with real input, for all 4 classes, and on bsnes.
  - tests/audreysave.py continues a copy of Audrey's real save.

## Phase 7: the Past (W3, Nov 20)
- **Story path**: (Future done, SITE 0 carving read) -> Elder Rowan (Village A) -> 3 Pact Shards in any order (Thornhorn,
  Old Forest B; First Mate Grudge, Cove G; Frost Wraith, Temple C) -> Rowan makes the First Contract -> the Contract Door
  (Deep Hollow E) -> B2 Root Halls (Riddle Stone opens roots A; the Old Root Key from the chest opens roots B) -> B3 Seed
  Chamber (save crystal) -> Founder Frost + the Winter Root (2 phases) -> ending in Village A -> "to be continued" card
  (mode 8, Start = keep playing).
- **Boss patterns** (src/main.c enemyAct, behaviours 13-17). Every boss has a warning turn, then a party-wide hit:
  Thornhorn (gore / "paws the ground" / STAMPEDE / calls a thornling), First Mate Grudge (AUDIT takes 5-10 gold / "raises
  the anchor" / ANCHOR DROP / all hands), Frost Wraith (chill drain / "breathes in" / FROST NOVA, -2 EN / calls a wisp),
  Founder Frost (fine print ends your Sea Shell / hires a deckhand or golden pen / HOSTILE TAKEOVER on the weakest), the
  Winter Root (root lash drain / "the seed glows white" / ETERNAL WINTER / thaw theft heals 30).
- **Skills**: Dawn Strike (hero, kind 0, pow 22, 6 EN), Sanctuary (Waterys, new kind 11: the whole party takes half damage
  until the end of the round, 5 EN), Picnic Feast (Gamersnacks, heal party, pow 18, 6 EN), Boulder Bash (Gamersnacks, hit
  + weaken, pow 16, 4 EN). The battle menu shows two columns of 4 and scrolls to the third (< > marks).
- **Items** 13-15: Honey Cake (70 HP), Sunberry Jam (50 HP everyone), Spring Water (15 EN). **Gear** 16-23 (gearBits2):
  Sunsteel Sword, Bark Mail, Dawn Circlet (Fenna); Woven Shawl, Old Chip Pouch, Boar Hide Vest, Elder's Charm, First Light
  (chests).
- **Levels**: the Past takes the party from about Lv 11 to Lv 16 (needXp = 8 + 4 lv^2, the same curve as before).
- **Save**: still v3 + a checked extension block at bytes 64..127 ('P', 7, flags 48..71, gearBits2, items 13..15, xor).
  Old saves have no block and load with it empty; older ROMs ignore it.
- **Engine**: up to 40 maps (33 used), 3 location tile blobs, up to 32 sprite sets (4 banks), up to 10 NPCs per map,
  72 flags. The dialogue text moved from C string literals to build/script.asm (tools/mkscript.py): 816-tcc keeps all
  string literals in one .rodata section, which must fit one 32 KB bank; the text alone was ~33 KB. The pointer table D is
  now in ROM (it used to be copied to RAM: ~17 KB of RAM freed).
- **Music**: "Old Island" (D dorian: the Past overworld and Village A) and "Roots of Winter" (F# minor: Deep Hollow E,
  B2, B3; order HOLLOW_BOSS = the Founder fight, HOLLOW_WIN = its fanfare). Past mini-bosses use the boss theme.

## Music direction (Audrey, Nov 23 2026)
Boss and big-moment themes should feel like E.S. Posthumus (epic cinematic: choir-like pads, big taiko-style drums, driving strings, a brooding build into a huge hit). Use that as a STYLE reference only: write original melodies, never copy or imitate a specific track. Good fits: the boss themes (Drill Foreman, VP Frostbyte, the Deep Hollow boss), the time-portal reveal, and the finale.

## Music v2: cinematic (W3, Nov 23)
- **What**: all 12 songs rebuilt in tools/music.py with new instruments from tools/instruments.py (synthesized, no recorded
  samples). New themes: title "Waterys Rising" (D minor), battle "Clash on the Shore" (A minor), boss "Iron Choir"
  (D minor; the Drill Foreman and the other bosses), "Q4 Projection" (C minor, VP Frostbyte, order TOWER_BOSS), "Eternal
  Winter" (F# minor, Founder Frost, order HOLLOW_BOSS), the victory fanfare (D major), and a new module epic.it: "The Door
  in Time" (the time-portal reveal: brooding build, a breath, a huge hit on D major, then a calm loop) and "To Be
  Continued" (order EPIC_FINALE, the finale card). The places keep their melodies, re-orchestrated in the same style
  (town warm, Present adventurous, Future cold/metal, Past ancient, dungeon tense).
- **Instruments**: choir "aah"/"ooh" (3 voices a few cents apart), whole choir chords on one SNES voice (minor and major,
  just intonation), strings and low strings with the sub octave built in (ostinato + bass on one voice), brass and brass
  power chords, horn and flute with a slow vibrato, harp, celesta, a cold synth pad, taiko (8 kHz), hand drum,
  orchestral snare, shaker, cymbal, anvil. Every looped sample holds whole cycles of every voice (seamless BRR loops).
- **Voices**: music on channels 0-5 (lead, counter/brass, ostinato/bass, choir, low drums, high drums); 6-7 stay free for
  sound effects. **Echo**: a snesmod [[SNESMOD]] song message (itlib Song.echo): EDL 4-5 (64-80 ms, 8-10 KB of sound RAM),
  feedback 48-58, a low-pass FIR, on the lead, counter and choir (+ drums in the big halls). itlib also writes
  volume-only events (Song.vol) for swells and fades.
- **Limits**: every soundbank (effects module + song) fits its 32 KB ROM bank (largest: hollow 32,028 bytes) and leaves
  at least 17 KB of sound RAM free with the echo buffer. Banks 9-19 as before; epic.it is in bank 24 (20-23 hold
  tilesets/script).
- **Game**: playSong(SONG_EPIC) when the portal opens (scene S_PORTAL_OPEN; the hub song follows on arrival), and
  playSong(SONG_EPIC)+playOrder(EPIC_FINALE) on the "to be continued" card; leaving the card plays the area song again.
- **Previews / tests**: tools/music_preview.py records every track from the real ROM (bsnes accuracy) into
  shots/music/*.wav (not in git: ~95 MB). tests/music.py plays every song and jingle with sound effects on top, then
  switches songs every 12 frames, on snes9x and bsnes. Both use a test-only RAM hook in src/main.c (jbSong, jbOrder,
  jbSfx), which the game never sets.

