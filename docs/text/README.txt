TEXT HANDOFF FOR FABLE / WORKER 3 - 2026-11-19

Six dialogue files. One physical line = one text box.
Split each line on | for its 1-3 display rows. Each row is at most
28 ASCII characters, including spaces and punctuation. The delimiter
is not displayed. Do not word-wrap the complete physical line again.
Speaker labels and scene IDs belong in the engine's separate fields.
README.txt and sources.txt are integration notes, NOT dialogue.

BOX ORDER (1-based physical line numbers)
akhir.txt: Akhir speaks throughout.
  1 greeting; 2 heal offer; 3 success AFTER full-party healing.
  4 main choices; 5 learn-healing choices; 6 Mend description;
  7 Kind Light description; 8 learner eligibility; 9 already learned;
  10 optional wisdom introduction; 11-22 twelve independent gossip boxes.
  UI: the slash-separated choices in boxes 4-5 are separate options,
  not one action. Keep Back in the learning submenu. Healing is free.
  Teach to Waterys or a Priest. Mend/Kind Light are proposed spell text;
  connect only to implemented actions. No prices or healing amounts set.
  Gossip is optional, independent of healing/learning and has no fee.
  Quoted phrases are exact contiguous excerpts, not whole-verse claims.
  Keep references visible. Translation/source details are in sources.txt.

deified.txt: Deified speaks throughout.
  1-2 greeting; 3-5 lesson; 6 choice; 7 AFTER learning; 8 repeat greeting.
  Sunder is a six-enemy-turn forced-target status on one enemy.
  Each enemy turn decrements it. No threat totals or threat mechanics.
  This is Deified's taught skill, NOT an automatic Gamersnacks behavior.

meril.txt: Meril speaks throughout, including item descriptions.
  1-3 greeting/use rules; 4 browse choice; 5 purchase confirmation;
  6 AFTER purchase; 7 insufficient coins; 8 full bag; 9-14 six items.
  Every spoken R/r is written W/w. Proper speaker metadata remains
  Meril Mogwagsmith. Do not run the substitution on other NPCs.
  Item keys for 9-14: Intellect, Spirit, Attack Power, Stamina, Agility, Luck.
  Spoken spellings include Spiwit and Attack Powew; UI keys may stay normal.
  Proposed effects in that order: magic damage, healing amount, weapon
  damage, damage reduction, dodge chance, critical-hit chance.
  Each is a consumed item with a four-battle-turn boost. Amounts/prices,
  stacking and turn accounting belong to W3's implementation; align text
  before exposing any effect the engine does not yet support.

companions.txt:
  1-3 Waterys join scene; 4-9 her six independent banter boxes.
  10-12 Gamersnacks join scene; 13-18 his six independent banter boxes.
  19 Waterys -> 20 Gamersnacks -> 21 Waterys -> 22 Gamersnacks:
  one four-box conversation, not four unrelated random lines.
  Waterys is Higher Priestess, healer, kind/funny/powerful, purple robe.
  Gamersnacks is a sturdy DPS with more HP, armor/headband, Crunchblade,
  chip pouch and Snack Break self-heal. No automatic taunt or threat math.
  His visual brief remains a white man in original SNES-style warrior gear.
  These are fictional in-game lines, not biographies of Audrey or friends.
  The dog remains a follower. No legacy quest finale spoilers are added.

snowstorm.txt: eight independent Future villain/broadcast boxes.
  Speaker: Snowstorm Entertainment. Original corporate parody only.

signs.txt: 1-8 Past, 9-16 Present, 17-24 Future.
  Each set follows A town, B forest, C ruins/temple, D cave, E dungeon,
  F shrine, G coast, H portal/gate. Letter labels stay placeholders.
  Present H is the existing Time Portal Hub, reached from Town A;
  this text does not require an extra Present overworld entrance.
  Future E uses Audrey's Snowstorm Tower story direction.

Text-only delivery. No source, generator, build, test or ROM files edited.
Fable hands this package over; Picky does not message Worker 3.
