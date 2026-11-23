# Story bible: the Coldmountain chain

Rules: no invented facts about the real friends. Only what is in the quest text/notes. Gaps are marked [AUDREY DECIDES]. Place names are original stand-ins (see script/coldmountain-cuts.md).

## Cast (only what the text supports)
| Who | What we know | Looks in the game |
|---|---|---|
| Higher Priestess Waterys | quest giver and ender; says "I was standing right here" | placeholder purple robe [AUDREY DECIDES] |
| Coldmountain | a dog who keeps leaving; in the finale appears as a dwarf and says they'll be back "in a little bit" | dog coats: brown / white / gold; stout placeholder dwarf |
| The two Drazkuls ("Draz") | appear at the finale, say "We're- / -here." | two cloaked placeholders [AUDREY DECIDES] |
| The player | speaks short lines (never gets invented opinions) | 4 classes |
Nothing else (history, powers, relationships) is stated about anyone.

## Chain order
| # | Quest | Giver / ender | Steps | Hub hook |
|---|---|---|---|---|
| 1 | 59000 Coldmountain Takes a Walk | Waterys / Waterys | take the whistle, visit 4 dungeon entrances (Cinder Halls, Black Perch, Vine Gate, Sand Temple) with the dog, return, pick a coat | Waterys in the hub; each stop is a map off the hub's east side [not in slice yet] |
| 2 | 59001 Coldmountain Left Again | Waterys / Waterys | whistle again, Emerald Grove (vine gate, fight, stop), Sand Ruins finale, return | in slice |

## Scenes of 59001 (the slice)
| Scene | Where | Order of speech | Result |
|---|---|---|---|
| `q59001_a/b/c` | Hub, at Waterys | Waterys and You trade short lines | whistle taken, dog follows |
| `gate_<class>` | Emerald Grove, vine gate | You | gate opens |
| battle | Emerald Grove | Soggy Mossling blocks the path | win, mossling rolls away |
| `grove_clue` | Emerald Grove viewpoint (sparkle) | Coldmountain | "Emerald Grove: 1/1", next stop clue |
| `ruins_arrive` | Sand Ruins | system | the Drazkuls are visible ahead |
| `finale` | Sand Ruins | Coldmountain, You, Coldmountain, Drazkul, Drazkul | dog turns into the dwarf; quest step done |
| `q59001_turnin` | Hub | You, Waterys, You, Waterys, You, Waterys | pick a coat, end card |
Secrets that stay hidden until the finale: Coldmountain becoming a dwarf, the two Drazkuls, Coldmountain staying, and the "We're- / -here." joke. The ROM keeps them off screen until the Sand Ruins.

## Hooks to the future
- Hub signs say more chains are coming. Each new chain = a new gate on the hub's edge, a new zone, one class step, one fight, one story stop, one reward.
- The reward dog follows the player in later chains (coat saved in SRAM).
- The Jazz questline is unfinished and is skipped on purpose.
- [AUDREY DECIDES] the finale: see docs/design.md.

## Phase 3 decisions (Audrey, Nov 19)
- **Waterys Island crossed with a time-travel RPG** (genre idea only; nothing copied from any game): one island in three eras, Past / Present / Future, joined by a Time Portal Hub that opens from a humming door in the Present town.
- **Tone**: cozy-funny start, dark middle, epic finale.
- **Villain: Snowstorm Entertainment**, an evil game company (parody stand-in; never the real company's name). It buys the island and ruins its Future: the Future overworld is frozen and locked down, with fences, metal roads and its corporate **Snowstorm Tower** (Future dungeon E). Its signs and broadcasts are corporate parody only (docs/text/snowstorm.txt).
- **Companions** (party of up to three):
  1. **Higher Priestess Waterys** (Audrey's own character; purple robe): the **healer**. Kind, funny and powerful. She joins in Town A once Coldmountain is home (quest 59001 turned in). In battle: Tea Time heals whoever is lowest, else Holy Splash.
  2. **Gamersnacks** (Audrey's friend): a sturdy fighter, more HP, headband and warrior gear, the Crunchblade and a chip pouch (Snack Break heals himself). Waits at Coast G (Present). Placeholder look; Audrey may change the kit.
  Their lines come from docs/text/companions.txt (Picky). They are fictional in-game lines, not biographies.
- **The dog (Coldmountain) still follows the hero.**
- Every place name is a placeholder letter (Town A, Forest B...). See docs/world-map.md. [AUDREY NAMES THEM]
- Staged for later (text written, systems not built yet): Akhir (healer/teacher), Deified (teaches Sunder), Meril Mogwagsmith (shop). See docs/text/README.txt.

## Phase 4 additions (W3, Nov 19)
- New ORIGINAL placeholder townsfolk (not real people): **Foreman Tuck** (mine quest), **Mabel** (Tea House), **Brindle** (smith), **Pip** (hint kid), and the villain machine **Drill Foreman** (Snowstorm Entertainment). Their lines are in script/phase4.txt; Audrey may rename or rewrite them.
- Real friends speak only Picky's/Audrey's lines: Akhir (Shrine F), Deified (Ruins C), Meril (Town A, by the pond), Gamersnacks and Waterys (join scenes + banter from Start > Talk). Story moments around them are System narration only.
- First Snowstorm hint: a memo from the Drill Foreman ("Acquisitions Dept. Target: this island. Step 1: drain the time crystal...") and the Time Crystal that powers the portal door.

## Phase 6: the Future (W3, Nov 20). A first draft for Audrey to rewrite ("I'll make changes to lore later")
- **All the Future text is in docs/text/future-town.txt, future-quests.txt and future-tower.txt** (same format as script/*.txt). docs/text/future-index.md lists every scene, its file:line and when it shows up.
- **Real friends**: no new spoken lines for Waterys, Gamersnacks, Coldmountain, Akhir, Deified or Meril. When they learn a skill, only System narration says so. The loudspeaker plays Picky's Snowstorm broadcasts (docs/text/snowstorm.txt), and the signs come from docs/text/signs.txt.
- **New ORIGINAL placeholder characters** (not real people; Audrey may rename or rewrite them):
  - Pip: the Present's hint kid, grown old; leads the resistance and gives the main quest.
  - Nell: a salvage trader (gear and supplies).
  - Brindle: the Present's smith, now old; his forge is cold until the Hearth is lit. He gives a gift and teaches Mega Crunch.
  - Dot: a kid who has never seen grass. Called Brindle's grandkid in the text.
  - Gus: a former Snowstorm intern who gives boss tips.
  - Tilly: runs the Warming Hut (free rest). Her grandma ran a tea house, i.e. Mabel.
  - Wade: a fisher on the frozen coast.
  - The Front Desk Bot.
  - Villains: the Frost Overseer, the Season Golem, the HR Shade, and **VP Frostbyte** (a Snowstorm vice president; phase 2 = the Q4 Mech, "Frostbyte EX").
- **Story beats**:
  1. Snowstorm bought the island and froze it ("live service").
  2. The Hearth (the town furnace) lost its Heat Coil, and the Frost Overseer has it.
  3. The island's records are behind a paywall, guarded by the Season Golem. They say HR keeps the Executive Keycard in Ice Cave D. A carving shows the Snowstorm snowflake on the island long ago.
  4. The HR Shade drops the keycard.
  5. In the tower: the keycard gate, two switches, a password ("SYNERGY", on a sticky note) and the boardroom.
  6. VP Frostbyte: "We were here FIRST... This started long ago. In the Past." The charter says "SITE 0: this island, in the PAST. Plant the first seed."
  7. The sun comes out, and a sealed door opens in the Past's Deep Hollow E: "SITE 0. ACQUIRE IN 1000 YEARS."
- **Hooks for the Past phase**:
  - The SITE 0 room in Deep Hollow E (flag SITE0).
  - The snowflake carving.
  - Who planted "the first seed" [AUDREY DECIDES].

## Phase 7: the Past (W3, Nov 20). A first draft for Audrey to rewrite
- **All the Past text is in docs/text/past-village.txt, past-quests.txt and past-hollow.txt** (same format as the Future
  files). docs/text/past-index.md lists every scene, its file:line and when it shows up.
- **Real friends**: no new spoken lines for Waterys, Gamersnacks, Coldmountain, Akhir, Deified or Meril. When they learn a
  skill, System narration says so. The ties to the Present cast are System narration or objects only:
  - **Coldmountain**: muddy pawprints in Old Forest B "look a lot like Coldmountain's", and a stone dog in Village A
    called THE WANDERER ("Always leaves. Always comes back."). Nothing is said about who or what it is [AUDREY DECIDES].
  - **Waterys's order**: Temple C is the Sun Temple of "the first priestesses of this island"; Keeper Ysolde says she
    has "a feeling our order will last a long, long time". Waterys reads the old prayer on the altar and learns
    Sanctuary (System line). Whether this is really the start of her order: [AUDREY DECIDES].
  - **Deified**: the stance carving in Temple C shows "the stance Deified taught you for Sunder... with a sunrise behind
    it"; the hero learns Dawn Strike from it (needs Sunder).
  - **Akhir**: the Past's Shrine F is brand new; a stone there says "In your own time, this is where Akhir heals and
    teaches" (a fact already in the game).
- **New ORIGINAL placeholder characters** (not real people; Audrey may rename or rewrite them):
  - Elder Rowan: Village A's elder, Wren's grandpa. He signed "the first deal" and gives the main quest.
  - Fenna (market stall), Moss (an old woman who keeps the village fire: free rest), Bram (the cook: teaches
    Gamersnacks Picnic Feast), Wren (a kid), Tamsin (a boat builder).
  - Keeper Ysolde: keeper of the sun flame in Temple C.
  - Villains: Thornhorn (a boar with ice thorns), First Mate Grudge (a walrus "accountant" on the white ship), the
    Frost Wraith, the Riddle Stone (not a villain: the roots' voice), and **Founder Frost** ("Mister Frost").
- **Story beats** (the origin of the frozen Future):
  1. Last month a man in a white fur coat came on a big white ship: Mister Frost. His deal: "Sign, and never be cold
     again." Elder Rowan signed for the village and gave him the land under the hill (Deep Hollow) for 1000 years.
  2. Since then the deal hurts the island: ice thorns in the old forest, his crew counting everything at the cove, a
     cold shadow drinking the temple's sun flame. He split the contract into three Pact Shards for his three guards.
  3. The ship's log: "DAY 1: Founded the company. First asset: one island. First deal: signed. DAY 2: The time door
     works. Plant the seed in the PAST... Mister Frost = our Founder."
  4. The three shards make the First Contract; it opens the Contract Door in the SITE 0 room under the hill.
  5. Below: the Root Halls (the roots are "tired of being cold") and the Seed Chamber with the Winter Root, the frozen
     seed that, in 1000 years, freezes the island.
  6. Founder Frost: "I'm from the FUTURE. I founded Snowstorm there. Then I came back here to plant that seed."
     Phase 2: he leaps into the seed (the Winter Root). After the fight the seed cracks.
  7. He escapes through "a door of cold light" to the PRESENT: "That's where we close the deal." The contract melts in
     Rowan's hands; the portal door in Town A hums, "loud and cold". To be continued: the final act needs all three eras.
- **Hooks for the final act**: Founder Frost is loose in the Present; Snowstorm "is in every era"; the Present's Time
  Crystal / portal door (the Drill Foreman's memo: "Step 1: drain the time crystal"). [AUDREY DECIDES] the rest.
