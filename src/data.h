/* Waterys Island Quest - phase 4 game design tables (hand-written). All numbers are placeholders [AUDREY DECIDES]. */
/* stat rows: 0 mage, 1 warrior, 2 rogue, 3 priest (the hero's class), 4 Waterys, 5 Gamersnacks */
u8 baseHp[6]={23,30,25,25,24,38};
u8 baseEn[6]={12,6,8,12,14,6};
u8 baseAtk[6]={3,5,4,3,3,5};
u8 baseDef[6]={1,2,1,1,1,2};
/* growth per level in half points */
u8 grHp[6]={7,10,8,8,8,12};
u8 grEn[6]={4,2,3,4,4,2};
u8 grAtk[6]={3,3,3,3,2,3};
u8 grDef[6]={1,2,1,1,1,2};

/* skills. kind: 0 hit one foe, 1 heal one ally, 2 guard self (pow 1 = half damage, 2 = dodge), 3 hit + weaken,
   4 pep an ally (next hit x1.5), 5 heal the party, 6 Sunder (foe must attack the user for 6 of its turns),
   7 hit every foe, 8 heal self, 9 plain Guard, 10 heal the party AND wake up allies who are down (phase 6),
   11 Sanctuary: the whole party takes half damage until the next round (phase 7) */
#define NSKILL 32
#define SK_KIND_H 19
#define SK_MEND_W 18
#define SK_SUNDER 22
#define SK_GUARD 23
/* phase 6: learned in the Future (flags in tools/world.py): Waterys - Holy Flare (the records, Ruins C), Spring Rain
   (HR Shade, Ice Cave D); Gamersnacks - Family Size (Frost Overseer, Forest B), Mega Crunch (Brindle, after the Hearth) */
#define SK_FLARE 24
#define SK_RAIN 25
#define SK_FAMILY 26
#define SK_MEGA 27
/* phase 7: learned in the Past: the hero - Dawn Strike (the stance carving, Temple C); Waterys - Sanctuary (Frost Wraith);
   Gamersnacks - Boulder Crunch (Thornhorn), Picnic Feast (Bram the cook, after Thornhorn) */
#define SK_DAWN 28
#define SK_SANCT 29
#define SK_FEAST 30
#define SK_BOULDER 31
char *skName[NSKILL]={"Spark","Frost Nip","Warm Tea","Big Fizz", "Slam","Shield Up","Battle Cry","Second Wind",
 "Poke Poke","Sneaky Stab","Smoke Puff","Pocket Pie", "Glow","Mend","Pep Talk","Halo Bonk",
 "Holy Splash","Tea Time","Mend","Kind Light", "Crunchblade","Snack Break","Sunder","Guard",
 "Holy Flare","Spring Rain","Family Size","Mega Crunch", "Dawn Strike","Sanctuary","Picnic Feast","Boulder Bash"};
u8 skKind[NSKILL]={0,3,1,7, 0,2,3,8, 0,0,2,8, 0,1,4,0, 0,1,1,5, 0,8,6,9, 7,10,7,0, 0,11,5,3};
u8 skPow[NSKILL]= {6,4,12,7, 7,1,5,12, 7,12,2,10, 5,14,0,10, 5,12,20,10, 7,12,0,0, 8,16,6,18, 22,0,18,16};
u8 skCost[NSKILL]={0,2,3,5, 0,1,2,2, 0,3,2,2, 0,3,2,3, 0,3,4,6, 0,2,1,0, 5,8,4,5, 6,5,6,4};
u8 skMagic[NSKILL]={1,1,0,1, 0,0,0,0, 0,0,0,0, 1,0,0,1, 1,0,0,0, 0,0,0,0, 1,0,0,0, 0,0,0,0};

/* items: 1..3 consumables, 4..9 Meril's Sea Shells (party boost for 4 battle turns), 10..12 Future supplies (phase 6).
   itKind: 1 heal one ally, 2 heal everyone, 3 EN for one ally, 4 Sea Shell, 5 wake up one ally who is down */
#define NITEM 16
#define IT_TEA 1
#define IT_PICNIC 2
#define IT_FIZZ 3
#define IT_SHELL 4
#define IT_COCOA 10
#define IT_SOUP 11
#define IT_REBOOT 12
#define IT_HONEY 13
#define IT_JAM 14
#define IT_WATER 15
char *itName[NITEM]={"","Tea Leaf","Picnic Basket","Fizzy Pop","Intellect Shell","Spirit Shell","Attack Power Shell",
 "Stamina Shell","Agility Shell","Luck Shell","Hot Cocoa","Thermos Soup","Reboot Kit","Honey Cake","Sunberry Jam","Spring Water"};
u8 itPrice[NITEM]={0,6,18,10,12,12,12,12,12,12,20,45,40,32,75,28};
u8 itKind[NITEM]={0,1,2,3,4,4,4,4,4,4,1,2,5,1,2,3};
u8 itAmt[NITEM]={0,25,20,10,0,0,0,0,0,0,45,35,30,70,50,15};
char *itDesc[NITEM]={"","Heals 25 HP (one ally).","Heals 20 HP (everyone).","Restores 10 EN (one ally).",
 "Magic hits +4 (4 turns).","Heals +6 HP (4 turns).","Weapon hits +4 (4 turns).","Take 3 less damage (4 t).",
 "Foes miss more (4 turns).","More mighty hits (4 t).","Heals 45 HP (one ally).","Heals 35 HP (everyone).",
 "Wakes a fallen ally: 30 HP.","Heals 70 HP (one ally).","Heals 50 HP (everyone).","Restores 15 EN (one ally)."};

/* gear: picked up once, worn at once (member 0 hero, 1 Waterys, 2 Gamersnacks; stat 0 attack, 1 defense) */
/* phase 6: 8..15 = Future gear (8-10 and 13 at Nell's / Brindle; the rest in chests). Brindle sells 0..7 only.
   phase 7: 16..23 = Past gear (16-18 at Fenna's stall, the rest in chests); worn bits 16.. live in gearBits2 */
#define NGEAR 24
#define GEAR_FUTURE 8
#define GEAR_PAST 16
#define GEAR_HEADBAND 13
char *gearName[NGEAR]={"Trusty Blade","Tin Vest","Purple Shawl","Crunch Polish","Miner's Helm","Moon Charm","Old Hero Sword","Sturdy Boots",
 "Plasma Edge","Heated Vest","Aurora Charm","Snow Cloak","Jumbo Chip Bag","Fleece Headband","Frost Ward","Overtime Blade",
 "Sunsteel Sword","Bark Mail","Dawn Circlet","Woven Shawl","Old Chip Pouch","Boar Hide Vest","Elder's Charm","First Light"};
u8 gearMem[NGEAR]={0,0,1,2,2,1,0,0, 0,0,1,1,2,2,0,0, 0,0,1,1,2,2,0,0};
u8 gearStat[NGEAR]={0,1,1,0,1,0,0,1, 0,1,0,1,0,1,1,0, 0,1,0,1,0,1,1,0};
u8 gearAmt[NGEAR]={2,2,2,2,2,2,3,1, 4,3,3,3,4,3,2,5, 6,4,5,4,6,4,3,8};
u16 gearPrice[NGEAR]={30,30,30,30,0,0,0,0, 140,120,120,0,0,0,0,0, 260,220,220,0,0,0,0,0};
char *gearDesc[NGEAR]={"Your attack +2.","Your defense +2.","Waterys defense +2.","Gamersnacks attack +2.",
 "Gamersnacks defense +2.","Waterys attack +2.","Your attack +3.","Your defense +1.",
 "Your attack +4.","Your defense +3.","Waterys attack +3.","Waterys defense +3.","Gamersnacks attack +4.",
 "Gamersnacks defense +3.","Your defense +2.","Your attack +5.",
 "Your attack +6.","Your defense +4.","Waterys attack +5.","Waterys defense +4.","Gamersnacks attack +6.",
 "Gamersnacks defense +4.","Your defense +3.","Your attack +8."};
