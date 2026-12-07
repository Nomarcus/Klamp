// Testbottar som spelar KLAMP via testkroken window.__klamp.
// __bot(mode): spelar vanliga banor. __mbot(mode): spelar minispel.
// mode: 'perfect' (exakt i takt) | 'sloppy' (lite fel i tid och ibland fel trumma)
window.__bot=(mode)=>{const K=window.__klamp;function loop(){const G=K.G();if(!G.on)return;const now=performance.now(),st=K.songTimeAt(now);
 if(!G.paused&&!G.over){for(const c of G.cycles.slice(-2)){if(!c)continue;for(const s of c.slots){if(s.done)continue;if(st>=s.t){s.done=true;let d=s.d,off=0;if(mode==='sloppy'){off=(Math.random()-.5)*0.2;if(Math.random()<.08)d=(d+1)%3;}K.press(d,now-(st-s.t-off)*1000);}}}}
 requestAnimationFrame(loop);}loop();};
window.__mbot=(mode)=>{const K=window.__klamp;const done=new Set();const pat=[[0,0],[1,1],[3,2],[5,0],[6,3]];
function loop(){const G=K.G();if(!G.on||!G.mini)return;const now=performance.now(),st=K.songTimeAt(now),m=G.mini;
 if(!G.paused&&!G.over){
  for(const s of m.slots){if(s.res||s.__d)continue;if(st>=s.t){s.__d=1;let d=s.d,off=0;if(mode==='sloppy'){off=(Math.random()-.5)*.16;if(Math.random()<.1)d=(d+1)%4;}K.press(d,now-(st-s.t-off)*1000);}}
  if(m.type==='duel'&&m.rec){const sp=K.E.bar/8;for(const [j,d] of pat){const key=m.stage+':'+m.rec.M+':'+j,tt=m.rec.start+j*sp;if(!done.has(key)&&st>=tt){done.add(key);K.press(d,now-(st-tt)*1000);}}}
 }
 requestAnimationFrame(loop);}loop();};
