const {JSDOM}=require('jsdom'),fs=require('fs'),assert=require('assert');
const dom=new JSDOM(fs.readFileSync(__dirname+'/../frontend/nether-glass-launcher-standalone.html','utf8'),{runScripts:'dangerously',pretendToBeVisual:true,url:'http://localhost/'});
const w=dom.window,d=w.document,call=(n,...a)=>w.eval(n)(...a),state=w.eval('state'),bridge=w.eval('Bridge');
state.booting=false;state.gate={mode:'off'};state.nav='packs';
call('applyContentInventory',{resourcepacks:[{id:'rp:OLD',kind:'resourcepack',title:'Old Pack',status:'not_installed'}],shaders:[]});
const calls=[];bridge.live=true;bridge.api={install_resourcepack:async(...args)=>{calls.push(args);return args.length===1?{requires_confirmation:true,version_id:'V1',version:'3.1.1',message:'26.2 호환 버전이 없습니다.'}:{ok:true,version:'3.1.1'};},scan_content:async()=>({ok:true,statuses:{},managed:[],extra:[],resourcepacks:[],shaders:[]})};
const wait=()=>new Promise(r=>setTimeout(r,30));
(async()=>{
 call('renderAll');const pending=call('doInstall','Old Pack');await wait();assert.equal(calls.length,1);assert(d.querySelector('[role="dialog"]').textContent.includes('최신 버전으로 설치'));
 d.querySelector('[data-pack-consent="cancel"]').click();await pending;assert.equal(calls.length,1);assert(!d.getElementById('unsupported-pack-confirm'));
 call('applyContentInventory',{resourcepacks:[{id:'rp:OLD',kind:'resourcepack',title:'Old Pack',status:'not_installed'}],shaders:[]});
 const approved=call('doInstall','Old Pack');await wait();d.querySelector('[data-pack-consent="install"]').click();await approved;assert.deepEqual(calls[calls.length-1],['rp:OLD','V1']);assert(!d.getElementById('unsupported-pack-confirm'));
 await wait();bridge.live=false;console.log('PASS: unsupported RP consent, cancellation without retry, exact-version confirmation');dom.window.close();
})().catch(e=>{console.error(e);process.exitCode=1;dom.window.close()});
