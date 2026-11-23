/* WATERYS ISLAND QUEST - SNES (WIP). Original art/text/music only.
 * PVSnesLib 4.7.0 / Mode 1 / NTSC Slow LoROM 512 KB, no special chips.
 * Phase 3: three eras of one island, a scrolling overworld per era, locations from tools/world.py, battles in place.
 * Phase 4: music + sound effects (snesmod, tools/music.py), NPCs / chests / doors / shops / teachers, per-area sprite
 * sets, a party of 3 that picks its own actions, groups of up to 3 foes, XP / levels / gold / drops / gear, Sea Shell
 * boosts, mini-bosses and the Drill Foreman, game over -> retry from the last save, save v3, the Present story path.
 * Phase 6: the Future story path (Frozen Town A, 3 quests with mini-boss patterns, Snowstorm Tower: 4 floors, gates,
 * switches, a password, VP Frostbyte in 2 phases), new skills / items / gear, stairs, tile patches, 48 flags.
 * Phase 7: the Past story path (Village A, 3 quests for the Pact Shards, the First Contract, Deep Hollow E + B2 + B3 with
 * a riddle, a root key and Founder Frost in 2 phases), a 128-byte save (bytes 64..127 = a checked extension block),
 * 72 flags, 24 gear, a "to be continued" card (mode 8).
 * VRAM (words): $0000 BG tiles, $4000 sprites ($5800-$5FFF = the area's sprite set, swapped with the map),
 * $6000 BG2 terrain 64x64, $7000 BG3 cloud tiles, $7800 BG3 map, $7C00 BG1 text/HUD overlay.
 * OBJ palettes: hero = its class palette (0..3), the other three class slots hold the area set's own palettes. */
#include <snes.h>
#include <string.h>
#include "script.h"
#include "world.h"
#include "music/music.h"
#include "data.h"
extern char bg_tiles,bg_tiles_end,bg_palette,bg_palette_end,obj_tiles,obj_tiles_end,obj_palette,obj_palette_end;
extern char bg3_tiles,bg3_tiles_end,bg3_map,bg3_map_end;
extern char ow_maps,loc_maps,ow_tiles,loc_tiles0,loc_tiles1,loc_tiles2,sprsets0,sprsets1,sprsets2,sprsets3,sprpals;
extern char SB_TITLE__,SB_TOWN__,SB_WORLD__,SB_FIELD__,SB_DUNGEON__,SB_BATTLE__,SB_BOSS__,SB_FUTURE__,SB_TOWER__,SB_PAST__,SB_HOLLOW__,SB_EPIC__;
u16 screen[1024];
volatile u8 ready,palBusy;   /* palBusy: a CGRAM DMA is running in the main loop; the NMI must not touch CGADD */
u16 tick,keys,pressed,previous,mode,cls,qstate,mapId,px,py,face,moving,coat,gateOpen,foeDown,hasSave;
u16 dBase,dN,dI,dChars,dAct,dlg,sel,flash,rng=4321,finaleShown,fightWins,dogx,dogy,ending;
u16 camx,camy,lastTrig,hasW,hasG,actor,bg2on,saveVer,mapLoads,ex0,ey0,extOk,sanct;
u16 hx[32],hy[32],hhead,mapShift,ovlKey,cloudsOn,cyc,cycPhase,patchWord,fcyc,fphase;
u8 mFoe[8],nmFoe,mSign[6],nmSign,mEnt[8],nmEnt,mNpc[10],nmNpc,mChest[8],nmChest,mBoss;
u8 foeDead[NFOE];
u8 saveData[128];
u8 hdmaTab[300];
char msg1[30],msg2[30],tmp[8];
char *mapData;
char *clsName[]={"MAGE","WARRIOR","ROGUE","PRIEST"};
char *clsDesc[]={"Sparks, tea and big fizz.","Hits hard. Snacks often.","Sneaky and very fast.","Glows. Mends. Bonks."};
char *coatName[]={"Cozy Brown","Snowy White","Sunset Gold"};
#define CH_WATERYS 4
#define CH_GAMER 5
/* ---- party / progress ---- */
u8 lv[3],guardM[3],pepM[3];
u16 xp[3],php[3],pen[3],gold,gearBits,gearBits2,wisdomIdx,banterIdx;
u8 inv[NITEM],flags[NFLAGBYTES],chestOpen[6];
u16 spkIdx,itemTop,cUi=0xffff,cA,cB,cC,cD,cE;
u8 freePal[3];
/* ---- sound ---- */
u8 *songBank[NSONGS];
u16 song=0xffff,songLoads,songLoadFrames,sfxCount,lastSfx,doorPending;
u16 jbSong=0xffff,jbOrder,jbSfx;   /* preview/test hook: tools/music_preview.py and tests/music.py write these in the emulator to play any song/order/effect (the game never sets them) */
/* ---- ui ---- */
u16 ui,choiceId,choiceSel,choiceAct,menuSel,menuSub,shopType,shopN,shopSel,itemSel,itemN,tgtSel,useItem;
u8 shopIds[8],itemIds[NITEM];
u16 dyn;char dynS[20],dynL0[30],dynL1[30],dynL2[30];
u16 pendBoss,runCool,overMsg;
char g1[30],g2[30];
/* ---- battle ---- */
u8 eT[3],eSunT[3],eSunBy[3],eWeak[3],eMark[3];
u16 bPhase;
u16 bpTop,eHp[3],ne,bossIdx,bTurn,bstate,bAfter,ei,curSk,menuN,shellK,shellT,winStep,lvCheck,gainXp,gainGold,dropIt,ePoint,eslot,eFlash;
u8 menuList[10];
s16 eX[3],eY[3];

/* =================================================================== small helpers */
u16 random(void){rng^=rng<<7;rng^=rng>>9;rng^=rng<<8;return rng;}
u8 bitm[8]={1,2,4,8,16,32,64,128};   /* phase 6: no variable shifts (slow on the 65816) */
u16 flag(u16 f){if(f>=NFLAG)return 0;return (flags[f>>3]&bitm[f&7])!=0;}
#define SC(n,a) startScene(S_##n,N_##n,a)
void setFlag(u16 f){flags[f>>3]|=bitm[f&7];}
/* phase 7: gear 0..15 in gearBits, 16..23 in gearBits2 */
u16 bit16[16]={1,2,4,8,16,32,64,128,256,512,1024,2048,4096,8192,16384,32768};
u16 hasGear(u16 i){if(i<16)return (gearBits&bit16[i])!=0;return (gearBits2&bit16[i-16])!=0;}
void giveGear(u16 i){if(i<16)gearBits|=bit16[i];else gearBits2|=bit16[i-16];}
u16 shards(void){return flag(F_THORNHORN)+flag(F_GRUDGE)+flag(F_WRAITH);}
u16 inParty(u16 m){return m==0||(m==1&&hasW)||(m==2&&hasG);}
u16 kOf(u16 m){return m==0?cls:(m==1?4:5);}
u16 gearSum(u16 m,u16 st){u16 i,s=0;for(i=0;i<NGEAR;i++)if(gearMem[i]==m&&gearStat[i]==st&&hasGear(i))s+=gearAmt[i];return s;}
u16 mhpOf(u16 m){u16 k=kOf(m);return baseHp[k]+grHp[k]*(lv[m]-1)/2;}
u16 menOf(u16 m){u16 k=kOf(m);return baseEn[k]+grEn[k]*(lv[m]-1)/2;}
u16 atkOf(u16 m){u16 k=kOf(m);return baseAtk[k]+grAtk[k]*(lv[m]-1)/2+gearSum(m,0);}
u16 defOf(u16 m){u16 k=kOf(m);return baseDef[k]+grDef[k]*(lv[m]-1)/2+gearSum(m,1);}
u16 needXp(u16 m){return 8+lv[m]*lv[m]*4;}
char *memName(u16 m){return m==0?clsName[cls]:(m==1?"WATERYS":"GAMERSNACKS");}
void healAll(void){u16 m;for(m=0;m<3;m++){php[m]=mhpOf(m);pen[m]=menOf(m);}}
u16 slen(char *s){u16 n=0;while(s[n])n++;return n;}
void cat(char *d,char *s){strcpy(d+slen(d),s);}
void numTxt(char *d,u16 n){
    u16 i=0;
    if(n>=1000){d[i++]='0'+n/1000;n%=1000;d[i++]='0'+n/100;n%=100;d[i++]='0'+n/10;}
    else if(n>=100){d[i++]='0'+n/100;n%=100;d[i++]='0'+n/10;}
    else if(n>=10)d[i++]='0'+n/10;
    d[i++]='0'+n%10;d[i]=0;
}
void catNum(char *d,u16 n){char b[8];numTxt(b,n);cat(d,b);}
/* =================================================================== sound */
/* Sound effects live in every soundbank as module 0 ("effects", tools/music.py): after a song load they are copied
   into sound RAM with spcLoadEffect and played with spcEffect, a plain queued message. (Streamed effects via
   spcPlaySound could stall snesmod's song-load handshake for good: tests/play.py hung after a level-up jingle.) */
void playSong(u16 s){
    u16 t=snes_vblank_count,j;
    if(s==song)return;
    spcStop();spcSetBank(songBank[s]);spcLoad(1);
    for(j=0;j<NSFX;j++)spcLoadEffect(j);
    spcPlay(0);spcProcess();
    song=s;songLoads++;songLoadFrames=snes_vblank_count-t;
}
void soundInit(void){
    songBank[0]=(u8*)&SB_TITLE__;songBank[1]=(u8*)&SB_TOWN__;songBank[2]=(u8*)&SB_WORLD__;songBank[3]=(u8*)&SB_FIELD__;
    songBank[4]=(u8*)&SB_DUNGEON__;songBank[5]=(u8*)&SB_BATTLE__;songBank[6]=(u8*)&SB_BOSS__;
    songBank[7]=(u8*)&SB_FUTURE__;songBank[8]=(u8*)&SB_TOWER__;songBank[9]=(u8*)&SB_PAST__;songBank[10]=(u8*)&SB_HOLLOW__;songBank[11]=(u8*)&SB_EPIC__;
    spcBoot();
    playSong(SONG_TITLE);
    spcSetModuleVolume(200);
}
/* jump inside the loaded module (victory fanfare / game over), no load */
void playOrder(u16 pos){spcStop();spcPlay(pos);spcProcess();}
void sfx(u16 k){spcEffect(2,k,13*16+8);sfxCount++;lastSfx=k;}
u16 fieldSong(void){return mapSong[mapId];}

/* =================================================================== maps */
char tileChar(u16 tx,u16 ty){
    char c;
    if(tx>=mapW[mapId]||ty>=mapH[mapId])return mapBorder[mapId];
    c=mapData[(ty<<mapShift)+tx];
    if(mapId==GROVE_ID&&c=='V'&&gateOpen)c='.';
    if(mapId==MINE_ID&&c=='W'&&flag(F_MELTED))c='_';
    if(c=='G'){if(flag(gateA[mapId]))c=gateFloor[mapId];}          /* phase 6 gates (flag 255 = never) */
    else if(c=='J'){if(flag(gateB[mapId]))c=gateFloor[mapId];}
    else if(c=='E'){if(flag(F_EXEC))c=gateFloor[mapId];}
    return c;
}
u16 solidTile(u16 tx,u16 ty){
    if(tx>=mapW[mapId]||ty>=mapH[mapId])return 1;
    return charSolid[tileChar(tx,ty)&127];
}
char *tileData(u16 m){
    char *b=mapTBlob[m]==0?&ow_tiles:(mapTBlob[m]==1?&loc_tiles0:(mapTBlob[m]==2?&loc_tiles1:&loc_tiles2));
    return b+mapTOff[m];
}
void uploadSet(void){
    u16 s=mapSet[mapId],k;
    char *src=s<8?&sprsets0+s*4096:(s<16?&sprsets1+(s-8)*4096:(s<24?&sprsets2+(s-16)*4096:&sprsets3+(s-24)*4096));
    dmaCopyVram((u8*)src,0x5800,4096);
    *(vuint8*)0x420C=0;   /* no panel-gradient HDMA during CGRAM DMA (see uploadTiles) */
    palBusy=1;for(k=0;k<3;k++)dmaCopyCGram((u8*)(&sprpals+s*96+k*32),128+16*freePal[k],32);palBusy=0;
}
/* phase 5: the map's own terrain tileset (tiles FIX_TILES..) and BG palettes 1..7 (forced blank only) */
void uploadTiles(u16 m){
    dmaCopyVram((u8*)tsData(m),FIX_TILES*16,tsLen[m]);
    *(vuint8*)0x420C=0;   /* HDMA ch 6 writes CGADD every 4 lines (even in forced blank): stop it during the CGRAM DMA; armHdma re-enables it */
    palBusy=1;dmaCopyCGram((u8*)(&mappals+m*224),16,224);palBusy=0;
}
void uploadMap(void){
    /* Forced blank: the map's ready-made tile words go from ROM straight to VRAM, then the area's sprite set. */
    u16 y,i;
    setScreenOff();
    dmaCopyVram((u8*)tileData(mapId),0x6000,mapIsOw[mapId]?8192:2048);
    if(mapId==GROVE_ID&&gateOpen){   /* the opened vine gate shows grass */
        patchWord=GRASS_WORD;
        for(y=9;y<16;y++)if(mapData[y*32+15]=='V')dmaCopyVram((u8*)&patchWord,0x6000+y*32+15,2);
    }
    for(i=0;i<NPATCH;i++)if(patchMap[i]==mapId&&flag(patchFlag[i]))dmaCopyVram((u8*)&patchW[i],0x6000+patchY[i]*32+patchX[i],2);   /* opened gates, melted ice, the Past seal */
    uploadSet();
    uploadTiles(mapId);
    setScreenOn();
}
void layer2(u16 on){if(on!=bg2on){bg2on=on;if(on)bgSetEnable(1);else bgSetDisable(1);}}
void clouds(u16 on){
    if(on==cloudsOn)return;
    cloudsOn=on;
    if(on){bgSetEnableSub(2);setColorEffect(0x02,0x82);}   /* sub screen = BG3, main BG2 minus sub */
    else{setColorEffect(0x00,0x00);bgSetDisableSub(2);}
}
void upload(void){
    if(ready){dmaCopyVram((u8*)screen,0x7C00,2048);ready=0;}
    /* flowers twinkle every 20 frames (P1 colours 9 and 11 = CGRAM 25, 27) */
    if(++fcyc>=20&&mode!=0&&!palBusy&&mapFlowers[mapId]){
        u16 c;
        fcyc=0;fphase^=1;
        c=flowerCol[mapId*4+fphase*2];*(vuint8*)0x2121=25;*(vuint8*)0x2122=c&255;*(vuint8*)0x2122=c>>8;
        c=flowerCol[mapId*4+fphase*2+1];*(vuint8*)0x2121=27;*(vuint8*)0x2122=c&255;*(vuint8*)0x2122=c>>8;
    }
    /* water shimmer every 12 frames */
    if(++cyc>=12&&mode!=0&&!palBusy&&mapShimmer[mapId]){
        u16 i,c;
        cyc=0;cycPhase=(cycPhase+1)%3;
        for(i=0;i<3;i++){
            c=waterCol[mapId*3+(i+cycPhase)%3];
            *(vuint8*)0x2121=(i==2)?39:36+i;*(vuint8*)0x2122=c&255;*(vuint8*)0x2122=c>>8;   /* CGADD, CGDATA x2 */
        }
    }
}
/* =================================================================== text overlay */
void tile(u16 x,u16 y,u16 t){if(x<32&&y<28)screen[y*32+x]=t;}
/* fonts: tile = char-32 over the backdrop, char-32+96 on the panel fill (used when the terrain layer shows) */
u16 fontBase(void){return bg2on?64:-32;}
void text(u16 x,u16 y,char *s){u16 *p=screen+y*32+x,f=fontBase();while(*s&&x++<32)*p++=*s++ +f;}
/* phase 5: the 8x16 dialogue font (two tiles per letter) and gold name tags */
void textBigN(u16 x,u16 y,char *s,u16 n){u16 *p=screen+y*32+x,t;while(*s&&n&&x++<32){t=UI_BIG0+((*s++)-32)*2;p[32]=t+1;*p++=t;n--;}}
void textBig(u16 x,u16 y,char *s){textBigN(x,y,s,999);}
void nameTag(u16 x,u16 y,char *s){u16 *p=screen+y*32+x;char c;while((c=*s++)&&x++<32){if(c>='a'&&c<='z')c-=32;if(c>95)c='?';*p++=UI_GOLD0+c-32;}}
void bigCursor(u16 x,u16 y){tile(x,y,UI_BCUR_T);tile(x,y+1,UI_BCUR_B);}
void textN(u16 x,u16 y,u16 n){char b[8];numTxt(b,n);text(x,y,b);}
void rect(u16 x,u16 y,u16 w,u16 h,u16 t){u16 a,b;u16 *p;for(b=y;b<y+h;b++){p=screen+b*32+x;for(a=0;a<w;a++)*p++=t;}}
void panel(u16 x,u16 y,u16 w,u16 h){
    rect(x+1,y+1,w-2,h-2,UI_F);
    rect(x+1,y,w-2,1,UI_T);rect(x+1,y+h-1,w-2,1,UI_B);rect(x,y+1,1,h-2,UI_L);rect(x+w-1,y+1,1,h-2,UI_R);
    tile(x,y,UI_TL);tile(x+w-1,y,UI_TR);tile(x,y+h-1,UI_BL);tile(x+w-1,y+h-1,UI_BR);
}
void clr(void){memset(screen,0,2048);ovlKey=0xffff;}
/* =================================================================== sprites */
u16 oamUsed;
void oamHideUsed(void){u16 i;u8 *o=oamMemory+1;for(i=0;i<oamUsed;i++){*o=0xF0;o+=4;}oamUsed=0;}
u16 palOf(u16 p){return p>=8?freePal[p-8]:p;}
void spr16(u16 slot,s16 x,s16 y,u16 gfx,u16 hf,u16 pal){
    u8 *o;
    if((dlg||ui)&&y+16>160)return;
    if(mode==4&&(bpTop?y<80:y+16>144))return;
    if(x<-15||y<-15||x>=256||y>=224)return;
    if(x<0)return;
    if(mode==2&&mapIsOw[mapId]&&y<22&&x<80)return;   /* nothing over the era banner */
    pal=palOf(pal);
    o=oamMemory+(slot<<2);o[0]=x;o[1]=y;o[2]=gfx;o[3]=(hf<<6)|0x30|(pal<<1)|((gfx>>8)&1);
    if(slot>=oamUsed)oamUsed=slot+1;
}
/* 32x32 = four 16x16 cells (tile g = top-left; +2 right, +32 below) */
void spr32(u16 slot,s16 x,s16 y,u16 g,u16 pal){
    spr16(slot,x,y,g,0,pal);spr16(slot+1,x+16,y,g+2,0,pal);spr16(slot+2,x,y+16,g+32,0,pal);spr16(slot+3,x+16,y+16,g+34,0,pal);
}
u16 foeG(u16 t,u16 fr);
u16 foeP(u16 t);
u16 dogGfx(u16 f);
u16 dogShown(void);
/* 48x48 = nine cells (the Drill Foreman) */
void spr48(u16 slot,s16 x,s16 y,u16 g,u16 pal){
    u16 i,j;
    for(j=0;j<3;j++)for(i=0;i<3;i++)spr16(slot+j*3+i,x+i*16,y+j*16,g+i*2+j*32,0,pal);
}
/* any size: 0 = 16x16 (h-flip f), 1 = 32x32, 2 = 48x48; (x,y) = the 16x16 spot, big sprites grow up and around it */
void sprFoe(u16 slot,s16 x,s16 y,u16 t,u16 fr,u16 f){
    u16 b=foeBig[t];
    if(b==2)spr48(slot,x-16,y-32,foeG(t,fr),foeP(t));
    else if(b==1)spr32(slot,x-8,y-16,foeG(t,fr),foeP(t));
    else spr16(slot,x,y,foeG(t,fr),f,foeP(t));
}
u16 frameOf(u16 dir,u16 step){return (dir==0?0:(dir==1?2:4))+step;}
void chr32(u16 slot,s16 x,s16 y,u16 ch,u16 dir,u16 step){
    u16 g=chrGfx[ch*6+frameOf(dir,step)],hf=dir==3;
    spr16(slot,x,y-16,g,hf,ch);spr16(slot+1,x,y,g+32,hf,ch);
}
s16 sx(u16 x){return (s16)x-(s16)camx;}
s16 sy(u16 y){return (s16)y-(s16)camy;}
u16 foeG(u16 t,u16 fr){u16 i=mapSet[mapId]*NFOETYPE+t;return fr&&setFoeTwo[i]?setFoeGfx1[i]:setFoeGfx[i];}
u16 foeP(u16 t){return setFoePal[mapSet[mapId]*NFOETYPE+t];}
/* =================================================================== save v3 (64 bytes); v1 / v2 still load */
void saveGame(void){
    u16 i,m;u8 s=0;
    memset(saveData,0,128);
    saveData[0]='W';saveData[1]='Q';saveData[2]=3;saveData[3]=cls;saveData[4]=qstate;
    saveData[5]=gateOpen|(foeDown<<1)|(coat<<2)|(hasW<<4)|(hasG<<5);
    saveData[6]=mapId;saveData[7]=px&255;saveData[8]=px>>8;saveData[9]=py&255;saveData[10]=py>>8;
    for(i=0;i<4;i++){saveData[11+i]=flags[i];saveData[15+i]=chestOpen[i];}
    saveData[19]=gold&255;saveData[20]=gold>>8;saveData[21]=gearBits&255;saveData[22]=gearBits>>8;
    for(m=0;m<3;m++){
        saveData[23+m*6]=lv[m];saveData[24+m*6]=xp[m]&255;saveData[25+m*6]=xp[m]>>8;
        saveData[26+m*6]=php[m];saveData[27+m*6]=pen[m];
    }
    for(i=0;i<10;i++)saveData[41+i]=inv[i];
    saveData[51]=wisdomIdx;saveData[52]=banterIdx;
    /* phase 6 (still save v3; old saves have zeros here): flags 32..47, chests 32..47, items 10..12 */
    saveData[53]=flags[4];saveData[54]=flags[5];saveData[55]=chestOpen[4];saveData[56]=chestOpen[5];
    for(i=10;i<13;i++)saveData[57+i-10]=inv[i];
    for(i=0;i<63;i++)s^=saveData[i];saveData[63]=s;
    /* phase 7: extension block (old saves have no 'P',7 here and load with it empty): flags 48..71, gear 16..23, items 13.. */
    saveData[64]='P';saveData[65]=7;for(i=0;i<3;i++)saveData[66+i]=flags[6+i];
    saveData[69]=gearBits2&255;saveData[70]=gearBits2>>8;
    for(i=13;i<NITEM;i++)saveData[71+i-13]=inv[i];
    s=0;for(i=64;i<127;i++)s^=saveData[i];saveData[127]=s;
    consoleCopySram(saveData,128);
}
void loadSave(void){
    u16 i;u8 s=0;
    consoleLoadSram(saveData,128);
    hasSave=0;saveVer=0;
    for(i=64;i<127;i++)s^=saveData[i];
    extOk=saveData[64]=='P'&&saveData[65]==7&&saveData[127]==s;s=0;
    if(saveData[0]!='W'||saveData[1]!='Q'||saveData[3]>=4||saveData[4]>4)return;
    if(saveData[2]==1){for(i=0;i<7;i++)s^=saveData[i];if(saveData[7]==s){hasSave=1;saveVer=1;}return;}
    if(saveData[2]==2){
        for(i=0;i<15;i++)s^=saveData[i];
        if(saveData[15]==s&&saveData[6]<NMAPS){hasSave=1;saveVer=2;}
        return;
    }
    if(saveData[2]==3){
        for(i=0;i<63;i++)s^=saveData[i];
        if(saveData[63]==s&&saveData[6]<NMAPS){hasSave=1;saveVer=3;}
    }
}
/* =================================================================== dialogue (script scenes + dynamic boxes) */
void startScene(u16 base,u16 n,u16 act){dBase=base;dN=n;dI=0;dChars=0;dAct=act;dlg=1;dyn=0;}
void say(char *spk,char *a,char *b,char *c,u16 act){
    strcpy(dynS,spk);strcpy(dynL0,a);strcpy(dynL1,b);strcpy(dynL2,c);
    dBase=0;dN=1;dI=0;dChars=0;dAct=act;dlg=1;dyn=1;
}
char *boxLine(u16 l){
    if(dyn){if(l==0)return dynL0;if(l==1)return dynL1;return dynL2;}
    return D[(dBase+dI)*4+1+l];
}
u16 boxLen(void);
void drawDialogue(void){
    u16 l,shown=dChars,len;
    char *line;
    char *spk;
    if(dyn)spk=dynS;else spk=D[(dBase+dI)*4];
    panel(0,18,32,10);
    if(spk[0])nameTag(2,19,spk);   /* gold name tag; "YOU" is the hero */
    for(l=0;l<3;l++){
        line=boxLine(l);len=slen(line);
        if(shown>0)textBigN(3,20+l*2,line,shown);
        shown=shown>len?shown-len:0;
    }
    if(dChars>=boxLen()&&(tick&32))tile(29,26,UI_NEXT);
}
u16 boxLen(void){u16 l,t=0;for(l=0;l<3;l++)t+=slen(boxLine(l));return t;}
void sceneDone(void);
void updateDialogue(void){
    if(dChars<boxLen()){dChars+=2;if(pressed&(KEY_A|KEY_B))dChars=boxLen();return;}
    if(pressed&(KEY_A|KEY_B)){
        dI++;dChars=0;
        if(dI>=dN){dlg=0;sceneDone();}
    }
}
/* =================================================================== choices (Picky's menu boxes etc.) */
void startChoice(u16 id,u16 act){choiceId=id;choiceSel=0;choiceAct=act;ui=2;}
void choiceDone(u16 id,u16 s);
void updateChoice(void){
    u16 n=chN[choiceId];
    if(pressed&KEY_UP&&choiceSel>0){choiceSel--;sfx(SFX_MOVE);}
    if(pressed&KEY_DOWN&&choiceSel+1<n){choiceSel++;sfx(SFX_MOVE);}
    if(pressed&KEY_A){ui=0;sfx(SFX_CONFIRM);choiceDone(choiceId,choiceSel);return;}
    if(pressed&KEY_B){ui=0;sfx(SFX_CANCEL);choiceDone(choiceId,n-1);}
}
void drawChoice(void){
    u16 i,n=chN[choiceId];
    panel(0,16,32,12);
    textBig(2,17,chPrompt[choiceId]);
    for(i=0;i<n;i++)textBig(5,19+i*2,chOpt[choiceId*4+i]);
    bigCursor(3,19+choiceSel*2);
}
/* =================================================================== goals ("where to go next") */
void G(char *a,char *b){strcpy(g1,a);strcpy(g2,b);}
void goal(void){
    if(qstate==0)G("Talk to Waterys in","the middle of Town A.");
    else if(qstate==1)G("Find Coldmountain in","Forest B (east exit).");
    else if(qstate==2)G("Follow the clue to","Ruins C (east of B).");
    else if(qstate==3)G("Tell Waterys what","happened (Town A).");
    else if(!hasW)G("Talk to Waterys in","Town A.");
    else if(!hasG)G("A picnic at Coast G","(south-west) needs help!");
    else if(!flag(F_TUCK))G("Talk to Foreman Tuck","in Town A.");
    else if(!flag(F_LANTERN))G("Get Tuck's lantern in","Cave D (north-west).");
    else if(!flag(F_EMBER))G("Get the Warm Ember in","Shrine F (north).");
    else if(!flag(F_FOREMAN))G("Stop the drilling in","Mine E (north-east).");
    else if(!flag(F_PORTAL))G("The portal door in","Town A is open!");
    else if(!flag(F_FUT_ARRIVED))G("Explore the Past and","the Future (portal).");
    /* phase 6: the Future */
    else if(!flag(F_PIP_MET))G("Find people in Frozen","Town A (Future, north-west).");
    else if(!flag(F_OVERSEER))G("Get the Heat Coil in","Frozen Forest B (north-east)");
    else if(!flag(F_HEARTH))G("Put the Heat Coil in the","Hearth (Frozen Town A).");
    else if(!flag(F_RECORDS)&&!flag(F_HRSHADE))G("Search the records in","Buried Ruins C (south-east).");   /* any order works */
    else if(!flag(F_HRSHADE))G("Get the keycard from HR in","Ice Cave D (north-west).");
    else if(!flag(F_PIP_CARD))G("Show Pip the keycard","(Frozen Town A).");
    else if(!flag(F_GATE1))G("Swipe the keycard at","Snowstorm Tower, north-east.");
    else if(!flag(F_SW_B))G("Find the two switches on","Tower 2F.");
    else if(!flag(F_PASSWORD))G("Unlock the server room","on Tower 3F (password?).");
    else if(!flag(F_EXEC))G("Stop VP Frostbyte at the","top of Snowstorm Tower!");
    else if(!flag(F_SITE0))G("Go to the Past: the door","in Deep Hollow E is open.");
    /* phase 7: the Past (the three shards work in any order) */
    else if(!flag(F_ROWAN_MET))G("Ask about SITE 0 in","Village A (Past).");
    else if(!flag(F_THORNHORN))G("Calm the wild boar in","Old Forest B (north-east).");
    else if(!flag(F_GRUDGE))G("Find the white ship at","Cove G (south-west).");
    else if(!flag(F_WRAITH))G("Save the sun flame in","Temple C (south-east).");
    else if(!flag(F_CONTRACT))G("Bring the 3 Pact Shards","to Elder Rowan.");
    else if(!flag(F_CDOOR))G("Open the Contract Door","in Deep Hollow E.");
    else if(!flag(F_FOUNDER))G("Find the Frost Seed, deep","under Deep Hollow E.");
    else G("To be continued: the","final act! (next update)");
}
/* =================================================================== map objects (NPCs, chests, bosses) */
u16 near(u16 x,u16 y,u16 r){
    u16 dx=px>x?px-x:x-px,dy=py>y?py-y:y-py;
    return dx<r&&dy<r;
}
/* hitbox = feet: x+4..x+11, y+10..y+15. NPCs and chests are solid (their bottom 16x8). */
u16 objBlocks(s16 x,s16 y){
    u16 k,i;s16 ox,oy;
    for(k=0;k<nmNpc;k++){
        i=mNpc[k];ox=npcX[i]*8-4;oy=npcY[i]*8-9;   /* phase 6: exactly the NPC's own tile (it used to reach 1 px into the next) */
        if(x+11>=ox+4&&x+4<=ox+11&&y+15>=oy+9&&y+10<=oy+15)return 1;
    }
    for(k=0;k<nmChest;k++){
        i=mChest[k];ox=chestX[i]*8-4;oy=chestY[i]*8-9;
        if(x+11>=ox+4&&x+4<=ox+11&&y+15>=oy+9&&y+10<=oy+15)return 1;
    }
    return 0;
}
u16 canStand(s16 x,s16 y){
    if(x<0||y<0||x>(s16)(mapW[mapId]*8-12)||y>(s16)(mapH[mapId]*8-16))return 0;
    if(solidTile((x+4)>>3,(y+10)>>3)||solidTile((x+11)>>3,(y+10)>>3)||solidTile((x+4)>>3,(y+15)>>3)||solidTile((x+11)>>3,(y+15)>>3))return 0;
    return !objBlocks(x,y);
}
/* try to move one axis; if a tile corner blocks us, slide up to 4px sideways around it (single-axis moves only) */
void stepX(s16 d){
    s16 nx=px+d,k;
    if(canStand(nx,py)){px=nx;return;}
    if(keys&(KEY_UP|KEY_DOWN))return;
    for(k=2;k<=4;k+=2){
        if(canStand(nx,py-k)){py-=2;return;}
        if(canStand(nx,py+k)){py+=2;return;}
    }
}
void stepY(s16 d){
    s16 ny=py+d,k;
    if(canStand(px,ny)){py=ny;return;}
    if(keys&(KEY_LEFT|KEY_RIGHT))return;
    for(k=2;k<=4;k+=2){
        if(canStand(px-k,ny)){px-=2;return;}
        if(canStand(px+k,ny)){px+=2;return;}
    }
}
u16 feetX(void){return (px+8)>>3;}
u16 feetY(void){return (py+13)>>3;}
u16 trigAt(void){
    char c=tileChar(feetX(),feetY());
    if(c=='X'||c=='Q'||c=='a'||c=='b'||c=='c'||c=='Z'||c=='z'||(c>='1'&&c<='8'))return c;
    return 0;
}
void camera(void){
    s16 c;u16 wpx=mapW[mapId]*8,hpx=mapH[mapId]*8;
    c=(s16)px+8-128;if(c<0)c=0;if(wpx<=256)c=0;else if(c>(s16)(wpx-256))c=wpx-256;camx=c;
    c=(s16)py+8-112;if(c<0)c=0;if(hpx<=224)c=0;else if(c>(s16)(hpx-224))c=hpx-224;camy=c;
}
void gotoMap(u16 m,u16 x,u16 y){
    u16 i;
    mapId=m;px=x;py=y;
    mapData=(mapBlob[m]?&loc_maps:&ow_maps)+mapOff[m];
    mapShift=mapW[m]==64?6:5;ovlKey=0xffff;
    nmFoe=0;for(i=0;i<NFOE;i++)if(foeMap[i]==m){foeDead[i]=0;if(nmFoe<8)mFoe[nmFoe++]=i;}   /* field foes come back */
    nmSign=0;for(i=0;i<NSIGN&&nmSign<6;i++)if(signMap[i]==m)mSign[nmSign++]=i;
    nmEnt=0;for(i=0;i<NENT&&nmEnt<8;i++)if(entMap[i]==m)mEnt[nmEnt++]=i;
    nmNpc=0;for(i=0;i<NNPC&&nmNpc<10;i++)if(npcMap[i]==m)mNpc[nmNpc++]=i;
    nmChest=0;for(i=0;i<NCHEST&&nmChest<8;i++)if(chestMap[i]==m)mChest[nmChest++]=i;
    mBoss=255;for(i=0;i<NBOSS;i++)if(bossMap[i]==m&&!flag(bossFlag[i]))mBoss=i;
    uploadMap();layer2(1);clouds(mapIsOw[m]);
    dogx=x;dogy=y;
    for(i=0;i<32;i++){hx[i]=x;hy[i]=y;}
    lastTrig=trigAt();camera();
    playSong(fieldSong());
    if(doorPending){doorPending=0;sfx(SFX_DOOR);}
    mapLoads++;   /* counted once the map AND its song are in */
}
/* put the hero's feet on tile (tx,ty) */
void gotoFeet(u16 m,u16 tx,u16 ty){gotoMap(m,tx*8-4,ty*8-9);saveGame();}
void setFreePal(void){u16 p,k=0;for(p=0;p<4;p++)if(p!=cls)freePal[k++]=p;}
void newParty(void){
    u16 m;
    for(m=0;m<3;m++){lv[m]=1;xp[m]=0;}
    healAll();gold=10;gearBits=0;gearBits2=0;memset(inv,0,NITEM);inv[IT_TEA]=2;
    memset(flags,0,NFLAGBYTES);memset(chestOpen,0,6);wisdomIdx=0;banterIdx=0;
}
void newGame(void){
    u16 i;
    qstate=0;gateOpen=0;foeDown=0;coat=0;finaleShown=0;hasW=0;hasG=0;mode=2;face=0;ui=0;
    for(i=0;i<NFOE;i++)foeDead[i]=0;
    setFreePal();newParty();
    gotoMap(HUB_ID,120,200);saveGame();
}
void continueGame(void){
    u16 i,m;
    cls=saveData[3];qstate=saveData[4];gateOpen=saveData[5]&1;foeDown=(saveData[5]>>1)&1;coat=(saveData[5]>>2)&3;
    hasW=(saveData[5]>>4)&1;hasG=(saveData[5]>>5)&1;
    for(i=0;i<NFOE;i++)foeDead[i]=0;
    finaleShown=(qstate>=3);mode=2;face=0;ui=0;dlg=0;
    setFreePal();newParty();
    if(saveVer==3){
        for(i=0;i<4;i++){flags[i]=saveData[11+i];chestOpen[i]=saveData[15+i];}
        gold=saveData[19]|(saveData[20]<<8);gearBits=saveData[21]|(saveData[22]<<8);
        for(m=0;m<3;m++){
            lv[m]=saveData[23+m*6];if(lv[m]<1||lv[m]>40)lv[m]=1;
            xp[m]=saveData[24+m*6]|(saveData[25+m*6]<<8);php[m]=saveData[26+m*6];pen[m]=saveData[27+m*6];
            if(php[m]>mhpOf(m))php[m]=mhpOf(m);if(pen[m]>menOf(m))pen[m]=menOf(m);
        }
        for(m=0;m<3;m++)if(inParty(m)&&php[m]==0)php[m]=1;
        for(i=0;i<10;i++)inv[i]=saveData[41+i];
        wisdomIdx=saveData[51];banterIdx=saveData[52];
        flags[4]=saveData[53];flags[5]=saveData[54];chestOpen[4]=saveData[55];chestOpen[5]=saveData[56];
        for(i=10;i<13;i++)inv[i]=saveData[57+i-10];
        if(extOk){
            for(i=0;i<3;i++)flags[6+i]=saveData[66+i];
            gearBits2=saveData[69]|(saveData[70]<<8);
            for(i=13;i<NITEM;i++)inv[i]=saveData[71+i-13];
        }
    }
    if(saveVer>=2){
        gotoMap(saveData[6],saveData[7]|(saveData[8]<<8),saveData[9]|(saveData[10]<<8));
        /* phase 6 redrew some Future maps: a save standing inside a new wall starts at the map's entrance */
        if(!mapIsOw[mapId]&&!canStand(px,py))gotoMap(mapId,mapSpawnX[mapId]*8-4,mapSpawnY[mapId]*8-9);
    }
    else gotoMap(HUB_ID,120,200);
}
/* =================================================================== battle */
void startBattle(u16 form,u16 slot,u16 boss){
    u16 i,t;
    mode=4;eslot=slot;bossIdx=boss;ne=0;bTurn=0;shellT=0;eFlash=0;runCool=0;bPhase=0;sanct=0;
    for(i=0;i<3;i++){
        t=formT[form*3+i];eT[i]=t==255?0:t;eHp[i]=t==255?0:foeHp[t];eSunT[i]=0;eWeak[i]=0;eMark[i]=0;
        if(t!=255)ne=i+1;
        guardM[i]=0;pepM[i]=0;
    }
    /* enemies stand where the foe hopped back to; extras beside it */
    for(i=0;i<3;i++){
        eX[i]=ex0+(i==0?0:(ex0>px?18:-18));eY[i]=ey0+(i==1?-16:(i==2?16:0));
    }
    /* phase 7: the 10-row battle panel goes where it hides nobody: at the bottom (screen rows 144..223) unless the party
       or a foe stands there, then at the top (rows 0..79). Before, only the hero counted: a boss standing above the hero
       could end up under the panel. */
    {s16 top=sy(py)-16,bot=sy(py)+16,t2;
     for(i=0;i<ne;i++){t2=sy(eY[i])-16-foeBig[eT[i]]*16;if(t2<top)top=t2;t2=sy(eY[i])+16;if(t2>bot)bot=t2;}
     if(sy(py)-16-14<top)top=sy(py)-30;                 /* Waterys stands a little above the hero */
     if(sy(py)+30>bot)bot=sy(py)+30;                    /* Gamersnacks a little below */
     bpTop=bot>144&&top>=80;
     if(bot>144&&top<80)bpTop=sy(py)>100;}             /* both halves taken: keep the old rule (the party stays visible) */
    if(boss!=255&&bossFlag[boss]==F_EXEC){if(song!=SONG_TOWER)playSong(SONG_TOWER);playOrder(TOWER_BOSS);}   /* "Q4 Projection" */
    else if(boss!=255&&bossFlag[boss]==F_FOUNDER){if(song!=SONG_HOLLOW)playSong(SONG_HOLLOW);playOrder(HOLLOW_BOSS);}   /* phase 7 */
    else playSong(boss!=255?SONG_BOSS:SONG_BATTLE);
    strcpy(msg1,foeName[eT[0]]);
    if(ne>1)cat(msg1," & co.");
    strcpy(msg2,ne>1?"block the way!":"blocks the way!");
    bstate=6;bAfter=0;sfx(SFX_HIT);
}
u16 eAlive(u16 i){return i<ne&&eHp[i]>0;}
u16 anyFoe(void){u16 i;for(i=0;i<ne;i++)if(eHp[i])return 1;return 0;}
u16 anyAlly(void){u16 m;for(m=0;m<3;m++)if(inParty(m)&&php[m])return 1;return 0;}
u16 nextAlly(u16 from){u16 m;for(m=from;m<3;m++)if(inParty(m)&&php[m])return m;return 3;}
void setMsg(char *a,char *b){strcpy(msg1,a);strcpy(msg2,b);}
void buildMenu(u16 m){
    u16 n=0,b;
    if(m==0){b=cls*4;menuList[n++]=b;menuList[n++]=b+1;menuList[n++]=b+2;menuList[n++]=b+3;
        if(flag(F_SUNDER))menuList[n++]=SK_SUNDER;if(cls==3&&flag(F_KIND_H))menuList[n++]=SK_KIND_H;if(flag(F_DAWN))menuList[n++]=SK_DAWN;}
    else if(m==1){menuList[n++]=16;menuList[n++]=17;if(flag(F_MEND_W))menuList[n++]=SK_MEND_W;if(flag(F_KIND_W))menuList[n++]=SK_KIND_H;
        if(flag(F_RECORDS))menuList[n++]=SK_FLARE;if(flag(F_HRSHADE))menuList[n++]=SK_RAIN;if(flag(F_WRAITH))menuList[n++]=SK_SANCT;}
    else{menuList[n++]=20;menuList[n++]=21;if(flag(F_SUNDER))menuList[n++]=SK_SUNDER;
        if(flag(F_OVERSEER))menuList[n++]=SK_FAMILY;if(flag(F_BRINDLE))menuList[n++]=SK_MEGA;
        if(flag(F_BRAM))menuList[n++]=SK_FEAST;if(flag(F_THORNHORN))menuList[n++]=SK_BOULDER;}
    menuList[n++]=SK_GUARD;menuList[n++]=100;menuList[n++]=101;   /* 100 = Item, 101 = Run */
    menuN=n;
}
void beginActor(u16 m){actor=m;guardM[m]=0;buildMenu(m);menuSel=0;bstate=2;}
u16 firstFoe(void){u16 i;for(i=0;i<ne;i++)if(eHp[i])return i;return 0;}
/* damage to foe i from a skill of member m */
u16 hitFoe(u16 m,u16 sk,u16 i){
    u16 d=skPow[sk]+atkOf(m)+(random()%3),df=foeDef[eT[i]];
    if(shellT&&shellK==4&&skMagic[sk])d+=4;
    if(shellT&&shellK==6&&!skMagic[sk])d+=4;
    if(pepM[m]){d+=d/2;pepM[m]=0;}
    if((random()&15)==0||(shellT&&shellK==9&&(random()%10)<3)){d+=d/2;ePoint=1;}
    d=d>df?d-df:1;
    if(d>eHp[i])d=eHp[i];
    eHp[i]-=d;eFlash=12;return d;
}
void healOne(u16 t,u16 amt){u16 mx=mhpOf(t);if(shellT&&shellK==5)amt+=6;if(php[t]+amt>mx)amt=mx-php[t];php[t]+=amt;}
void actorDone(void){bAfter=1;bstate=6;}
void useSkill(void){
    u16 m=actor,sk=curSk,d,i,t=tgtSel;
    pen[m]-=skCost[sk];ePoint=0;
    strcpy(msg1,memName(m));cat(msg1,": ");cat(msg1,skName[sk]);cat(msg1,"!");
    msg2[0]=0;
    switch(skKind[sk]){
    case 0:case 3:
        d=hitFoe(m,sk,t);numTxt(msg2,d);cat(msg2,ePoint?" damage! Mighty!":" damage.");
        if(!eHp[t])cat(msg2," Down!");
        else if(skKind[sk]==3){eWeak[t]=2;cat(msg2," Sluggish!");}
        sfx(SFX_HIT);break;
    case 7:
        d=0;for(i=0;i<ne;i++)if(eHp[i])d+=hitFoe(m,sk,i);
        numTxt(msg2,d);cat(msg2," damage in total!");sfx(SFX_HIT);break;
    case 1:
        d=php[t];healOne(t,skPow[sk]+atkOf(m)/2);d=php[t]-d;
        numTxt(msg2,d);cat(msg2," HP to ");cat(msg2,t==m?"self.":memName(t));sfx(SFX_HEAL);break;
    case 8:
        d=php[m];healOne(m,skPow[sk]+atkOf(m)/2);d=php[m]-d;numTxt(msg2,d);cat(msg2," HP back.");sfx(SFX_HEAL);break;
    case 5:
        for(i=0;i<3;i++)if(inParty(i)&&php[i])healOne(i,skPow[sk]+atkOf(m)/2);
        strcpy(msg2,"Everyone feels better.");sfx(SFX_HEAL);break;
    case 10:   /* Spring Rain: heals everyone, and allies who are down get back up */
        d=0;for(i=0;i<3;i++)if(inParty(i)){if(!php[i])d++;healOne(i,skPow[sk]+atkOf(m)/2);}
        strcpy(msg2,d?"Everyone is back up!":"Everyone feels better.");sfx(SFX_HEAL);break;
    case 2:guardM[m]=skPow[sk];strcpy(msg2,skPow[sk]==2?"Vanishes in smoke!":"Braces for the next hit.");sfx(SFX_CONFIRM);break;
    case 9:guardM[m]=1;strcpy(msg2,"Guards. Half damage.");sfx(SFX_CONFIRM);break;
    case 11:sanct=1;strcpy(msg2,"Everyone: half damage!");sfx(SFX_HEAL);break;   /* Sanctuary (phase 7) */
    case 4:pepM[t]=1;strcpy(msg2,memName(t));cat(msg2," feels pumped!");sfx(SFX_CONFIRM);break;
    case 6:eSunT[t]=6;eSunBy[t]=m;strcpy(msg2,foeName[eT[t]]);cat(msg2," must face you!");sfx(SFX_HIT);break;
    }
    actorDone();
}
void useItemIn(u16 it,u16 t){
    u16 i,k=itKind[it],a=itAmt[it];
    inv[it]--;
    strcpy(msg1,"Used ");cat(msg1,itName[it]);cat(msg1,".");
    if(k==1){i=php[t];healOne(t,a);numTxt(msg2,php[t]-i);cat(msg2," HP to ");cat(msg2,memName(t));sfx(SFX_HEAL);}
    else if(k==2){for(i=0;i<3;i++)if(inParty(i)&&php[i])healOne(i,a);strcpy(msg2,"Everyone munches. +");catNum(msg2,a);cat(msg2," HP.");sfx(SFX_HEAL);}
    else if(k==3){pen[t]+=a;if(pen[t]>menOf(t))pen[t]=menOf(t);strcpy(msg2,memName(t));cat(msg2," gets ");catNum(msg2,a);cat(msg2," EN.");sfx(SFX_HEAL);}
    else if(k==5){php[t]=0;healOne(t,a);strcpy(msg2,memName(t));cat(msg2," is back up!");sfx(SFX_HEAL);}
    else{shellK=it;shellT=4;strcpy(msg2,"The shell glows! (4 turns)");sfx(SFX_CHEST);}
}
u16 firstDown(void){u16 m;for(m=0;m<3;m++)if(inParty(m)&&!php[m])return m;return 3;}
/* foe i acts */
u16 pickTarget(u16 i){
    u16 m,n=0,k;u8 c[3];
    if(eSunT[i]){eSunT[i]--;m=eSunBy[i];if(inParty(m)&&php[m])return m;}
    for(m=0;m<3;m++)if(inParty(m)&&php[m])c[n++]=m;
    k=random()%n;return c[k];
}
u16 hurt(u16 i,u16 m,u16 extra){
    u16 d=foeAtk[eT[i]]+extra+(random()%3),df=defOf(m)/2;
    if(eWeak[i]){d=d/2;eWeak[i]--;}
    if(shellT&&shellK==7)d=d>3?d-3:1;
    d=d>df?d-df:1;
    if(guardM[m]==2||(shellT&&shellK==8&&(random()%10)<3))return 0xffff;
    if(guardM[m]==1||sanct)d=(d+1)/2;
    if(d>php[m])d=php[m];
    php[m]-=d;return d;
}
void hitMsg(u16 m,u16 d){
    if(d==0xffff){strcpy(msg2,memName(m));cat(msg2," dodges!");return;}
    numTxt(msg2,d);cat(msg2," to ");cat(msg2,memName(m));cat(msg2,php[m]?".":"! Down!");flash=8;
}
u16 freeSlot(void){u16 i;for(i=0;i<3;i++)if(i>=ne||!eHp[i])return i;return 3;}
void summon(u16 t){
    u16 i=freeSlot();
    if(i>=3)return;
    eT[i]=t;eHp[i]=foeHp[t];eSunT[i]=0;eWeak[i]=0;if(i>=ne)ne=i+1;
    eX[i]=ex0+(ex0>px?18+foeBig[eT[0]]*12:-18-foeBig[eT[0]]*12);eY[i]=ey0+(i==1?-18:18);
}
void enemyAct(u16 i){
    u16 t=eT[i],m,d,j,b=foeBeh[t];
    strcpy(msg1,foeName[t]);
    if(b==5){   /* Drill Foreman: hit, wind up, MEGA DRILL (everyone), call a drone */
        j=bTurn&3;
        if(j==1){cat(msg1," winds up...");strcpy(msg2,"(Guard now!)");return;}
        if(j==2){
            cat(msg1,": MEGA DRILL!");d=0;
            for(m=0;m<3;m++)if(inParty(m)&&php[m]){j=hurt(i,m,3);if(j!=0xffff)d+=j;}
            numTxt(msg2,d);cat(msg2," damage to the party!");sfx(SFX_HIT);flash=8;return;
        }
        if(j==3&&freeSlot()<3){summon(T_DRONE);cat(msg1," calls a drone!");strcpy(msg2,"A Frost Drone flies in.");return;}
        m=pickTarget(i);cat(msg1,": Drill!");hitMsg(m,hurt(i,m,4));sfx(SFX_HIT);return;
    }
    /* ---- phase 6: the Future bosses. Each has a pattern you can read and answer (Guard, burst, heal). ---- */
    if(b==8){   /* Frost Overseer: scan a target, LASER it next turn, then call a drone */
        j=bTurn%3;
        if(j==0){m=pickTarget(i);eMark[i]=m+1;cat(msg1," scans...");strcpy(msg2,memName(m));cat(msg2," is locked on!");sfx(SFX_MOVE);return;}
        if(j==1){m=eMark[i]?eMark[i]-1:pickTarget(i);if(!inParty(m)||!php[m])m=pickTarget(i);eMark[i]=0;
            cat(msg1,": LASER!");hitMsg(m,hurt(i,m,8));sfx(SFX_HIT);return;}
        if(freeSlot()<3){summon(T_DRONE);cat(msg1,": backup!");strcpy(msg2,"A Frost Drone flies in.");return;}
    }
    if(b==9){   /* Season Golem: slam, buy a Battle Pass (+30 HP), warn, SEASON FINALE (everyone) */
        j=bTurn&3;
        if(j==1&&eHp[i]<foeHp[t]){eHp[i]+=30;if(eHp[i]>foeHp[t])eHp[i]=foeHp[t];cat(msg1," buys a Pass!");strcpy(msg2,"It heals 30 HP.");sfx(SFX_HEAL);return;}
        if(j==2){cat(msg1,": FINALE soon!");strcpy(msg2,"(Guard now!)");return;}
        if(j==3){cat(msg1,": SEASON FINALE!");d=0;
            for(m=0;m<3;m++)if(inParty(m)&&php[m]){j=hurt(i,m,6);if(j!=0xffff)d+=j;}
            numTxt(msg2,d);cat(msg2," damage to the party!");sfx(SFX_HIT);flash=8;return;}
        m=pickTarget(i);cat(msg1,": Gift Slam!");hitMsg(m,hurt(i,m,2));sfx(SFX_HIT);return;
    }
    if(b==10){  /* HR Shade: draining hit, a REVIEW (everyone: -3 EN and a hit), call a manager */
        j=bTurn%3;
        if(j==1){cat(msg1,": REVIEW TIME!");d=0;
            for(m=0;m<3;m++)if(inParty(m)&&php[m]){pen[m]=pen[m]>3?pen[m]-3:0;j=hurt(i,m,0);if(j!=0xffff)d+=j/2+1;}
            strcpy(msg2,"Everyone -3 EN, ");catNum(msg2,d);cat(msg2," dmg.");sfx(SFX_HIT);flash=8;return;}
        if(j==2&&freeSlot()<3){summon(T_MANAGER);cat(msg1," calls a manager!");strcpy(msg2,"A Middle Manager joins.");return;}
        m=pickTarget(i);cat(msg1,": Cold Memo!");d=hurt(i,m,2);hitMsg(m,d);
        if(d!=0xffff&&d){eHp[i]+=d/2;if(eHp[i]>foeHp[t])eHp[i]=foeHp[t];cat(msg2," Drained!");}
        sfx(SFX_HIT);return;
    }
    if(b==11){  /* VP Frostbyte (phase 1): cost cutting (ends your Sea Shell), plain hit, call security */
        j=bTurn%3;
        if(j==0){m=pickTarget(i);cat(msg1,": Cost Cutting!");hitMsg(m,hurt(i,m,3));if(shellT){shellT=0;cat(msg2," Shell cut!");}sfx(SFX_HIT);return;}
        if(j==2){
            if(freeSlot()<3){summon(T_SECBOT);cat(msg1,": Security!");strcpy(msg2,"A Security Bot rolls in.");return;}
            cat(msg1,": Q3 FREEZE!");d=0;for(m=0;m<3;m++)if(inParty(m)&&php[m]){j=hurt(i,m,0);if(j!=0xffff)d+=j;}
            numTxt(msg2,d);cat(msg2," damage to the party!");sfx(SFX_HIT);flash=8;return;
        }
    }
    if(b==12){  /* Frostbyte EX (phase 2): takeover hit, charge (Guard!), Q4 PROJECTION (everyone), layoff laser (weakest) */
        j=bTurn&3;
        if(j==1){cat(msg1," charges up!");strcpy(msg2,"Q4 PROJECTION next! Guard!");sfx(SFX_MOVE);return;}
        if(j==2){cat(msg1,": Q4 PROJECTION!");d=0;
            for(m=0;m<3;m++)if(inParty(m)&&php[m]){j=hurt(i,m,8);if(j!=0xffff)d+=j;}
            numTxt(msg2,d);cat(msg2," damage to the party!");sfx(SFX_HIT);flash=8;return;}
        if(j==3){u16 lo=999,k;m=pickTarget(i);for(k=0;k<3;k++)if(inParty(k)&&php[k]&&php[k]<lo){lo=php[k];m=k;}
            cat(msg1,": Layoff Laser!");hitMsg(m,hurt(i,m,4));sfx(SFX_HIT);return;}
        m=pickTarget(i);cat(msg1,": Takeover!");hitMsg(m,hurt(i,m,5));sfx(SFX_HIT);return;
    }
    /* ---- phase 7: the Past bosses. Each warns before its big move: "(Guard!)" (or Sanctuary). ---- */
    if(b==13){  /* Thornhorn: gore, paw the ground (warning), STAMPEDE (everyone), call a thornling */
        j=bTurn&3;
        if(j==1){cat(msg1," paws the ground!");strcpy(msg2,"STAMPEDE next! Guard!");sfx(SFX_MOVE);return;}
        if(j==2){cat(msg1,": STAMPEDE!");d=0;
            for(m=0;m<3;m++)if(inParty(m)&&php[m]){j=hurt(i,m,7);if(j!=0xffff)d+=j;}
            numTxt(msg2,d);cat(msg2," damage to the party!");sfx(SFX_HIT);flash=8;return;}
        if(j==3&&freeSlot()<3){summon(T_THORNLING);cat(msg1," roars!");strcpy(msg2,"A Frost Thornling sprouts.");return;}
        m=pickTarget(i);cat(msg1,": Gore!");hitMsg(m,hurt(i,m,5));sfx(SFX_HIT);return;
    }
    if(b==14){  /* First Mate Grudge: audit (takes gold), raise the anchor (warning), ANCHOR DROP, all hands */
        j=bTurn&3;
        if(j==0&&gold){d=5+(random()%6);if(d>gold)d=gold;gold-=d;cat(msg1,": AUDIT!");strcpy(msg2,"He takes ");catNum(msg2,d);cat(msg2," gold as a fee!");sfx(SFX_CANCEL);return;}
        if(j==1){strcpy(msg1,"Grudge raises the anchor!");strcpy(msg2,"ANCHOR DROP next! Guard!");sfx(SFX_MOVE);return;}
        if(j==2){strcpy(msg1,"Grudge: ANCHOR DROP!");d=0;
            for(m=0;m<3;m++)if(inParty(m)&&php[m]){j=hurt(i,m,8);if(j!=0xffff)d+=j;}
            numTxt(msg2,d);cat(msg2," damage to the party!");sfx(SFX_HIT);flash=8;return;}
        if(j==3&&freeSlot()<3){summon(T_DECKHAND);strcpy(msg1,"Grudge: All hands!");strcpy(msg2,"A Deckhand runs in.");return;}
        m=pickTarget(i);strcpy(msg1,"Grudge: Tusk Jab!");hitMsg(m,hurt(i,m,6));sfx(SFX_HIT);return;
    }
    if(b==15){  /* Frost Wraith: chill touch (drain), breathe in (warning), FROST NOVA (everyone, -2 EN), call a wisp */
        j=bTurn&3;
        if(j==1){cat(msg1," breathes in...");strcpy(msg2,"FROST NOVA next! Guard!");sfx(SFX_MOVE);return;}
        if(j==2){cat(msg1,": FROST NOVA!");d=0;
            for(m=0;m<3;m++)if(inParty(m)&&php[m]){pen[m]=pen[m]>2?pen[m]-2:0;j=hurt(i,m,4);if(j!=0xffff)d+=j;}
            numTxt(msg2,d);cat(msg2," dmg, everyone -2 EN.");sfx(SFX_HIT);flash=8;return;}
        if(j==3&&freeSlot()<3){summon(T_RIMEWISP);cat(msg1," calls a wisp!");strcpy(msg2,"A Rime Wisp floats in.");return;}
        m=pickTarget(i);cat(msg1,": Chill Touch!");d=hurt(i,m,1);hitMsg(m,d);
        if(d!=0xffff&&d){eHp[i]+=d/2;if(eHp[i]>foeHp[t])eHp[i]=foeHp[t];cat(msg2," Drained!");}
        sfx(SFX_HIT);return;
    }
    if(b==16){  /* Founder Frost (phase 1): fine print (ends your Sea Shell), hire a deckhand / golden pen, hostile takeover */
        j=bTurn%3;
        if(j==0){m=pickTarget(i);cat(msg1,": Fine Print!");hitMsg(m,hurt(i,m,4));if(shellT){shellT=0;cat(msg2," Shell cut!");}sfx(SFX_HIT);return;}
        if(j==1&&freeSlot()<3){summon(T_DECKHAND);cat(msg1,": You're hired!");strcpy(msg2,"A Deckhand runs in.");return;}
        if(j==1){m=pickTarget(i);cat(msg1,": Golden Pen!");hitMsg(m,hurt(i,m,8));sfx(SFX_HIT);return;}
        {u16 lo=999,k;m=pickTarget(i);for(k=0;k<3;k++)if(inParty(k)&&php[k]&&php[k]<lo){lo=php[k];m=k;}
         strcpy(msg1,"Founder: HOSTILE TAKEOVER!");hitMsg(m,hurt(i,m,6));sfx(SFX_HIT);return;}
    }
    if(b==17){  /* the Winter Root (phase 2): root lash (drain), glow (warning), ETERNAL WINTER (everyone), thaw theft (heal) */
        j=bTurn&3;
        if(j==1){strcpy(msg1,"The seed glows white!");strcpy(msg2,"ETERNAL WINTER next! Guard!");sfx(SFX_MOVE);return;}
        if(j==2){strcpy(msg1,"ETERNAL WINTER!");d=0;
            for(m=0;m<3;m++)if(inParty(m)&&php[m]){j=hurt(i,m,8);if(j!=0xffff)d+=j;}
            numTxt(msg2,d);cat(msg2," damage to the party!");sfx(SFX_HIT);flash=8;return;}
        if(j==3){eHp[i]+=30;if(eHp[i]>foeHp[t])eHp[i]=foeHp[t];m=pickTarget(i);cat(msg1,": Thaw Theft!");hitMsg(m,hurt(i,m,4));cat(msg2," +30 HP");sfx(SFX_HEAL);return;}
        m=pickTarget(i);cat(msg1,": Root Lash!");d=hurt(i,m,6);hitMsg(m,d);
        if(d!=0xffff&&d){eHp[i]+=d/2;if(eHp[i]>foeHp[t])eHp[i]=foeHp[t];}
        sfx(SFX_HIT);return;
    }
    if(b==4&&(bTurn%3)==2&&freeSlot()<3){summon(T_GULL);cat(msg1," whistles!");strcpy(msg2,"Another gull dives in.");return;}
    if(b==7&&(bTurn%3)==2&&freeSlot()<3){summon(T_WISP);cat(msg1," calls a wisp!");strcpy(msg2,"A Candle Wisp appears.");return;}
    if(b==3){for(j=0;j<ne;j++)if(j!=i&&eHp[j]&&eHp[j]<foeHp[eT[j]]/2){
        eHp[j]+=10;if(eHp[j]>foeHp[eT[j]])eHp[j]=foeHp[eT[j]];cat(msg1," heals a friend!");strcpy(msg2,foeName[eT[j]]);cat(msg2," +10 HP.");return;}}
    m=pickTarget(i);
    if(b==1&&gold&&(random()%10)<3){d=2+(random()&3);if(d>gold)d=gold;gold-=d;cat(msg1," snatches gold!");strcpy(msg2,"It took ");catNum(msg2,d);cat(msg2," gold!");return;}
    if(b==6&&(random()%10)<3){d=pen[m]>2?2:pen[m];pen[m]-=d;cat(msg1," files a complaint!");strcpy(msg2,memName(m));cat(msg2," loses 2 EN.");return;}
    cat(msg1," attacks!");
    d=hurt(i,m,0);hitMsg(m,d);
    if((b==2||b==7)&&d!=0xffff&&d){eHp[i]+=d/2;if(eHp[i]>foeHp[t])eHp[i]=foeHp[t];cat(msg2," Drained!");}
    if(d!=0xffff)sfx(SFX_HIT);
}
/* after a message box: what comes next */
void endRound(void){
    u16 m;
    for(m=0;m<3;m++)if(inParty(m)&&php[m]&&pen[m]<menOf(m))pen[m]++;
    if(shellT)shellT--;
    bTurn++;sanct=0;
}
void enemyPhase(void){
    while(ei<ne&&!eHp[ei])ei++;
    if(ei>=ne){endRound();beginActor(nextAlly(0));return;}
    enemyAct(ei);ei++;bAfter=2;bstate=6;
}
void startWin(void){winStep=0;bstate=7;}
void winNext(void){
    u16 i,m;
    if(winStep==0){
        setMsg("Victory!","");playOrder(song==SONG_BOSS?BOSS_WIN:(song==SONG_TOWER?TOWER_WIN:(song==SONG_HOLLOW?HOLLOW_WIN:BATTLE_WIN)));
        gainXp=0;gainGold=0;dropIt=0;
        for(i=0;i<ne;i++){gainXp+=foeXp[eT[i]];gainGold+=foeGold[eT[i]];
            if(foeDrop[eT[i]]&&(random()%100)<foeDropPct[eT[i]])dropIt=foeDrop[eT[i]];}
        winStep=1;return;
    }
    if(winStep==1){
        strcpy(msg1,"Got ");catNum(msg1,gainXp);cat(msg1," XP each");
        strcpy(msg2,"and ");catNum(msg2,gainGold);cat(msg2," gold.");
        gold+=gainGold;if(gold>9999)gold=9999;
        for(m=0;m<3;m++)if(inParty(m)&&php[m])xp[m]+=gainXp;
        lvCheck=0;winStep=2;return;
    }
    if(winStep==2){
        while(lvCheck<3){
            m=lvCheck;
            if(inParty(m)&&php[m]&&xp[m]>=needXp(m)&&lv[m]<40){
                xp[m]-=needXp(m);lv[m]++;php[m]+=2;pen[m]+=1;
                if(php[m]>mhpOf(m))php[m]=mhpOf(m);if(pen[m]>menOf(m))pen[m]=menOf(m);
                strcpy(msg1,memName(m));cat(msg1," is now Lv ");catNum(msg1,lv[m]);cat(msg1,"!");
                strcpy(msg2,"HP ");catNum(msg2,mhpOf(m));cat(msg2,"  ATK ");catNum(msg2,atkOf(m));cat(msg2,"  DEF ");catNum(msg2,defOf(m));
                sfx(SFX_LEVELUP);return;
            }
            lvCheck++;
        }
        winStep=3;
    }
    if(winStep==3){
        winStep=4;
        if(dropIt&&inv[dropIt]<9){inv[dropIt]++;setMsg("The foes dropped",itName[dropIt]);cat(msg2,"!");sfx(SFX_CHEST);return;}
    }
    /* back to the field */
    for(m=0;m<3;m++)if(inParty(m)&&!php[m])php[m]=1;
    mode=2;fightWins++;
    if(eslot==255)foeDown=1;else if(eslot<NFOE)foeDead[eslot]=1;
    if(song==fieldSong())playOrder(0);else playSong(fieldSong());   /* the tower song also plays the VP Frostbyte fight */
    if(bossIdx!=255){
        setFlag(bossFlag[bossIdx]);mBoss=255;
        startScene(bossAfterS[bossIdx],bossAfterN[bossIdx],bossAfterAct[bossIdx]);   /* tools/world.py BOSS_AFTER */
    }
    saveGame();
}
void battleMsgDone(void){
    if(bAfter==3){   /* VP Frostbyte -> Frostbyte EX / Founder Frost -> the Winter Root (phase 2), same fight */
        u16 t2=bossFlag[bossIdx]==F_FOUNDER?T_WINTERROOT:T_EXEC2;
        eT[0]=t2;eHp[0]=foeHp[t2];eSunT[0]=0;eWeak[0]=0;eMark[0]=0;
        if(t2==T_WINTERROOT)setMsg("He leaps into the seed:","THE WINTER ROOT wakes!");
        else setMsg("He climbs into the Q4","Mech: FROSTBYTE EX!");
        bAfter=0;bstate=6;sfx(SFX_DOOR);flash=8;return;
    }
    if(!anyAlly()){bstate=8;setMsg("The party is worn out...","");if(song!=SONG_BATTLE)playSong(SONG_BATTLE);playOrder(BATTLE_LOSE);return;}
    if(bossIdx!=255&&bossFlag[bossIdx]==F_EXEC&&!bPhase&&eT[0]==T_EXEC&&!eHp[0]){
        bPhase=1;setMsg("VP Frostbyte: Fine. Let's","take this OFFLINE!");bAfter=3;bstate=6;return;
    }
    if(bossIdx!=255&&bossFlag[bossIdx]==F_FOUNDER&&!bPhase&&eT[0]==T_FOUNDER&&!eHp[0]){
        bPhase=1;setMsg("Founder Frost: You can't","cancel a CONTRACT!");bAfter=3;bstate=6;return;
    }
    if(!anyFoe()){startWin();winNext();return;}
    if(bAfter==0){beginActor(nextAlly(0));return;}
    if(bAfter==1){u16 m=nextAlly(actor+1);if(m<3){beginActor(m);return;}ei=0;enemyPhase();return;}
    if(bAfter==2){enemyPhase();return;}
}
void battleLogic(void){
    u16 sk,i;
    if(eFlash)eFlash--;
    if(bstate==2){   /* command menu */
        if(pressed&KEY_UP&&menuSel>0){menuSel--;sfx(SFX_MOVE);}
        if(pressed&KEY_DOWN&&menuSel+1<menuN){menuSel++;sfx(SFX_MOVE);}
        if(pressed&KEY_LEFT&&menuSel>=4){menuSel-=4;sfx(SFX_MOVE);}
        if(pressed&KEY_RIGHT&&menuSel+4<menuN){menuSel+=4;sfx(SFX_MOVE);}
        if(pressed&KEY_A){
            sk=menuList[menuSel];
            if(sk==100){   /* items */
                itemN=0;for(i=1;i<NITEM;i++)if(inv[i])itemIds[itemN++]=i;
                if(!itemN){setMsg("The bag is empty.","");bAfter=0xff;bstate=6;sfx(SFX_CANCEL);return;}
                itemSel=0;bstate=5;sfx(SFX_CONFIRM);return;
            }
            if(sk==101){
                if(bossIdx!=255||eslot==255){setMsg("No running from this one!","");bAfter=0xff;bstate=6;sfx(SFX_CANCEL);return;}
                if((random()%10)<7){setMsg("You got away!","");bstate=9;sfx(SFX_CONFIRM);return;}
                setMsg("Couldn't get away!","");actorDone();return;
            }
            if(pen[actor]<skCost[sk]){setMsg("Not enough EN!","Pick something else.");bAfter=0xff;bstate=6;sfx(SFX_CANCEL);return;}
            curSk=sk;useItem=0;sfx(SFX_CONFIRM);
            i=skKind[sk];
            if(i==0||i==3||i==6){tgtSel=firstFoe();bstate=3;return;}
            if(i==1||i==4){tgtSel=actor;bstate=4;return;}
            tgtSel=actor;useSkill();
        }
        return;
    }
    if(bstate==3){   /* pick a foe: left/right/up/down cycles */
        if(pressed&(KEY_LEFT|KEY_UP|KEY_RIGHT|KEY_DOWN)){
            for(i=0;i<3;i++){tgtSel=(tgtSel+((pressed&(KEY_RIGHT|KEY_DOWN))?1:2))%3;if(eAlive(tgtSel))break;}
            sfx(SFX_MOVE);
        }
        if(pressed&KEY_A){sfx(SFX_CONFIRM);useSkill();}
        if(pressed&KEY_B){bstate=2;sfx(SFX_CANCEL);}
        return;
    }
    if(bstate==4){   /* pick an ally */
        if(pressed&(KEY_UP|KEY_DOWN|KEY_LEFT|KEY_RIGHT)){
            for(i=0;i<3;i++){tgtSel=(tgtSel+((pressed&(KEY_DOWN|KEY_RIGHT))?1:2))%3;if(inParty(tgtSel)&&php[tgtSel])break;}
            sfx(SFX_MOVE);
        }
        if(pressed&KEY_A){sfx(SFX_CONFIRM);if(useItem){useItemIn(useItem,tgtSel);actorDone();}else useSkill();}
        if(pressed&KEY_B){bstate=useItem?5:2;sfx(SFX_CANCEL);}
        return;
    }
    if(bstate==5){   /* item list */
        if(pressed&KEY_UP&&itemSel>0){itemSel--;sfx(SFX_MOVE);}
        if(pressed&KEY_DOWN&&itemSel+1<itemN){itemSel++;sfx(SFX_MOVE);}
        if(pressed&KEY_B){bstate=2;sfx(SFX_CANCEL);}
        if(pressed&KEY_A){
            useItem=itemIds[itemSel];sfx(SFX_CONFIRM);
            i=itKind[useItem];
            if(i==1||i==3){tgtSel=actor;bstate=4;}
            else if(i==5){   /* Reboot Kit: the first ally who is down */
                i=firstDown();
                if(i>=3){setMsg("Nobody is down right now.","");bAfter=0xff;bstate=6;sfx(SFX_CANCEL);return;}
                useItemIn(useItem,i);actorDone();
            }
            else{useItemIn(useItem,actor);actorDone();}
        }
        return;
    }
    if(!(pressed&(KEY_A|KEY_B)))return;
    if(bstate==6){if(bAfter==0xff){bstate=2;return;}battleMsgDone();return;}
    if(bstate==7){winNext();return;}
    if(bstate==8){mode=7;sel=0;return;}
    if(bstate==9){mode=2;runCool=90;playSong(fieldSong());return;}
}
void hpLine(u16 y,u16 m){
    char b[8];u16 x;
    if(bstate>=2&&bstate<=5&&actor==m)tile(1,y,UI_CURSOR);
    nameTag(2,y,memName(m));
    x=15;numTxt(b,php[m]);text(x+3-slen(b),y,b);text(x+3,y,"/");textN(x+4,y,mhpOf(m));
    text(23,y,"EN");numTxt(b,pen[m]);text(28-slen(b),y,b);
}
void drawFollowers(void);
void drawHero(void);
/* one 10-row battle panel: party (3 rows) + menu / message (5 rows). It sits at the bottom, or at the top when the
   fight is low on the screen, so the party and the foes are never under it. */
void drawBattle(void){
    u16 i,y,n,s,t=bpTop?0:18,m=t+4;
    clr();
    oamHideUsed();
    panel(0,t,32,10);
    for(i=0,y=t+1;i<3;i++)if(inParty(i)){hpLine(y,i);y++;}
    rect(1,m,30,1,UI_B);
    if(bstate==2){   /* phase 7: up to 3 columns of 4 entries; two are shown, the view scrolls to the cursor's column */
        u16 c0=menuSel>=8?1:0,c;
        if(shellT){text(22,m,"Shell");textN(28,m,shellT);}
        for(i=c0*4;i<menuN&&i<c0*4+8;i++){
            s=menuList[i];y=m+1+(i&3);c=i>>2;n=c==c0?3:17;
            if(s==100)text(n,y,"Item");else if(s==101)text(n,y,"Run");
            else{text(n,y,skName[s]);if(skCost[s])textN(n+12,y,skCost[s]);}
        }
        tile((menuSel>>2)==c0?2:16,m+1+(menuSel&3),UI_CURSOR);
        if(c0)text(1,m+4,"<");
        if(menuN>c0*4+8)text(30,m+4,">");
    }
    else if(bstate==3){text(2,m+1,"Which foe?");text(4,m+2,foeName[eT[tgtSel]]);text(4,m+3,"HP");textN(7,m+3,eHp[tgtSel]);text(16,m+4,"A: go  B: back");}
    else if(bstate==4){text(2,m+1,useItem?itName[useItem]:skName[curSk]);text(2,m+2,"Who?");text(8,m+2,memName(tgtSel));
        textN(8,m+3,php[tgtSel]);text(12,m+3,"HP");text(16,m+4,"A: go  B: back");}
    else if(bstate==5){   /* 4 rows; the list scrolls with the cursor */
        u16 top=itemSel<4?0:itemSel-3;
        for(i=0;i+top<itemN&&i<4;i++){n=itemIds[i+top];text(4,m+1+i,itName[n]);text(24,m+1+i,"x");textN(25,m+1+i,inv[n]);}
        tile(2,m+1+itemSel-top,UI_CURSOR);
        if(top)text(28,m+1,"^");if(top+4<itemN)text(28,m+4,"v");
    }
    else{textBig(2,m+1,msg1);textBig(2,m+3,msg2);if(tick&32)tile(29,m+4,UI_NEXT);}
    /* the fight happens where you stand: the party lines up beside the hero, facing the foes */
    {s16 d=ex0>px?-20:20;u16 fc=ex0>px?3:2;
     if(!(flash&&(flash&2)&&php[0]))chr32(0,sx(px),sy(py),cls,fc,php[0]?(tick>>4)&1:0);
     if(hasW)chr32(2,sx(px+d),sy(py-14),CH_WATERYS,fc,0);
     if(hasG)chr32(4,sx(px+d),sy(py+14),CH_GAMER,fc,0);
     if(dogShown())spr16(6,sx(px+d+d),sy(py),dogGfx(0),fc!=2,6);}
    for(i=0;i<ne;i++){
        if(!eHp[i])continue;
        if(eFlash&&(eFlash&2)&&(bstate==6)&&i==tgtSel)continue;
        sprFoe(16+i*9,sx(eX[i]),sy(eY[i])+((tick>>4)&1),eT[i],(tick>>4)&1,eX[i]>px);
    }
    if(bstate==3&&eAlive(tgtSel))spr16(45,sx(eX[tgtSel]),sy(eY[tgtSel])-14-foeBig[eT[tgtSel]]*16+((tick>>3)&1),SPR_CURSOR0,0,7);
    if(flash)flash--;
}
/* =================================================================== world: talking, chests, doors, looking */
void giveItem(u16 it,u16 n){u16 c=inv[it]+n;inv[it]=c>9?9:c;}
void openChest(u16 i){
    u16 k=chestKind[i],id=chestId[i],a=chestAmt[i];
    chestOpen[i>>3]|=1<<(i&7);sfx(SFX_CHEST);
    if(k==0){giveItem(id,a);strcpy(msg1,itName[id]);if(a>1){cat(msg1," x");catNum(msg1,a);}}
    else if(k==1){gold+=a;strcpy(msg1,"");catNum(msg1,a);cat(msg1," gold");}
    else if(k==2){giveGear(id);strcpy(msg1,gearName[id]);}
    else{setFlag(id);strcpy(msg1,id==F_ROOTKEY?"the Old Root Key":"Tuck's Lantern");}   /* key-item chests */
    say("","You found:",msg1,k==2?gearDesc[id]:"",52);
}
u16 chestIsOpen(u16 i){return (chestOpen[i>>3]>>(i&7))&1;}
void talkNpc(u16 i){
    u16 id=npcId[i];
    switch(id){
    case 1:   /* Meril: Sea Shells */
        if(!flag(F_MERIL_MET)){setFlag(F_MERIL_MET);startScene(S_MERIL_HELLO,N_MERIL_HELLO,37);}
        else startChoice(C_MERIL_MAIN,0);
        break;
    case 2:   /* Tuck: the mine quest */
        if(!flag(F_TUCK))startScene(S_TUCK_INTRO,N_TUCK_INTRO,42);
        else if(flag(F_FOREMAN))startScene(S_TUCK_DONE,N_TUCK_DONE,0);
        else if(flag(F_LANTERN)&&flag(F_EMBER))startScene(S_TUCK_READY,N_TUCK_READY,0);
        else startScene(S_TUCK_WAIT,N_TUCK_WAIT,0);
        break;
    case 3:startScene(S_SMITH_HELLO,N_SMITH_HELLO,41);break;
    case 4:startScene(S_PIP_HELLO,N_PIP_HELLO,43);break;
    case 5:startScene(S_MABEL_HELLO,N_MABEL_HELLO,39);break;
    case 6:   /* Deified: Sunder */
        if(flag(F_SUNDER))startScene(S_DEIFIED_AGAIN,N_DEIFIED_AGAIN,0);
        else startScene(S_DEIFIED_HELLO,N_DEIFIED_HELLO,35);
        break;
    case 7:   /* Akhir: heal / teach / wisdom */
        if(!flag(F_AKHIR_MET)){setFlag(F_AKHIR_MET);startScene(S_AKHIR_HELLO,N_AKHIR_HELLO,30);}
        else startChoice(C_AKHIR_MAIN,0);
        break;
    case 8:startChoice(C_CRYSTAL_SAVE,0);break;
    /* ---- phase 6: the Future (text: docs/text/future-*.txt) ---- */
    case 9:   /* Pip, the resistance leader: the main quest */
        if(!flag(F_PIP_MET))SC(PIP_INTRO,65);
        else if(!flag(F_OVERSEER))SC(PIP_WAIT1,0);
        else if(!flag(F_HEARTH))SC(PIP_COIL,0);
        else if(!flag(F_RECORDS)&&!flag(F_HRSHADE))SC(PIP_Q2,0);
        else if(!flag(F_HRSHADE))SC(PIP_Q3,0);
        else if(!flag(F_PIP_CARD))SC(PIP_CARD,67);
        else if(!flag(F_EXEC))SC(PIP_TOWER,0);
        else SC(PIP_AFTER,0);
        break;
    case 10:if(!flag(F_NELL_MET)){setFlag(F_NELL_MET);SC(NELL_HELLO,71);}else startChoice(C_NELL_MAIN,0);break;
    case 11:
        if(!flag(F_HEARTH))SC(BRINDLE_COLD,0);
        else if(!flag(F_BRINDLE))SC(BRINDLE_GIFT,69);
        else if(flag(F_EXEC))SC(BRINDLE_END,0);
        else SC(BRINDLE_AFTER,0);
        break;
    case 12:
        if(flag(F_EXEC))SC(DOT_3,0);else if(flag(F_HRSHADE))SC(DOT_2,0);else if(flag(F_HEARTH))SC(DOT_1,0);else SC(DOT_0,0);
        break;
    case 13:
        if(flag(F_EXEC))SC(GUS_4,0);else if(flag(F_HRSHADE))SC(GUS_3,0);else if(flag(F_GOLEM))SC(GUS_2,0);
        else if(flag(F_OVERSEER))SC(GUS_1,0);else SC(GUS_0,0);
        break;
    case 14:if(!flag(F_TILLY_MET)){setFlag(F_TILLY_MET);SC(TILLY_HELLO,72);}else startChoice(C_TILLY_MAIN,0);break;
    case 15:
        if(flag(F_HEARTH))SC(HEARTH_WARM,0);
        else if(flag(F_OVERSEER)){sfx(SFX_DOOR);SC(HEARTH_FIX,68);}
        else SC(HEARTH_COLD,0);
        break;
    case 16:   /* the loudspeaker: Picky's Snowstorm broadcasts in turn */
        if(flag(F_EXEC))SC(SPEAKER_OFF,0);else{startScene(S_SPEAKER_0+(spkIdx%NSPEAKER),1,0);spkIdx++;}
        break;
    case 17:if(flag(F_RECORDS))SC(RECORDS_AGAIN,0);else{sfx(SFX_CHEST);SC(RECORDS_READ,70);}break;
    case 18:if(flag(F_EXEC))SC(DESKBOT_2,0);else if(flag(F_GATE1))SC(DESKBOT_1,0);else SC(DESKBOT_0,0);break;
    case 19:if(flag(F_SW_A))SC(LEVER_DONE,0);else{sfx(SFX_DOOR);SC(LEVER_A,74);}break;
    case 20:if(flag(F_SW_B))SC(LEVER_DONE,0);else{sfx(SFX_DOOR);SC(LEVER_B,75);}break;
    case 21:SC(NOTE_READ,0);break;
    case 22:if(flag(F_PASSWORD))SC(PW_DONE,0);else SC(TERMINAL_HELLO,76);break;
    case 23:
        if(!flag(F_WADE))SC(WADE_GIFT,78);
        else if(flag(F_EXEC))SC(WADE_3,0);else if(flag(F_HRSHADE))SC(WADE_2,0);else if(flag(F_HEARTH))SC(WADE_1,0);else SC(WADE_0,0);
        break;
    case 24:if(flag(F_SITE0))SC(SITE0_AGAIN,0);else SC(SITE0,79);break;
    /* ---- phase 7: the Past (text: docs/text/past-*.txt) ---- */
    case 25:   /* Elder Rowan: the main quest (the three Pact Shards, the First Contract) */
        if(!flag(F_SITE0))SC(ROWAN_EARLY,0);
        else if(!flag(F_ROWAN_MET))SC(ROWAN_INTRO,101);
        else if(flag(F_FOUNDER))SC(ROWAN_AFTER,0);
        else if(flag(F_CONTRACT))SC(ROWAN_GO,0);
        else if(shards()==3)SC(ROWAN_CONTRACT,103);
        else SC(ROWAN_WAIT,115);
        break;
    case 26:if(!flag(F_FENNA_MET)){setFlag(F_FENNA_MET);SC(FENNA_HELLO,104);}else startChoice(C_FENNA_MAIN,0);break;
    case 27:if(!flag(F_MOSS_MET)){setFlag(F_MOSS_MET);SC(MOSS_HELLO,105);}else startChoice(C_MOSS_MAIN,0);break;
    case 28:if(!flag(F_THORNHORN))SC(BRAM_0,0);else if(!flag(F_BRAM))SC(BRAM_TEACH,106);else SC(BRAM_AFTER,0);break;
    case 29:if(flag(F_FOUNDER))SC(WREN_2,0);else if(shards())SC(WREN_1,0);else SC(WREN_0,0);break;
    case 30:if(flag(F_GRUDGE))SC(TAMSIN_1,0);else SC(TAMSIN_0,0);break;
    case 31:SC(STATUE,0);break;
    case 32:SC(FIREPIT,0);break;
    case 33:SC(PAWS,0);break;
    case 34:if(flag(F_THORNHORN))SC(SPRING_FLOW,0);else SC(SPRING_FROZEN,0);break;
    case 35:if(!flag(F_KEEPER_MET))SC(YSOLDE_HELLO,108);else if(flag(F_WRAITH))SC(YSOLDE_AFTER,0);else SC(YSOLDE_WAIT,0);break;
    case 36:if(flag(F_DAWN))SC(STANCE_AGAIN,0);else if(flag(F_SUNDER)){sfx(SFX_LEVELUP);SC(STANCE,109);}else SC(STANCE_NO,0);break;
    case 37:if(!flag(F_GRUDGE))SC(SHIPLOG_LOCKED,0);else if(!flag(F_LOG))SC(SHIPLOG,107);else SC(SHIPLOG_AGAIN,0);break;
    case 38:if(flag(F_RIDDLE))SC(RIDDLE_DONE,0);else SC(RIDDLE_HELLO,111);break;
    case 39:SC(SHRINE_STONE,0);break;
    }
}
void openShop(u16 t){
    u16 i;
    shopType=t;shopN=0;shopSel=0;ui=4;
    if(t==1)for(i=0;i<6;i++)shopIds[shopN++]=IT_SHELL+i;
    else if(t==2){shopIds[shopN++]=IT_TEA;shopIds[shopN++]=IT_PICNIC;shopIds[shopN++]=IT_FIZZ;}
    else if(t==4){shopIds[shopN++]=IT_COCOA;shopIds[shopN++]=IT_SOUP;shopIds[shopN++]=IT_REBOOT;shopIds[shopN++]=IT_FIZZ;shopIds[shopN++]=IT_TEA;}
    else if(t==5){for(i=GEAR_FUTURE;i<GEAR_PAST;i++)if(gearPrice[i])shopIds[shopN++]=i;}   /* Nell's Future gear */
    else if(t==6){for(i=GEAR_PAST;i<NGEAR;i++)if(gearPrice[i])shopIds[shopN++]=i;}        /* Fenna's Past gear */
    else if(t==7){shopIds[shopN++]=IT_HONEY;shopIds[shopN++]=IT_JAM;shopIds[shopN++]=IT_WATER;shopIds[shopN++]=IT_TEA;shopIds[shopN++]=IT_FIZZ;}
    else for(i=0;i<GEAR_FUTURE;i++)if(gearPrice[i])shopIds[shopN++]=i;
}
u16 shopGear(void){return shopType==3||shopType==5||shopType==6;}
u16 shopPrice(u16 k){return shopGear()?gearPrice[shopIds[k]]:itPrice[shopIds[k]];}
void shopBuy(void){
    u16 id=shopIds[shopSel],p=shopPrice(shopSel);
    if(shopGear()&&hasGear(id)){startScene(S_SHOP_HAVE,N_SHOP_HAVE,38);return;}
    if(gold<p){if(shopType==1)startScene(S_MERIL_POOR,N_MERIL_POOR,38);else startScene(S_SHOP_POOR,N_SHOP_POOR,38);return;}
    if(!shopGear()&&inv[id]>=9){if(shopType==1)startScene(S_MERIL_FULL,N_MERIL_FULL,38);else startScene(S_SHOP_FULL,N_SHOP_FULL,38);return;}
    gold-=p;sfx(SFX_CHEST);
    if(shopGear())giveGear(id);else inv[id]++;
    if(shopType==1)startScene(S_MERIL_THANKS,N_MERIL_THANKS,38);else startScene(S_SHOP_DONE,N_SHOP_DONE,38);
}
void closeShop(void){
    ui=0;
    if(shopType==2)startScene(S_MABEL_BYE,N_MABEL_BYE,0);
    else if(shopType==3)startScene(S_SMITH_BYE,N_SMITH_BYE,0);
    else if(shopType>=6)SC(FENNA_BYE,0);
    else if(shopType>=4)SC(NELL_BYE,0);
}
void updateShop(void){
    if(pressed&KEY_UP&&shopSel>0){shopSel--;sfx(SFX_MOVE);}
    if(pressed&KEY_DOWN&&shopSel+1<shopN){shopSel++;sfx(SFX_MOVE);}
    if(pressed&KEY_B){sfx(SFX_CANCEL);closeShop();return;}
    if(pressed&KEY_A){sfx(SFX_CONFIRM);ui=0;startChoice(shopType==1?C_MERIL_BUY:C_SHOP_BUY,0);}
}
void drawShop(void){
    u16 i,id;char *nm;
    panel(0,0,32,4);
    text(2,1,shopType==1?"Meril's Sea Shells":(shopType==2?"Tea House":(shopType>=6?"Fenna's Stall":(shopType>=4?"Nell's Salvage":"Brindle's Smithy"))));
    text(2,2,"Gold");textN(7,2,gold);
    panel(0,4,32,shopN+2);
    for(i=0;i<shopN;i++){
        id=shopIds[i];nm=shopGear()?gearName[id]:itName[id];
        text(3,5+i,nm);textN(22,5+i,shopPrice(i));text(25,5+i,"g");
        if(shopGear()){if(hasGear(id))text(27,5+i,"OK");}
        else{text(27,5+i,"x");textN(28,5+i,inv[id]);}
    }
    tile(1,5+shopSel,UI_CURSOR);
    panel(0,20,32,8);
    id=shopIds[shopSel];
    if(shopType==1){u16 b=S_MERIL_D0+(id-IT_SHELL);text(3,22,D[b*4+1]);text(3,23,D[b*4+2]);text(3,24,D[b*4+3]);}
    else text(3,22,shopGear()?gearDesc[id]:itDesc[id]);
    text(3,26,"A: buy   B: leave");
}
/* Start menu: party, gold, goal, Items / Talk / Save / Close */
void openMenu(void){ui=3;menuSel=0;menuSub=0;sfx(SFX_CONFIRM);}
void drawMenu(void){
    u16 m,y=1,i;
    panel(0,0,32,16);
    for(m=0;m<3;m++)if(inParty(m)){
        nameTag(2,y,memName(m));text(15,y,"Lv");textN(18,y,lv[m]);text(22,y,"XP");textN(25,y,needXp(m)-xp[m]);
        text(3,y+1,"HP");textN(6,y+1,php[m]);text(9,y+1,"/");textN(10,y+1,mhpOf(m));
        text(15,y+1,"EN");textN(18,y+1,pen[m]);text(22,y+1,"A");textN(23,y+1,atkOf(m));text(26,y+1,"D");textN(27,y+1,defOf(m));
        y+=3;
    }
    goal();nameTag(2,10,"NEXT");text(21,10,"Gold");textN(26,10,gold);
    textBig(2,11,g1);textBig(2,13,g2);
    panel(0,16,32,12);
    if(menuSub==0){
        for(i=0;i<4;i++)textBig(4,17+i*2,chOpt[C_MENU_MAIN*4+i]);
        bigCursor(2,17+menuSel*2);
        text(14,17,"XP = to next level");text(14,18,"A attack D defense");
    }
    else if(menuSub==1){
        if(!itemN)text(4,17,"The bag is empty.");
        itemTop=itemSel<7?0:itemSel-6;
        for(i=0;i+itemTop<itemN&&i<7;i++){m=itemIds[i+itemTop];text(4,17+i,itName[m]);text(24,17+i,"x");textN(25,17+i,inv[m]);}
        if(itemN)tile(2,17+itemSel-itemTop,UI_CURSOR);
        if(itemTop)text(28,17,"^");if(itemTop+7<itemN)text(28,23,"v");
        if(itemN)text(3,25,itDesc[itemIds[itemSel]]);
        text(3,26,"A: use   B: back");
    }
    else{
        text(3,17,itName[useItem]);text(3,18,"Who?");text(5,19,memName(tgtSel));text(5,20,"HP");textN(8,20,php[tgtSel]);
        text(3,26,"A: use   B: back");
    }
}
void banter(void){
    u16 k=banterIdx++;
    if(hasW&&hasG&&(k%5)==4){startScene(S_DUO_TALK,N_DUO_TALK,0);return;}
    if(hasW&&(!hasG||(k&1)==0)){startScene(S_WBAN_0+((k>>1)%6),1,0);return;}
    if(hasG){startScene(S_GBAN_0+((k>>1)%6),1,0);return;}
    say("","No one to talk with yet.","","",0);
}
void updateMenu(void){
    u16 i;
    if(menuSub==0){
        if(pressed&KEY_UP&&menuSel>0){menuSel--;sfx(SFX_MOVE);}
        if(pressed&KEY_DOWN&&menuSel<3){menuSel++;sfx(SFX_MOVE);}
        if(pressed&(KEY_B|KEY_START)){ui=0;sfx(SFX_CANCEL);return;}
        if(pressed&KEY_A){
            sfx(SFX_CONFIRM);
            if(menuSel==0){itemN=0;for(i=1;i<NITEM;i++)if(inv[i])itemIds[itemN++]=i;itemSel=0;menuSub=1;}
            else if(menuSel==1){ui=0;banter();}
            else if(menuSel==2){saveGame();ui=0;startScene(S_GAME_SAVED,N_GAME_SAVED,53);}
            else ui=0;
        }
        return;
    }
    if(menuSub==1){
        if(pressed&KEY_UP&&itemSel>0){itemSel--;sfx(SFX_MOVE);}
        if(pressed&KEY_DOWN&&itemSel+1<itemN){itemSel++;sfx(SFX_MOVE);}
        if(pressed&KEY_B){menuSub=0;sfx(SFX_CANCEL);return;}
        if(pressed&KEY_A&&itemN){
            useItem=itemIds[itemSel];
            if(itKind[useItem]==4){sfx(SFX_CANCEL);ui=0;say("","Sea Shells work in","battle (4 turns).","",53);return;}
            if(itKind[useItem]==5){sfx(SFX_CANCEL);ui=0;say("","Reboot Kits work in battle,","on a friend who is down.","",53);return;}
            if(itKind[useItem]==2){useItemIn(useItem,0);ui=0;say("",msg1,msg2,"",53);return;}
            tgtSel=0;menuSub=2;sfx(SFX_CONFIRM);
        }
        return;
    }
    if(pressed&(KEY_UP|KEY_DOWN)){for(i=0;i<3;i++){tgtSel=(tgtSel+((pressed&KEY_DOWN)?1:2))%3;if(inParty(tgtSel))break;}sfx(SFX_MOVE);}
    if(pressed&KEY_B){menuSub=1;sfx(SFX_CANCEL);return;}
    if(pressed&KEY_A){useItemIn(useItem,tgtSel);ui=0;say("",msg1,msg2,"",53);}
}
/* Akhir / Deified / Meril / Mabel / crystal menus */
void choiceDone(u16 id,u16 s){
    switch(id){
    case C_AKHIR_MAIN:
        if(s==0)startScene(S_AKHIR_HEAL,N_AKHIR_HEAL,31);
        else if(s==1)startChoice(C_AKHIR_LEARN,0);
        else startScene(S_AKHIR_WISDOM,N_AKHIR_WISDOM,32);
        break;
    case C_AKHIR_LEARN:
        if(s==0){   /* Mend: for Waterys (a Priest hero already knows it) */
            if(!hasW&&cls!=3)startScene(S_AKHIR_WHO,N_AKHIR_WHO,0);
            else if(!hasW||flag(F_MEND_W))startScene(S_AKHIR_KNOWN,N_AKHIR_KNOWN,0);
            else startScene(S_AKHIR_MEND,N_AKHIR_MEND,33);
        }
        else if(s==1){
            if(!hasW&&cls!=3)startScene(S_AKHIR_WHO,N_AKHIR_WHO,0);
            else if((!hasW||flag(F_KIND_W))&&(cls!=3||flag(F_KIND_H)))startScene(S_AKHIR_KNOWN,N_AKHIR_KNOWN,0);
            else startScene(S_AKHIR_KIND,N_AKHIR_KIND,34);
        }
        else startChoice(C_AKHIR_MAIN,0);
        break;
    case C_DEIFIED_LEARN:
        if(s==0)startScene(S_DEIFIED_LEARNED,N_DEIFIED_LEARNED,36);
        break;
    case C_MERIL_MAIN:if(s==0)openShop(1);break;
    case C_MERIL_BUY:case C_SHOP_BUY:
        if(s==0)shopBuy();else ui=4;
        break;
    case C_MABEL_MAIN:
        if(s==0){healAll();saveGame();sfx(SFX_HEAL);startScene(S_MABEL_REST,N_MABEL_REST,0);}
        else if(s==1)openShop(2);
        else startScene(S_MABEL_BYE,N_MABEL_BYE,0);
        break;
    case C_CRYSTAL_SAVE:
        if(s==0){saveGame();sfx(SFX_HEAL);startScene(S_CRYSTAL_SAVED,N_CRYSTAL_SAVED,0);}
        break;
    /* phase 6 */
    case C_NELL_MAIN:if(s==0)openShop(5);else if(s==1)openShop(4);else SC(NELL_BYE,0);break;
    case C_TILLY_MAIN:
        if(s==0){healAll();saveGame();sfx(SFX_HEAL);SC(TILLY_REST,0);}
        else SC(TILLY_BYE,0);
        break;
    case C_TERMINAL_PW:
        if(s==1){sfx(SFX_CHEST);SC(PW_OK,77);}
        else if(s<3){sfx(SFX_CANCEL);SC(PW_WRONG,0);}
        break;
    /* phase 7 */
    case C_FENNA_MAIN:if(s==0)openShop(6);else if(s==1)openShop(7);else SC(FENNA_BYE,0);break;
    case C_MOSS_MAIN:
        if(s==0){healAll();saveGame();sfx(SFX_HEAL);SC(MOSS_REST,0);}
        else SC(MOSS_BYE,0);
        break;
    case C_RIDDLE:
        if(s==1){sfx(SFX_CHEST);SC(RIDDLE_OK,112);}
        else if(s<3){sfx(SFX_CANCEL);SC(RIDDLE_WRONG,0);}
        break;
    }
}
void tryInteract(void){
    u16 k,i,bx,by;s16 ox,oy,hxc=px+8,hyc=py+13,dx,dy;char c;
    /* NPCs */
    for(k=0;k<nmNpc;k++){
        i=mNpc[k];ox=npcX[i]*8+4;oy=npcY[i]*8+3;dx=hxc-ox;dy=hyc-oy;
        if(dx>-20&&dx<20&&dy>-22&&dy<22){talkNpc(i);return;}
    }
    /* chests */
    for(k=0;k<nmChest;k++){
        i=mChest[k];ox=chestX[i]*8+4;oy=chestY[i]*8+3;dx=hxc-ox;dy=hyc-oy;
        if(dx>-18&&dx<18&&dy>-20&&dy<20){
            if(chestIsOpen(i))say("","The chest is empty.","","",0);else openChest(i);
            return;
        }
    }
    /* story people */
    if(mapId==GAMER_MAP&&!hasG&&near(GAMER_X*8-4,GAMER_Y*8-9,26)){
        if(!flag(F_GULLS)){pendBoss=0;startScene(bossScene[0],bossSceneN[0],48);}
        else startScene(S_GAMER_JOIN,N_GAMER_JOIN,20);
        return;
    }
    if(mapId==HUB_ID&&!hasW&&near(96,64,26)){
        if(qstate==0)startScene(S_Q59001_A,N_Q59001_A,1);
        else if(qstate==3)startScene(S_Q59001_TURNIN,N_Q59001_TURNIN,7);
        else if(qstate==4)startScene(S_WATERYS_JOIN,N_WATERYS_JOIN,21);
        else startScene(S_HUB_HINT,N_HUB_HINT,0);
        return;
    }
    if(mapId==HUB_ID&&near(200,48,22)){startScene(S_HUB_SIGN2,N_HUB_SIGN2,0);return;}
    for(k=0;k<nmSign;k++){i=mSign[k];if(near(signX[i]<<3,signY[i]<<3,22)){startScene(signScene[i],signN[i],0);return;}}
    if(mapId==GROVE_ID&&!gateOpen&&near(118,64,34)){
        if(qstate<1)startScene(S_GATE_LOCKED,N_GATE_LOCKED,0);
        else if(cls==0)startScene(S_GATE_MAGE,N_GATE_MAGE,9);
        else if(cls==1)startScene(S_GATE_WARRIOR,N_GATE_WARRIOR,9);
        else if(cls==2)startScene(S_GATE_ROGUE,N_GATE_ROGUE,9);
        else startScene(S_GATE_PRIEST,N_GATE_PRIEST,9);
        return;
    }
    /* overworld: A on an entrance icon goes in */
    if(mapIsOw[mapId]&&trigAt()){for(k=0;k<NENT;k++)if(entMap[k]==mapId&&entX[k]==feetX()&&entY[k]==feetY()){doorPending=1;gotoFeet(entTo[k],mapSpawnX[entTo[k]],mapSpawnY[entTo[k]]);return;}}
    /* the tile in front of you */
    bx=feetX();by=feetY();
    if(face==0)by++;else if(face==1)by--;else if(face==2)bx--;else bx++;
    c=tileChar(bx,by);
    if(face==1&&c!='D'&&c!='W'&&c!='Y'){char c2=tileChar(bx,by-1);if(c2=='D'||c2=='Y'){c=c2;by--;}}
    for(k=0;k<NDOOR;k++)if(doorMap[k]==mapId&&doorX[k]==bx&&doorY[k]==by){
        if(doorTo[k]!=255){doorPending=1;gotoFeet(doorTo[k],mapSpawnX[doorTo[k]],mapSpawnY[doorTo[k]]);}
        else startScene(doorScene[k],1,0);
        return;
    }
    if(c=='G'||c=='J'){   /* phase 6: a closed gate */
        if(mapId==HOLLOW_ID){if(flag(F_CONTRACT))SC(CDOOR_OPEN,110);else SC(CDOOR_LOCKED,0);return;}   /* phase 7 */
        if(mapId==B2_ID){if(c=='J'&&flag(F_ROOTKEY))SC(ROOTGATE_OPEN,113);else if(c=='J')SC(ROOTGATE_LOCKED,0);else SC(LOOK_ROOTS,0);return;}
        if(mapId==TOWER_ID){if(flag(F_HRSHADE))SC(TOWER_GATE_SWIPE,73);else SC(TOWER_GATE_LOCKED,0);}
        else if(mapId==FRUINS_ID)SC(LOOK_PAYWALL,0);
        else if(mapId==T3_ID)SC(LOOK_SERVER_DOOR,0);
        else SC(LOOK_LASER,0);
        return;
    }
    if(c=='S'&&mapId==FCAVE_ID){SC(LOOK_CABINET,0);return;}
    if(c=='C'&&mapId==T4_ID){SC(LOOK_TABLE,0);return;}
    if(c=='L'&&(mapId==TOWER_ID||mapId==T2_ID||mapId==T3_ID||mapId==T4_ID)){SC(LOOK_TOWERWALL,0);return;}
    if(c=='Y'&&mapId==TEMPLE_ID){if(flag(F_WRAITH))SC(ALTAR_LIT,0);else SC(ALTAR_DIM,0);return;}   /* phase 7 */
    if(c=='Y'&&mapId==FSHRINE_ID){if(flag(F_EXEC))SC(ALTAR_FUTURE_WARM,0);else SC(ALTAR_FUTURE,0);return;}
    if(c=='W'){
        if(flag(F_EMBER))startScene(S_ICEWALL_MELT,N_ICEWALL_MELT,46);
        else startScene(S_LOOK_ICEWALL,N_LOOK_ICEWALL,0);
        return;
    }
    if(c=='Y'&&mapId==SHRINE_ID&&flag(F_WARDEN)&&!flag(F_EMBER)){sfx(SFX_CHEST);startScene(S_ALTAR_EMBER,N_ALTAR_EMBER,47);return;}
    if(c=='D'&&mapEra[mapId]!=1){if(mapEra[mapId]==0)startScene(S_LOOK_DOOR_PAST,1,0);else startScene(S_LOOK_DOOR_FUTURE,1,0);return;}
    for(k=0;lookChar[k];k++)if(lookChar[k]==c){startScene(lookScene[k],1,0);return;}
}
/* phase 7: how many Pact Shards you have (a box after each mini-boss and after asking Elder Rowan) */
void shardMsg(void){
    strcpy(msg1,"Pact Shards: ");catNum(msg1,shards());cat(msg1," of 3");
    say("",msg1,shards()==3?"Bring them to Elder Rowan.":"(Elder Rowan, Village A)","",52);
}
void sceneDone(void){
    u16 m;
    switch(dAct){
    case 1:startScene(S_Q59001_B,N_Q59001_B,2);break;
    case 2:startScene(S_Q59001_C,N_Q59001_C,3);break;
    case 3:qstate=1;saveGame();break;
    case 4:qstate=2;saveGame();break;
    case 6:qstate=3;finaleShown=1;saveGame();break;
    case 7:mode=5;sel=0;break;
    case 8:ending=1;break;
    case 9:gateOpen=1;uploadMap();saveGame();break;
    case 10:startScene(S_STOP_GROVE_OBJ,N_STOP_GROVE_OBJ,4);break;
    case 11:startScene(S_FINALE,N_FINALE,6);break;
    case 20:hasG=1;lv[2]=lv[0];xp[2]=0;php[2]=mhpOf(2);pen[2]=menOf(2);sfx(SFX_LEVELUP);saveGame();break;
    case 21:hasW=1;lv[1]=lv[0];xp[1]=0;php[1]=mhpOf(1);pen[1]=menOf(1);sfx(SFX_LEVELUP);saveGame();break;
    case 30:startChoice(C_AKHIR_MAIN,0);break;
    case 31:healAll();sfx(SFX_HEAL);startScene(S_AKHIR_HEALED,N_AKHIR_HEALED,0);break;
    case 32:m=wisdomIdx%12;wisdomIdx++;startScene(S_AKHIR_W0+m,1,0);break;
    case 33:setFlag(F_MEND_W);sfx(SFX_LEVELUP);say("","Waterys learned Mend!","","",0);break;
    case 34:
        if(hasW)setFlag(F_KIND_W);if(cls==3)setFlag(F_KIND_H);sfx(SFX_LEVELUP);
        say("",hasW&&cls==3?"Waterys and you learned":(hasW?"Waterys learned":"You learned"),"Kind Light!","",0);break;
    case 35:startChoice(C_DEIFIED_LEARN,0);break;
    case 36:setFlag(F_SUNDER);sfx(SFX_LEVELUP);say("",hasG?"You and Gamersnacks":"You learned Sunder!",hasG?"learned Sunder!":"","",0);break;
    case 37:startChoice(C_MERIL_MAIN,0);break;
    case 38:ui=4;break;
    case 39:startChoice(C_MABEL_MAIN,0);break;
    case 41:openShop(3);break;
    case 42:setFlag(F_TUCK);saveGame();break;
    case 43:goal();say("PIP",g1,g2,"",0);break;
    case 45:doorPending=1;gotoFeet(mapOw[MINE_ID],mapEntX[MINE_ID],mapEntY[MINE_ID]);break;
    case 46:setFlag(F_MELTED);sfx(SFX_DOOR);uploadMap();saveGame();break;
    case 47:setFlag(F_EMBER);saveGame();say("","Got the Warm Ember!","","",0);break;
    case 48:   /* boss intro done: fight */
        {u16 b=pendBoss,g=foeBig[formT[bossForm[b]*3]];s16 bx=bossX[b]*8-4;ex0=bx>(s16)px?px+28+g*14:px-28-g*14;ey0=bossY[b]*8-9;startBattle(bossForm[b],254,b);}
        break;
    case 49:setFlag(F_PORTAL);doorPending=1;gotoFeet(PORTAL_ID,mapSpawnX[PORTAL_ID],mapSpawnY[PORTAL_ID]);break;
    case 52:saveGame();break;
    case 53:ui=3;menuSub=0;break;
    /* ---- phase 6: the Future ---- */
    case 60:if(!hasG)SC(LEARN_LATER,52);else saveGame();break;                      /* Overseer: Heat Coil, Family Size */
    case 61:uploadMap();saveGame();break;                                            /* Season Golem: the paywall opens */
    case 62:if(!hasW)SC(LEARN_LATER,52);else saveGame();break;                      /* HR Shade: keycard, Spring Rain */
    case 63:SC(EXEC_AFTER2,64);break;
    case 64:doorPending=1;gotoFeet(FTOWN_ID,16,16);break;                            /* back to a sunny Frozen Town A */
    case 65:SC(PIP_INTRO2,66);break;
    case 66:setFlag(F_PIP_MET);saveGame();break;
    case 67:setFlag(F_PIP_CARD);giveItem(IT_COCOA,3);giveItem(IT_REBOOT,2);sfx(SFX_CHEST);saveGame();break;
    case 68:setFlag(F_HEARTH);sfx(SFX_HEAL);saveGame();break;
    case 69:setFlag(F_BRINDLE);gearBits|=1<<GEAR_HEADBAND;sfx(SFX_LEVELUP);
        say("",hasG?"Gamersnacks learned":"(For Gamersnacks, once","MEGA CRUNCH!",hasG?"(one big hit)":"he joins: MEGA CRUNCH)",52);break;
    case 70:setFlag(F_RECORDS);sfx(SFX_LEVELUP);SC(RECORDS_LEARN,hasW?52:81);break;
    case 71:startChoice(C_NELL_MAIN,0);break;
    case 72:startChoice(C_TILLY_MAIN,0);break;
    case 73:setFlag(F_GATE1);sfx(SFX_DOOR);uploadMap();saveGame();break;
    case 74:setFlag(F_SW_A);uploadMap();saveGame();break;
    case 75:setFlag(F_SW_B);uploadMap();saveGame();break;
    case 76:startChoice(C_TERMINAL_PW,0);break;
    case 77:setFlag(F_PASSWORD);sfx(SFX_DOOR);uploadMap();saveGame();break;
    case 78:setFlag(F_WADE);giveItem(IT_SOUP,1);sfx(SFX_CHEST);saveGame();break;
    case 79:setFlag(F_SITE0);sfx(SFX_LEVELUP);saveGame();break;
    case 80:setFlag(F_FUT_ARRIVED);saveGame();break;
    case 81:SC(LEARN_LATER,52);break;
    /* ---- phase 7: the Past ---- */
    case 90:if(!hasG)SC(PAST_LEARN_LATER,115);else shardMsg();break;              /* Thornhorn: shard, Boulder Bash */
    case 91:shardMsg();break;                                                     /* First Mate Grudge: shard */
    case 92:if(!hasW)SC(PAST_LEARN_LATER,115);else shardMsg();break;              /* Frost Wraith: shard, Sanctuary */
    case 93:SC(FOUNDER_AFTER2,94);break;
    case 94:doorPending=1;gotoFeet(VILLAGE_ID,16,16);SC(ROWAN_END,95);break;     /* the sun rises over Village A */
    case 95:setFlag(F_PAST_END);saveGame();mode=8;playSong(SONG_EPIC);playOrder(EPIC_FINALE);break;   /* v7: the finale theme */      /* the "to be continued" card */
    case 100:setFlag(F_PAST_ARRIVED);saveGame();break;
    case 101:SC(ROWAN_INTRO2,102);break;
    case 102:setFlag(F_ROWAN_MET);saveGame();break;
    case 103:setFlag(F_CONTRACT);sfx(SFX_CHEST);saveGame();break;
    case 104:startChoice(C_FENNA_MAIN,0);break;
    case 105:startChoice(C_MOSS_MAIN,0);break;
    case 106:setFlag(F_BRAM);sfx(SFX_LEVELUP);
        say("",hasG?"Gamersnacks learned":"(For Gamersnacks, once","PICNIC FEAST!",hasG?"(heals the whole party)":"he joins: PICNIC FEAST)",52);break;
    case 107:setFlag(F_LOG);saveGame();break;
    case 108:setFlag(F_KEEPER_MET);saveGame();break;
    case 109:setFlag(F_DAWN);saveGame();break;
    case 110:setFlag(F_CDOOR);sfx(SFX_DOOR);uploadMap();saveGame();break;
    case 111:startChoice(C_RIDDLE,0);break;
    case 112:setFlag(F_RIDDLE);sfx(SFX_DOOR);uploadMap();saveGame();break;
    case 113:setFlag(F_ROOTGATE);sfx(SFX_DOOR);uploadMap();saveGame();break;
    case 115:shardMsg();break;
    }
}
/* field enemies: patrol 8 px each way around their spot */
u16 foePos(u16 i,u16 *x,u16 *y){
    u16 t=((tick>>2)+i*7)&31,w=t<16?t:31-t;
    *x=(foeX[i]<<3)-12+w;*y=(foeY[i]<<3)-9;return t<16;
}
void onTrigger(u16 c){
    u16 i;
    if(mapIsOw[mapId]){
        for(i=0;i<NENT;i++)if(entMap[i]==mapId&&entX[i]==feetX()&&entY[i]==feetY()){
            doorPending=1;gotoFeet(entTo[i],mapSpawnX[entTo[i]],mapSpawnY[entTo[i]]);return;
        }
        return;
    }
    if(c=='Q'){
        if(!flag(F_FOREMAN)){startScene(S_PORTAL_CLOSED,N_PORTAL_CLOSED,0);return;}
        if(!flag(F_PORTAL)){playSong(SONG_EPIC);startScene(S_PORTAL_OPEN,N_PORTAL_OPEN,49);return;}   /* v7: the portal reveal theme */
        doorPending=1;gotoFeet(PORTAL_ID,mapSpawnX[PORTAL_ID],mapSpawnY[PORTAL_ID]);return;
    }
    if(c=='Z'||c=='z'){   /* ladders and stairs (tools/world.py STAIRS): arrive on the other end, latched */
        for(i=0;i<NSTAIR;i++)if(stMap[i]==mapId&&stX[i]==feetX()&&stY[i]==feetY()){doorPending=1;gotoFeet(stTo[i],stTx[i],stTy[i]);return;}
        return;
    }
    doorPending=1;
    if(c=='a'){gotoFeet(OW_PAST,arriveX[0],arriveY[0]);return;}
    if(c=='c'){gotoFeet(OW_FUTURE,arriveX[2],arriveY[2]);return;}
    if(c=='b'||(c=='X'&&mapId==PORTAL_ID)){gotoFeet(HUB_ID,28,21);return;}   /* on the portal door, latched */
    /* back on the overworld ON the entrance icon (latched: step off it, then any direction is free) */
    if(c=='X'){gotoFeet(mapOw[mapId],mapEntX[mapId],mapEntY[mapId]);return;}
}
void worldLogic(void){
    u16 sp=2,i,k,t,x,y;
    moving=0;
    if(dlg){updateDialogue();return;}
    if(ui==2){updateChoice();return;}
    if(ui==3){updateMenu();return;}
    if(ui==4){updateShop();return;}
    /* arrival checks */
    if(mapId==MINE_ID&&!flag(F_LANTERN)){startScene(S_MINE_DARK,N_MINE_DARK,45);return;}
    if(mapId==MINE_ID&&!flag(F_MINE_LIT)){setFlag(F_MINE_LIT);startScene(S_MINE_LIT,N_MINE_LIT,0);return;}
    if(mapEra[mapId]==2&&!flag(F_FUT_ARRIVED)){   /* first steps in the Future (a save already inside a Future place counts too) */
        if(mapId==OW_FUTURE){SC(FUT_ARRIVE,80);return;}
        setFlag(F_FUT_ARRIVED);
    }
    if(mapEra[mapId]==0&&!flag(F_PAST_ARRIVED)){  /* phase 7: first steps in the Past */
        if(mapId==OW_PAST){SC(PAST_ARRIVE,100);return;}
        setFlag(F_PAST_ARRIVED);
    }
    if(pressed&KEY_START){openMenu();return;}
    if(keys&KEY_LEFT){stepX(-sp);face=2;moving=1;}
    if(keys&KEY_RIGHT){stepX(sp);face=3;moving=1;}
    if(keys&KEY_UP){stepY(-sp);if(!(keys&(KEY_LEFT|KEY_RIGHT)))face=1;moving=1;}
    if(keys&KEY_DOWN){stepY(sp);if(!(keys&(KEY_LEFT|KEY_RIGHT)))face=0;moving=1;}
    if(moving&&(px!=hx[hhead]||py!=hy[hhead])){hhead=(hhead+1)&31;hx[hhead]=px;hy[hhead]=py;}
    camera();
    if(runCool)runCool--;
    /* entrances, exits, portal door, ladders and time pads: fire once when stepped on */
    t=trigAt();
    if(t&&t!=lastTrig){lastTrig=t;onTrigger(t);return;}
    lastTrig=t;
    /* field enemies: touch = fight right here */
    if(!runCool)for(k=0;k<nmFoe;k++){
        i=mFoe[k];if(foeDead[i])continue;
        foePos(i,&x,&y);
        if(near(x,y,12)){
            /* the foe hops back a little so both sides of the fight are visible */
            ex0=(x<px)?(x>28?x-28:0):x+28;ey0=y;startBattle(foeForm[i],i,255);return;
        }
    }
    /* mini-bosses / boss: an intro scene, then the fight */
    if(mBoss!=255&&near(bossX[mBoss]*8-4,bossY[mBoss]*8-9,18+foeBig[formT[bossForm[mBoss]*3]]*8)&&!runCool){pendBoss=mBoss;startScene(bossScene[mBoss],bossSceneN[mBoss],48);return;}
    if(pressed&KEY_A){tryInteract();return;}
    if(mapId==HUB_ID){
        if(px>240){gotoMap(GROVE_ID,8,76);saveGame();}
    }
    else if(mapId==GROVE_ID){
        if(px<2){gotoMap(HUB_ID,232,100);saveGame();}
        if(px>240){gotoMap(RUINS_ID,8,76);saveGame();}
        if(gateOpen&&!foeDown&&near(190,100,16)){ex0=190+28;ey0=100;startBattle(F_QUEST_MOSS,255,255);}
        if(foeDown&&qstate==1&&px>200&&py<100)startScene(S_GROVE_CLUE,N_GROVE_CLUE,10);
    }
    else if(mapId==RUINS_ID){
        if(px<2){gotoMap(GROVE_ID,232,76);saveGame();}
        if(qstate==2&&px>110&&!finaleShown&&px<170){startScene(S_RUINS_ARRIVE,N_RUINS_ARRIVE,0);finaleShown=2;}
        if(qstate==2&&px>176)startScene(S_FINALE,N_FINALE,6);
    }
}
u16 dogGfx(u16 f){if(coat==1)return f?SPR_DOG11:SPR_DOG10;if(coat==2)return f?SPR_DOG21:SPR_DOG20;return f?SPR_DOG01:SPR_DOG00;}
u16 dogShown(void){
    if(qstate==4)return 1;
    if(qstate<1||qstate>2)return 0;
    if(mapId==RUINS_ID)return qstate==2&&px<=176;
    return 1;
}
u16 step(void){return moving?((tick>>3)&1):0;}
void drawHero(void){if(mode==4&&flash&&(flash&2)&&php[0])return;chr32(0,sx(px),sy(py),cls,face,step());}
/* direction a follower walks: from its trail positions */
u16 trailDir(u16 j){
    u16 a=(j-3)&31;s16 dx=(s16)hx[j]-(s16)hx[a],dy=(s16)hy[j]-(s16)hy[a];
    if(!dx&&!dy)return face;
    if((dx<0?-dx:dx)>(dy<0?-dy:dy))return dx<0?2:3;
    return dy<0?1:0;
}
/* party snake: Waterys, then Gamersnacks, then the dog, each a few steps behind on the hero's own path */
void drawFollowers(void){
    u16 k=1,j,d;
    if(hasW){j=(hhead-6*k)&31;chr32(2,sx(hx[j]),sy(hy[j]),CH_WATERYS,trailDir(j),step());k++;}
    if(hasG){j=(hhead-6*k)&31;chr32(4,sx(hx[j]),sy(hy[j]),CH_GAMER,trailDir(j),step());k++;}
    if(dogShown()){j=(hhead-6*k)&31;d=trailDir(j);spr16(6,sx(hx[j]),sy(hy[j]),dogGfx(step()),d!=2,6);}
}
void drawFoes(void){
    u16 i,k,x,y,r,t;
    for(k=0;k<nmFoe;k++){
        i=mFoe[k];if(foeDead[i])continue;
        r=foePos(i,&x,&y);t=foeType[i];
        if(runCool&&(tick&4))continue;
        if(foeBig[t])sprFoe(56,sx(x),sy(y),t,0,0);
        else spr16(16+k,sx(x),sy(y)+((tick>>4)&1),foeG(t,(tick>>4)&1),r,foeP(t));
    }
}
u16 setX(u16 k){return setExtra[mapSet[mapId]*3+k];}
void drawWorld(void){
    u16 k,i,key=(dlg||ui?1:0)|(mapId<<1)|((mapIsOw[mapId]&&trigAt())?0x100:0),x,y;
    /* phase 6: full-screen menus / shops are redrawn only when something on them changes (a full redraw takes
       several frames on real hardware timing, and a quick button tap could be missed) */
    if((ui==3||ui==4)&&!dlg){
        if(ui==cUi&&menuSel==cA&&menuSub==cB&&itemSel==cC&&tgtSel==cD&&shopSel==cE)return;
        cUi=ui;cA=menuSel;cB=menuSub;cC=itemSel;cD=tgtSel;cE=shopSel;
        clr();oamHideUsed();
        if(ui==3)drawMenu();else drawShop();
        return;
    }
    cUi=0xffff;
    /* the overlay only changes with the map, a dialogue or a menu: clear/redraw it then, not every frame */
    if(key!=ovlKey||dlg||ui){
        clr();ovlKey=key;
        if(mapIsOw[mapId]){
            panel(0,0,10,3);text(1,1,eraName[mapEra[mapId]]);
            if(trigAt()&&!dlg&&!ui){for(i=0;i<NENT;i++)if(entMap[i]==mapId&&entX[i]==feetX()&&entY[i]==feetY()){
                panel(12,0,20,3);text(13,1,mapName[entTo[i]]);}}
        }
    }
    oamHideUsed();
    if(ui==3||ui==4){if(ui==3)drawMenu();else drawShop();return;}   /* full-screen menus: no sprites over them */
    if(mapId==HUB_ID){
        if(!hasW)chr32(8,sx(96),sy(64),CH_WATERYS,0,0);
        spr16(10,sx(200),sy(48),SPR_SIGN0,0,7);
        if(qstate==0)spr16(11,sx(170),sy(90),(tick&16)?SPR_SPARKLE1:SPR_SPARKLE0,0,7);
    }
    if(mapId==GROVE_ID){
        if(gateOpen&&!foeDown)spr16(12,sx(190),sy(100)+((tick>>4)&1),foeG(T_MOSSLING,0),1,foeP(T_MOSSLING));
        if(foeDown&&qstate==1)spr16(12,sx(224),sy(72),(tick&16)?SPR_SPARKLE1:SPR_SPARKLE0,0,7);
    }
    if(mapId==RUINS_ID){
        if(qstate==2||qstate==3||qstate==4){
            if(qstate>=3||px>110){spr16(12,sx(192),sy(92),setX(0),1,7);spr16(13,sx(176),sy(80),setX(1),0,7);spr16(14,sx(208),sy(80),setX(2),1,7);}
        }
    }
    if(mapId==GAMER_MAP&&!hasG)chr32(8,sx(GAMER_X*8-4),sy(GAMER_Y*8-9),CH_GAMER,2,0);
    for(k=0;k<nmNpc;k++){
        i=mNpc[k];x=npcX[i]*8-4;y=npcY[i]*8-9;
        if(npcTall[i]){spr16(60+k*2,sx(x),sy(y)-16,npcGfx[i],0,npcPal[i]);spr16(61+k*2,sx(x),sy(y),npcGfx[i]+32,0,npcPal[i]);}
        else{u16 g=npcGfx[i];if(flag(npcAltFlag[i]))g=npcAltGfx[i];   /* lit Hearth, switch down */
            spr16(60+k*2,sx(x),sy(y)+(npcId[i]==8?((tick>>5)&1):0),g,0,npcPal[i]);}
    }
    for(k=0;k<nmChest;k++){i=mChest[k];spr16(100+k,sx(chestX[i]*8-4),sy(chestY[i]*8-9),chestIsOpen(i)?SPR_CHEST10:SPR_CHEST00,0,7);}
    if(mBoss!=255){x=formT[bossForm[mBoss]*3];sprFoe(88,sx(bossX[mBoss]*8-4),sy(bossY[mBoss]*8-9)+((tick>>4)&1),x,(tick>>4)&1,0);}
    for(k=0;k<nmSign;k++){i=mSign[k];spr16(48+k,sx(signX[i]<<3),sy(signY[i]<<3),SPR_SIGN0,0,7);}
    for(k=0;k<nmEnt;k++){i=mEnt[k];spr16(32+k,sx((entX[i]<<3)-4),sy((entY[i]<<3)-8),entIcon[i],0,7);}
    drawFoes();
    drawFollowers();
    drawHero();
    if(dlg)drawDialogue();
    else if(ui==2)drawChoice();
    else if(ui==3)drawMenu();
    else if(ui==4)drawShop();
}
/* =================================================================== title / class select / reward / end / game over */
void drawTitle(void){
    u16 x,y;
    clr();
    for(y=0;y<6;y++)for(x=0;x<32;x++)tile(x,22+y,titleGround[y*32+x]);
    for(x=0;x<32;x++)tile(x,21,titleTrees[x]);
    for(y=0;y<2;y++)for(x=0;x<32;x++)tile(x,3+y,titleTop[y*32+x]);
    for(y=0;y<5;y++)for(x=0;x<32;x++)tile(x,6+y,titleBig[y*32+x]);
    text(6,13,"A WIP SNES ADVENTURE");
    text(10,15,"NEW GAME");
    if(hasSave)text(10,17,"CONTINUE");
    tile(8,15+(sel?2:0),UI_CURSOR);
    text(5,19,"Original art and music.");
    oamHideUsed();
    spr16(0,60+(tick>>2)%140,178,dogGfx((tick>>3)&1),0,6);
}
void drawClass(void){
    u16 i;
    clr();
    panel(4,1,24,3);text(7,2,"Choose your hero!");
    for(i=0;i<4;i++)text(2+i*8,16,clsName[i]);
    tile(1+sel*8,16,UI_CURSOR);
    panel(1,20,30,6);
    text(3,21,clsDesc[sel]);
    oamHideUsed();
    for(i=0;i<4;i++)chr32(i*2,24+i*64,100,i,i==sel?((tick>>6)&3)==1?2:(((tick>>6)&3)==3?3:0):0,i==sel?((tick>>3)&1):0);
    text(3,23,"HP");numTxt(tmp,baseHp[sel]);text(6,23,tmp);
    text(11,23,"EN");numTxt(tmp,baseEn[sel]);text(14,23,tmp);
    text(20,23,"A: pick");
}
void drawReward(void){
    u16 i;
    clr();
    panel(2,2,28,3);text(4,3,"Waterys offers a coat:");
    for(i=0;i<3;i++){text(8,8+i*3,coatName[i]);}
    tile(6,8+sel*3,UI_CURSOR);
    text(4,20,"[AUDREY DECIDES]");text(4,22,"the real dog colors!");
    oamHideUsed();
    i=coat;coat=sel;spr16(0,180,64,dogGfx((tick>>3)&1),0,6);coat=i;
}
void drawEnd(void){
    clr();
    panel(2,4,28,16);
    text(4,6,"Quest chain: Coldmountain");
    text(4,9,"Coldmountain left again");
    text(4,11,"and is now in good hands.");
    text(4,15,"Quest done! Waterys");
    text(4,17,"wants a word in town.");
    text(4,23,"Start = keep playing");
    oamHideUsed();
    spr16(0,112,176,setX(0),0,7);spr16(1,96,176,setX(1),0,7);spr16(2,128,176,setX(2),1,7);
}
/* phase 7: after Founder Frost and Elder Rowan, the "to be continued" card (Start / A = keep playing) */
void drawCard(void){
    clr();
    panel(2,2,28,22);
    textBig(6,4,"TO BE CONTINUED...");
    text(4,8,"Founder Frost got away");
    text(4,9,"through a door of cold");
    text(4,10,"light, into the PRESENT.");
    text(4,13,"Snowstorm Entertainment");
    text(4,14,"wants all three eras.");
    text(4,16,"The final act: Past,");
    text(4,17,"Present and Future.");
    text(4,20,"Thank you for playing!");
    text(4,22,"Start = keep playing");
    oamHideUsed();
    spr16(0,112,200,dogGfx((tick>>3)&1),0,6);
}
void drawOver(void){
    clr();
    panel(4,6,24,12);
    text(11,8,"GAME OVER");
    text(7,11,"The party needs a nap.");
    text(8,14,"TRY AGAIN");text(8,15,"(from the last save)");
    tile(6,14,UI_CURSOR);
    oamHideUsed();
}
/* HDMA ch 6, mode 3 ($2121,$2121,$2122,$2122): colour 1 per 4 lines. Bright blue at a box's top fading to navy. */
void initHdma(void){
    u16 i,y,n=0,c,t,r,g,b;
    for(y=0;y<224;y+=4){
        t=(y<48)?y:((y>=160)?y-160:30);           /* top boxes at lines 0..47, bottom boxes at 160..223 */
        r=12-t/7;g=18-t/5;b=27-t/4;if(r>31)r=1;if(g>31)g=2;if(b>31)b=6;
        c=r|(g<<5)|(b<<10);
        hdmaTab[n++]=4;hdmaTab[n++]=1;hdmaTab[n++]=1;hdmaTab[n++]=c&255;hdmaTab[n++]=c>>8;
    }
    hdmaTab[n]=0;
}
/* channel 6 (PVSnesLib's NMI uses the low channels and 7 for its own DMA): re-armed every vblank */
void armHdma(void){
    *(vuint8*)0x4360=0x03;*(vuint8*)0x4361=0x21;
    *(vuint8*)0x4362=((u16)hdmaTab)&255;*(vuint8*)0x4363=((u16)hdmaTab)>>8;*(vuint8*)0x4364=0x7E;
    *(vuint8*)0x420C=0x40;
}
int main(void){
    setScreenOff();
    soundInit();
    loadSave();
    bgInitTileSet(0,(u8*)&bg_tiles,(u8*)&bg_palette,0,BG_TILE_BYTES,32,BG_16COLORS,0x0000);
    uploadTiles(TITLE_SET);
    bgSetMapPtr(0,0x7C00,SC_32x32);
    bgSetGfxPtr(0,0x0000);
    bgSetMapPtr(1,0x6000,SC_64x64);
    bgSetGfxPtr(1,0x0000);
    dmaCopyVram((u8*)&bg3_tiles,0x7000,BG3_TILE_BYTES);
    dmaCopyVram((u8*)&bg3_map,0x7800,2048);
    bgSetGfxPtr(2,0x7000);
    bgSetMapPtr(2,0x7800,SC_32x32);
    setMode(BG_MODE1,0);
    bgSetDisable(1);bgSetDisable(2);bg2on=0;cloudsOn=1;clouds(0);
    oamInitGfxSet((u8*)&obj_tiles,(&obj_tiles_end-&obj_tiles),(u8*)&obj_palette,256,0,0x4000,OBJ_SIZE16_L32);
    oamClear(0,0);{u16 i;for(i=0;i<128;i++)oamMemory[i*4+1]=0xF0;for(i=512;i<544;i++)oamMemory[i]=0;}
    initHdma();
    nmiSet(upload);
    clr();dmaCopyVram((u8*)screen,0x7C00,2048);
    setScreenOn();
    while(1){
        WaitForVBlank();
        armHdma();    /* HDMA ch 6: panel gradient */
        bgSetScroll(1,camx,camy);
        bgSetScroll(2,(camx>>1)+(tick>>3),(camy>>1)+(tick>>4));
        tick++;
        keys=padsCurrent(0);pressed=keys&~previous;previous=keys;
        spcProcess();
        if(mode==0){
            layer2(0);clouds(0);
            if(pressed&(KEY_UP|KEY_DOWN)&&hasSave){sel=!sel;sfx(SFX_MOVE);}
            if(pressed&(KEY_A|KEY_START)){
                sfx(SFX_CONFIRM);
                if(sel&&hasSave)continueGame();
                else{mode=1;sel=0;}
            }
            if(mode==0)drawTitle();
        }
        else if(mode==1){
            layer2(0);
            if(pressed&KEY_LEFT&&sel>0){sel--;sfx(SFX_MOVE);}
            if(pressed&KEY_RIGHT&&sel<3){sel++;sfx(SFX_MOVE);}
            if(pressed&KEY_A){sfx(SFX_CONFIRM);cls=sel;newGame();}
            if(mode==1)drawClass();
        }
        else if(mode==2){
            layer2(1);clouds(mapIsOw[mapId]);
            worldLogic();
            if(ending){ending=0;mode=6;}
            if(mode==2)drawWorld();
            else if(mode==4)drawBattle();
            if(mode==6){layer2(0);clouds(0);drawEnd();}
            if(mode==8){layer2(0);clouds(0);drawCard();}
        }
        else if(mode==4){layer2(1);battleLogic();if(mode==4)drawBattle();else if(mode==2)drawWorld();else if(mode==7){layer2(0);clouds(0);drawOver();}}
        else if(mode==5){
            layer2(0);clouds(0);
            if(pressed&KEY_UP&&sel>0){sel--;sfx(SFX_MOVE);}
            if(pressed&KEY_DOWN&&sel<2){sel++;sfx(SFX_MOVE);}
            if(pressed&KEY_A){sfx(SFX_CONFIRM);coat=sel;qstate=4;saveGame();startScene(S_END_CARD,N_END_CARD,8);mode=2;}
            if(mode==5)drawReward();
        }
        else if(mode==6){
            layer2(0);
            if(pressed&KEY_START){mode=2;layer2(1);}
            if(mode==6)drawEnd();
        }
        else if(mode==8){   /* phase 7: to be continued */
            layer2(0);clouds(0);
            if(pressed&(KEY_START|KEY_A)){sfx(SFX_CONFIRM);mode=2;layer2(1);ovlKey=0xffff;playSong(fieldSong());}
            if(mode==8)drawCard();
        }
        else if(mode==7){   /* game over: retry from the last save */
            layer2(0);clouds(0);
            if(pressed&(KEY_A|KEY_START)){
                sfx(SFX_CONFIRM);loadSave();
                if(hasSave)continueGame();else{mode=1;sel=0;*(vuint8*)0x420C=0;dmaCopyCGram((u8*)&obj_palette,128,256);playSong(SONG_TITLE);}
            }
            if(mode==7)drawOver();
        }
        spcProcess();
        if(jbSong!=0xffff){u16 s=jbSong;jbSong=0xffff;song=0xffff;playSong(s);if(jbOrder)playOrder(jbOrder);}
        if(jbSfx){sfx(jbSfx-1);jbSfx=0;}
        ready=1;
    }
    return 0;
}
