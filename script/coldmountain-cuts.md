# Coldmountain script: what was kept / cut (Audrey approves)

Source: live-state snapshots + drafts in `~/quests/notes/chatgpt-drafts/` (records 063, 064, 077, the "AQ20 finale" preserved lines, and the "Final Polish" starter dialogue Audrey said to use EXACTLY).
Box limit: 3 lines x 26 chars, 6 boxes per scene. Every name that comes from a Blizzard game is swapped for an **original stand-in** (table at the bottom). **Live DB text was NOT checked** (read-only DB access was refused in this session), so the drafts are the source. If the live text differs, tell me and I'll re-fit it.

## Quest 59000 "Coldmountain Takes a Walk"  (scenes `q59000_offer`, `q59000_turnin`; script only, not in the ROM yet)
| Original | Result | Why |
|---|---|---|
| "My friend Coldmountain needs help!" | kept | the "why" |
| "Coldmountain followed a promising smell into four raid instances." | kept, "raid instances" -> "big dungeons" | Blizzard term |
| "no owner, no explanation, and rather high expectations for his next walk" | kept, "rather" -> "big" | length |
| "Take this whistle ... Molten Core, Blackwing Lair, Zul'Gurub, and the Temple of Ahn'Qiraj. Keep him summoned. Then bring him back to me." | shortened; the four place names are dropped from the box (they live in the zone list) | Blizzard names + 3-line limit |
| "No fetching. Especially anything on fire." | kept | joke |
| Objectives text | cut | quest log, not dialogue |
| "Four raids, and he still cannot find his own front door." | kept ("raids" -> "dungeons") | joke |
| "At least you brought him back." | kept | |
| older version: "I believe he has chosen you. Pick a coat..., try a shorter walk tomorrow." | "Pick a coat you can find in a crowd." kept, rest cut | the newer live text has no "shorter walk" line |
| Old version giver "Orphan Matron Nightingale" | dropped | Blizzard NPC; the newer text has Higher Priestess Waterys |

## Quest 59001 "Coldmountain Left Again"  (scenes `q59001_a/b/c`, `grove_clue`, `finale`, `q59001_turnin`; all in the ROM)
| Original | Result | Why |
|---|---|---|
| Starter dialogue, 17 exchanges ("Coldmountain left again." ... "Of course he did." "Take the whistle.") | all kept in order, split into 3 scenes of 6/6/5 boxes | 6-box limit |
| "Where did he go this time? / Hyjal. / Why? / He wants to see the Emerald Sanctum." | merged into "The Emerald Grove. He wants to see it." (the player's "Why?" is cut) | Hyjal / Sanctum are Blizzard names; saves a box |
| "That's surprisingly specific." / "He left a note." | kept | jokes |
| Objective "Take Coldmountain sightseeing at the Emerald Sanctum in Hyjal." | cut (shown as "Emerald Grove: 1/1") | quest log |
| Clue "The next line points to the entrance to the Ruins of Ahn'Qiraj, beyond the Gates." | "...points to the Sand Ruins, beyond the Gates." | Blizzard name |
| Finale: "Tell Waterys I'll be there in a little bit." / "Dude, are you sure?" / "Yeah. See? Draz is here." / "We're—" / "—here." | kept word for word | Audrey: preserve |
| Completion: "You: Coldmountain said he'll be back in a little bit. / Waterys: You left him there? / You: Draz is with him. / Waterys: Which one? / You: Both. / Waterys: ... / Fine." | kept, 6 boxes | the "Both." joke |
| Newer prose rewrite ("You left him there. With both Drazkuls...") | NOT used | it is a ChatGPT cleanup proposal; the screenplay version is the one in the live-state snapshot. **[AUDREY DECIDES] which one is live.** |
| Gossip 59024 "Hyjal isn't a twenty-man..." | cut | raid-size joke needs WoW knowledge |

## Slice-only filler (written for the demo, not quest text)
`hub_sign`, `hub_hint`, `hub_done`, `gate_*` (one line per class), `gate_locked`, `stop_grove_obj`, `ruins_arrive`, `end_card`, plus battle messages in code. None of them states a fact about any real friend.

## Place-name stand-ins (all **[AUDREY DECIDES]**)
| In the game | Stand-in used |
|---|---|
| Molten Core | Cinder Halls (not in slice) |
| Blackwing Lair | Black Perch (not in slice) |
| Zul'Gurub | Vine Gate (not in slice) |
| Temple of Ahn'Qiraj | Sand Temple (not in slice) |
| Emerald Sanctum / Hyjal | Emerald Grove |
| Ruins of Ahn'Qiraj / the Gates | Sand Ruins / the Gates |
