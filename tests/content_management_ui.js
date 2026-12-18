const {JSDOM}=require('jsdom'),fs=require('fs'),assert=require('assert');
const dom=new JSDOM(fs.readFileSync(__dirname+'/../frontend/nether-glass-launcher-standalone.html','utf8'),{runScripts:'dangerously',pretendToBeVisual:true,url:'http://localhost/'});
const w=dom.window,d=w.document,call=(n,...a)=>w.eval(n)(...a),state=w.eval('state'),data=w.eval('DATA'),bridge=w.eval('Bridge');
const mods=[{id:'core',name:'Required Core',required:true,server_managed:true,category:'필수'},
{id:'feature',name:'Normal Feature',category:'편의',has_slug:true},
...['xaeros-minimap','xaeros-world-map','journeymap'].map(id=>({id,name:id,category:'지도',has_slug:true})),
...['koreanify','imblocker'].map(id=>({id,name:id,category:'한글',has_slug:true}))];
call('applyCatalog',{categories:['전체','필수','지도','한글','편의'],mods});
call('applyStatuses',{core:'update',feature:'update',journeymap:'installed'},{});
call('applyContentInventory',{resourcepacks:[{id:'rp:one',kind:'resourcepack',title:'Cute Pack',status:'update',version:'1',latest:'2'},{id:'local:rp',kind:'resourcepack',title:'Custom Pack',status:'installed',manual:true}],shaders:[{id:'shader',kind:'shader',title:'Unsearched Shader',status:'update',version:'1',latest:'2'}]});
state.booting=false;state.gate={mode:'off'};state.nav='library';state.libFilter='mods';call('renderAll');
let holder=d.getElementById('screen-holder');assert(holder.textContent.includes('Normal Feature'));assert(!holder.textContent.includes('Cute Pack'));assert(!holder.textContent.includes('Unsearched Shader'));
assert.equal(d.querySelectorAll('[data-libfilter]').length,4);assert(!d.querySelector('[data-libfilter="all"]'));
d.querySelector('[data-libfilter="updates"]').click();assert(holder.textContent.includes('Cute Pack'));assert(holder.textContent.includes('Unsearched Shader'));assert(!holder.textContent.includes('Required Core'));
assert.equal(d.querySelector('[data-libfilter="updates"] .cnt').textContent,'3');
assert(d.querySelector('.librow[data-open="Cute Pack"][data-kind="packs"]'));assert(d.querySelector('.librow[data-open="Unsearched Shader"][data-kind="shaders"]'));
d.querySelector('[data-libfilter="packs"]').click();assert(holder.textContent.includes('Custom Pack'));assert(!holder.textContent.includes('Normal Feature'));
state.nav='mods';state.cat='지도';call('renderAll');assert(d.querySelector('[data-choice-group="map"]'));assert(!holder.textContent.includes('해당하는 모드이 없습니다'));assert(!d.querySelector('.modcard[data-id="xaeros-minimap"]'));
const calls=[];bridge.live=true;bridge.api={select_mod_bundle:async(g,c,confirm)=>{calls.push([g,c,confirm]);return confirm?{ok:true}:{requires_confirmation:true,message:'Move JourneyMap to backup?'};},scan_content:async()=>({ok:true,statuses:{core:'installed',feature:'update','xaeros-minimap':'installed','xaeros-world-map':'installed',journeymap:'not_installed'},managed:[],extra:[],resourcepacks:[],shaders:[]}),get_resourcepack_catalog:async q=>({ok:true,packs:[{id:'rp:result',kind:'resourcepack',title:'Search '+q,status:'not_installed',recommended:true}],inventory:[{id:'rp:installed',kind:'resourcepack',title:'Installed Non-result',status:'installed'}]}),load_server_status:()=>{}};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 assert.equal(d.querySelectorAll('[data-choice-set="xaero"] .modcard').length,2);assert(!d.querySelector('input[type="radio"]'));
 d.querySelector('[data-bundle-apply="map"][data-choice-value="xaero"]').click();await sleep(30);assert.deepEqual(calls,[['map','xaero',false]]);assert(d.querySelector('[data-bundle-confirm="map"]'));
 d.querySelector('[data-bundle-confirm="map"]').click();await sleep(30);assert.deepEqual(calls[1],['map','xaero',true]);assert(!d.querySelector('[data-bundle-confirm]'));
 call('contentSwitch','packs');await sleep(30);assert.equal(state.nav,'packs');assert(holder.textContent.includes('Search '));assert(d.querySelector('[data-content="packs"][data-active="true"]'));
 state.q='bunny';await call('loadPackCatalog','bunny');assert(state.packs[0].title.includes('bunny'));assert.equal(state.inventoryPacks[0].title,'Installed Non-result');
 const p=state.packs[0];assert(call('modalActionHTML',p).includes('data-ver="menu"'));
 assert(call('findModById','rp:result'));assert(call('findMod','Installed Non-result'));
 let first,second;bridge.api.get_resourcepack_catalog=q=>new Promise(resolve=>{if(q==='old')first=resolve;else second=resolve;});
 const a=call('loadPackCatalog','old'),b=call('loadPackCatalog','new');second({ok:true,packs:[{id:'rp:new',kind:'resourcepack',title:'New'}],inventory:[]});await b;first({ok:true,packs:[{id:'rp:old',kind:'resourcepack',title:'Old'}],inventory:[]});await a;assert.equal(state.packs[0].id,'rp:new');
 console.log('PASS: filtered library, cross-type update routing, required exclusion, group confirmation clicks, RP search and stale responses');dom.window.close();
})().catch(e=>{console.error(e);process.exitCode=1;dom.window.close()});
