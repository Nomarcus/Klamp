// Testbottar som spelar KLAMP via testkroken window.__klamp.
// __bot(mode): spelar vanliga banor (fritt spel går vidare till __fbot). __mbot(mode): spelar minispel.
// mode: 'perfect' (exakt i takt) | 'sloppy' (lite fel i tid och ibland fel trumma)
window.__bot=(mode)=>{const K=window.__klamp;if(K.G().free)return window.__fbot(mode);function loop(){const G=K.G();if(!G.on)return;const now=performance.now(),st=K.songTimeAt(now);
 if(!G.paused&&!G.over){for(const c of G.cycles.slice(-2)){if(!c)continue;for(const s of c.slots){if(s.done)continue;if(st>=s.t){s.done=true;let d=s.d,off=0;if(mode==='sloppy'){off=(Math.random()-.5)*0.2;if(Math.random()<.08)d=(d+1)%3;}K.press(d,now-(st-s.t-off)*1000);}}}}
 requestAnimationFrame(loop);}loop();};
window.__mbot=(mode)=>{const K=window.__klamp;const done=new Set();const pat=[[0,0],[1,1],[3,2],[5,0],[6,3]];
function loop(){const G=K.G();if(!G.on||!G.mini)return;const now=performance.now(),st=K.songTimeAt(now),m=G.mini;
 if(!G.paused&&!G.over){
  for(const s of m.slots){if(s.res||s.__d)continue;if(st>=s.t){s.__d=1;let d=s.d,off=0;if(mode==='sloppy'){off=(Math.random()-.5)*.16;if(Math.random()<.1)d=(d+1)%4;}K.press(d,now-(st-s.t-off)*1000);}}
  if(m.type==='duel'&&m.rec){const sp=K.E.bar/8;for(const [j,d] of pat){const key=m.stage+':'+m.rec.M+':'+j,tt=m.rec.start+j*sp;if(!done.has(key)&&st>=tt){done.add(key);K.press(d,now-(st-tt)*1000);}}}
 }
 requestAnimationFrame(loop);}loop();};
// __fbot(mode): fritt spel ('noshield' försvarar sig aldrig). Väljer samma kommando som hövdingen hade valt (freeSuggest) och trummar det själv.
window.__fbot=(mode)=>{const K=window.__klamp;let plan=null;
function loop(){const G=K.G();if(!G.on)return;const now=performance.now(),st=K.songTimeAt(now);
 if(!G.paused&&!G.over){const c=G.cycles[G.cycles.length-1];
  if(c&&c.free&&!c.final&&(!plan||plan.c!==c)&&st>=c.respStart-.3){let nm=K.freeSuggest();if(mode==='noshield'&&(nm==='SKÖLD'||nm==='RETREAT'))nm='HUGG';plan={c,nm,pat:K.CMDS[nm].pat,j:0};if(mode==='sloppy'&&Math.random()<.08)plan.pat='KBKK';}
  if(plan&&!plan.c.final){const sp=K.E.bar/plan.pat.length;
   while(plan.j<plan.pat.length){const ch=plan.pat[plan.j],tt=plan.c.respStart+plan.j*sp;if(st<tt)break;plan.j++;if(ch==='.')continue;
    const off=mode==='sloppy'?(Math.random()-.5)*.12:0;K.press('BKLGTH'.indexOf(ch),now-(st-tt-off)*1000);}}
 }
 requestAnimationFrame(loop);}loop();};
