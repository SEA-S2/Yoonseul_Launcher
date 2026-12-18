const {JSDOM}=require('jsdom'),fs=require('fs'),assert=require('assert');
const dom=new JSDOM(fs.readFileSync(__dirname+'/../frontend/nether-glass-launcher-standalone.html','utf8'),{runScripts:'dangerously',pretendToBeVisual:true,url:'http://localhost/'});
const w=dom.window,d=w.document,call=(n,...a)=>w.eval(n)(...a),state=w.eval('state'),data=w.eval('DATA');
const cat={categories:['전체','필수','편의'],mods:[
{id:'req',name:'Server Required',category:'필수',required:true,server_managed:true,tags:['추천'],has_slug:true},
{id:'normal',name:'Optional Feature',category:'편의',tags:['추천'],has_slug:true},
{id:'cloth',name:'Cloth Config',category:'편의',is_dependency:true,has_slug:true}]};
call('applyCatalog',cat);call('applyManagedMods',[
{id:'__dep__:mru',name:'MRU',is_dependency:true,version:'1',project_id:'mru',slug:'mru'},
{id:'mr:feature',name:'Searched Feature',is_dependency:false,project_id:'feature',slug:'feature'}]);
call('applyStatuses',{req:'update',normal:'update',cloth:'installed','__dep__:mru':'update','mr:feature':'installed'},{});
state.extraMods=[{filename:'nakin.jar',size:100}];state.nav='play';call('setNav','mods');
assert.equal(state.cat,'필수');assert.equal(data.categories[0].id,'필수');
assert.equal(data.categories.find(c=>c.id==='all').label,'선택 모드');assert.equal(data.categories.find(c=>c.id==='all').count,2);
assert.equal(call('stOf',data.mods.find(m=>m.id==='req')),'installed');
assert(!call('modalActionHTML',data.mods.find(m=>m.id==='req')).includes('data-install'));
assert(call('modalActionHTML',data.mods.find(m=>m.id==='req')).includes('공식 업데이트'));
let html=call('contentBodyHTML','mods');assert(html.includes('Server Required'));assert(!html.includes('Optional Feature'));
assert(html.includes('전부 설치할 필요는 없습니다.'));assert(!call('buildBadges',cat.mods[0]).some(x=>x.label==='추천'));
assert(call('buildBadges',cat.mods[1]).some(x=>x.label==='선택'));
call('setCat','all');html=call('contentBodyHTML','mods');assert(html.includes('Optional Feature'));assert(!html.includes('Server Required'));
call('applyModSearch',{mods:[{id:'remote',title:'Remote Result'}]});call('queueModSearch','');assert.equal(state.cat,'필수');
data.shaders.push({id:'shader',title:'Shader Pack',state:'installed',_kind:'shader',downloads:'1',color:'#aaa'});
call('setNav','library');const holder=d.createElement('div');holder.innerHTML=call('libraryScreen');
const deps=holder.querySelector('[data-dependency-section]');assert(deps);assert(deps.textContent.includes('Cloth Config'));assert(deps.textContent.includes('MRU'));
assert(!deps.textContent.includes('Searched Feature'));assert(!deps.textContent.includes('Server Required'));
assert(!holder.querySelector('.librow[data-open="Server Required"] [data-install]'));
assert(holder.querySelector('.librow[data-open="Server Required"]').textContent.includes('게임에서 자동 업데이트'));
const sections=[...deps.parentElement.children];assert.equal(sections.length,3);
assert(sections[1].textContent.includes('직접 추가한 모드'));assert.equal(sections[2],deps);
assert.equal(deps.querySelectorAll('.librow').length,2);assert.equal(deps.querySelectorAll('[data-install]').length,1);assert.equal(deps.querySelectorAll('[data-modrm]').length,2);
assert.equal(holder.querySelectorAll('.librow[data-open="MRU"]').length,1);assert(holder.textContent.includes('직접 추가한 모드'));
assert.equal(call('installedModCatalog').length,5);assert(call('playScreen').includes('>6</div>'));
assert.equal(call('findModById','__dep__:mru').title,'MRU');
assert(call('modalActionHTML',call('findModById','__dep__:mru')).includes('data-ver="menu"'));
call('renderSidebar');assert.equal(d.querySelector('[data-nav="library"] .dot').textContent,'2');
console.log('PASS: required-first, optional-only count/cards, badges, persistent notice, search reset, dependency grouping/actions/counts');dom.window.close();
