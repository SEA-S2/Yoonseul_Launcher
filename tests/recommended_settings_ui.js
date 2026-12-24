const {JSDOM}=require('jsdom'),fs=require('fs'),assert=require('assert');
const dom=new JSDOM(fs.readFileSync(__dirname+'/../frontend/nether-glass-launcher-standalone.html','utf8'),{runScripts:'dangerously',pretendToBeVisual:true,url:'http://localhost/'});
const w=dom.window,d=w.document,call=(n,...a)=>w.eval(n)(...a),state=w.eval('state'),bridge=w.eval('Bridge');
state.booting=false;state.gate={mode:'off'};state.nav='system';call('renderAll');
const calls=[];bridge.live=true;bridge.api={preview_recommended_settings:async g=>{calls.push(['preview',[...g]]);return {ok:true,token:'PREVIEW',changed:4,skipped:3};},apply_recommended_settings:async(g,t)=>{calls.push(['apply',[...g],t]);return {ok:true,message:'설정 적용 완료'};},restore_recommended_settings:async()=>{calls.push(['restore']);return {ok:true,message:'원래 설정 복원'};}};
const wait=()=>new Promise(r=>setTimeout(r,30));
(async()=>{
 assert(d.getElementById('recommended-settings-card'));assert.equal(calls.length,0);assert(d.querySelector('[data-preset-act="apply"]').disabled);
 d.querySelector('[data-preset-act="preview"]').click();await wait();assert.equal(calls[0][0],'preview');assert(!d.querySelector('[data-preset-act="apply"]').disabled);assert(d.querySelector('[data-preset-message]').textContent.includes('4개'));
 const box=d.querySelector('[data-preset-group="hud"]');box.checked=false;box.dispatchEvent(new w.Event('change',{bubbles:true}));assert(d.querySelector('[data-preset-act="apply"]').disabled);
 d.querySelector('[data-preset-act="preview"]').click();await wait();assert.deepEqual(calls[1][1],['keys','comfort']);
 d.querySelector('[data-preset-act="apply"]').click();await wait();assert.deepEqual(calls[2],['apply',['keys','comfort'],'PREVIEW']);assert(d.querySelector('[data-preset-act="apply"]').disabled);
 d.querySelector('[data-preset-act="restore"]').click();await wait();assert.equal(calls[3][0],'restore');bridge.live=false;console.log('PASS: optional preset groups, preview required, explicit apply, restore, no automatic changes');dom.window.close();
})().catch(e=>{console.error(e);process.exitCode=1;dom.window.close()});
