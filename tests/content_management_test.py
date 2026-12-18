import os,sys,tempfile,unittest,hashlib,json,zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]));os.environ['APPDATA']=tempfile.mkdtemp()
import api,modrinth_api as mr,preflight
class ContentTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
  a=self.a=api.Api.__new__(api.Api);a._config={};a._window=None;a._pid_cache={};a._mod_statuses={};a._mod_versions={};a._search_mod_by_id={};a._installed_pids=set();a._shader_by_slug={}
  for attr,folder in [('_mods_dir','mods'),('_resourcepacks_dir','resourcepacks'),('_shaderpacks_dir','shaderpacks')]:
   p=self.root/folder;p.mkdir();setattr(a,attr,str(p))
  a._registry=mr.ModRegistry(a._mods_dir);a._resourcepack_registry=mr.ModRegistry(a._resourcepacks_dir)
  for mock in [patch.object(api.Api,'game_running',return_value={'running':False}),patch.object(preflight,'write_log',lambda *a:None)]:mock.start();self.addCleanup(mock.stop)
 def old(self,mid):
  f=Path(self.a._mods_dir)/(mid+'.jar');f.write_bytes(b'keep-original');self.a._registry.record_install(mid,f.name,'1','PID-'+mid);return f
 def installer(self,slug,directory,*args,**kw):
  name=slug+'.jar';Path(directory,name).write_bytes(slug.encode());return {'status':'installed','filename':name,'version':'2','project_id':'PID-'+slug,'requires':[]}
 def test_bundle_confirmation_and_pair(self):
  old=self.old('journeymap')
  with patch.object(mr,'install_mod_by_slug',side_effect=self.installer) as install:
   r=self.a.select_mod_bundle('map','xaero');self.assertTrue(r['requires_confirmation']);install.assert_not_called();self.assertTrue(old.exists())
   r=self.a.select_mod_bundle('map','xaero',True);self.assertTrue(r['ok']);self.assertFalse(old.exists())
   self.assertEqual(Path(r['backup'],'journeymap.jar').read_bytes(),b'keep-original')
   self.assertTrue(self.a._registry.is_installed('xaeros-minimap'));self.assertTrue(self.a._registry.is_installed('xaeros-world-map'))
   self.assertFalse(self.a._registry.is_installed('journeymap'))
 def test_failed_pair_does_not_remove_old(self):
  old=self.old('journeymap')
  def fail(slug,d,*a,**k):return {'status':'error','message':'offline'} if slug=='xaeros-world-map' else self.installer(slug,d)
  with patch.object(mr,'install_mod_by_slug',side_effect=fail):r=self.a.select_mod_bundle('map','xaero',True)
  self.assertFalse(r['ok']);self.assertEqual(old.read_bytes(),b'keep-original');self.assertEqual(len(list(Path(self.a._mods_dir).glob('*.jar'))),1)
 def test_rename_failure_rolls_back_pair(self):
  old=self.old('journeymap');original=os.replace
  def move(src,dst):
   if str(dst).endswith('xaeros-world-map.jar') and '.choice-' in str(src):raise OSError('locked')
   return original(src,dst)
  with patch.object(mr,'install_mod_by_slug',side_effect=self.installer),patch.object(os,'replace',side_effect=move):r=self.a.select_mod_bundle('map','xaero',True)
  self.assertFalse(r['ok']);self.assertEqual(old.read_bytes(),b'keep-original');self.assertTrue(self.a._registry.is_installed('journeymap'));self.assertFalse(self.a._registry.is_installed('xaeros-minimap'))
 def test_korean_selection_and_none_do_not_touch_map(self):
  old=self.old('imblocker');other=self.old('journeymap')
  with patch.object(mr,'install_mod_by_slug',side_effect=self.installer):r=self.a.select_mod_bundle('korean','koreanify',True)
  self.assertTrue(r['ok']);self.assertFalse(old.exists());self.assertTrue(other.exists())
  self.assertTrue(self.a.select_mod_bundle('korean','none')['requires_confirmation']);self.assertTrue(self.a.select_mod_bundle('korean','none',True)['ok']);self.assertTrue(other.exists())
 def test_resource_search_has_no_mod_loader_filter(self):
  urls=[]
  with patch.object(mr,'_get_json',side_effect=lambda u:urls.append(u) or {'hits':[]}):mr.search_resourcepacks('26.2','cute')
  from urllib.parse import parse_qs,urlsplit
  q=parse_qs(urlsplit(urls[0]).query);facets=json.loads(q['facets'][0]);self.assertIn(['project_type:resourcepack'],facets);self.assertNotIn(['categories:fabric'],facets)
 def test_pack_inventory_includes_non_search_files(self):
  root=Path(self.a._resourcepacks_dir);(root/'known.zip').write_bytes(b'known');(root/'custom.zip').write_bytes(b'custom');(root/'folder-pack').mkdir()
  h=mr.sha1_of_file(str(root/'known.zip'));info={h:{'project_id':'RP','version_number':'1'}};latest={h:{'version_number':'2','files':[{'primary':True,'hashes':{'sha1':'future'}}]}}
  meta={'RP':{'slug':'my-pack','title':'Known Pack'}}
  with patch.object(mr,'get_versions_from_hashes',return_value=info),patch.object(mr,'get_latest_versions_from_hashes',return_value=latest),patch.object(mr,'get_projects_meta',return_value=meta):r=self.a._scan_pack_inventory('resourcepack')
  self.assertEqual(len(r),3);known=next(p for p in r if p.get('project_id'));self.assertEqual(known['status'],'update');self.assertEqual(known['kind'],'resourcepack');self.assertEqual(len([p for p in r if p.get('manual')]),2)
  self.assertEqual(self.a._search_mod_by_id[known['id']]['kind'],'resourcepack')
  with patch.object(mr,'get_versions_from_hashes',return_value=None),patch.object(mr,'get_latest_versions_from_hashes',return_value={}):offline=self.a._scan_pack_inventory('resourcepack')
  self.assertTrue(any(p.get('project_id')=='RP' and not p.get('manual') for p in offline))
 def test_all_shader_files_survive_catalog_search(self):
  path=Path(self.a._shaderpacks_dir,'not-in-search.zip');path.write_bytes(b'shader')
  h=mr.sha1_of_file(str(path));found={h:{'project_id':'SH','version_number':'1'}}
  with patch.object(mr,'get_versions_from_hashes',return_value=found),patch.object(mr,'get_latest_versions_from_hashes',return_value={}),patch.object(mr,'get_projects_meta',return_value={'SH':{'slug':'rare-shader','title':'Rare Shader'}}):
   result=self.a._scan_pack_inventory('shader')
   self.assertEqual(result[0]['title'],'Rare Shader')
   with patch.object(mr,'search_shaders',return_value={'shaders':[]}),patch.object(mr,'scan_installed_shaders',return_value={}):self.a.get_shaders('other')
   self.assertEqual(self.a._shader_by_slug['rare-shader']['version'],'1')
 def test_game_started_during_bundle_download_preserves_selection(self):
  old=self.old('journeymap')
  with patch.object(mr,'install_mod_by_slug',side_effect=self.installer),patch.object(api.Api,'game_running',side_effect=[{'running':False},{'running':True}]):r=self.a.select_mod_bundle('map','xaero',True)
  self.assertFalse(r['ok']);self.assertTrue(old.exists());self.assertFalse(self.a._registry.is_installed('xaeros-minimap'))
 def test_recommendations_are_fixed_deduplicated_and_keep_search_results(self):
  self.a._recommended_pack_entries=[{'project_id':'REC','title':'Recommended','category':'sky','icon_url':'data:image/png;base64,AA'}]
  self.a._recommended_pack_meta={'REC':{'slug':'recommended','title':'Recommended'}}
  with patch.object(mr,'search_resourcepacks',return_value={'packs':[{'project_id':'REC','slug':'recommended','title':'Duplicate'},{'project_id':'OTHER','slug':'other','title':'Other'}]}),patch.object(api.Api,'_scan_pack_inventory',return_value=[]):
   r=self.a.get_resourcepack_catalog('')
  self.assertEqual(len(r['packs']),2);self.assertTrue(r['packs'][0]['recommended']);self.assertEqual(r['packs'][0]['category'],'sky')
  with patch.object(mr,'search_resourcepacks',return_value={'packs':[{'project_id':'OTHER','slug':'other','title':'Other'}]}),patch.object(api.Api,'_scan_pack_inventory',return_value=[]):r=self.a.get_resourcepack_catalog('query')
  self.assertEqual(len(r['packs']),1);self.assertFalse(r['packs'][0]['recommended'])
 def test_resource_without_compatible_version_is_not_forced(self):
  self.a._search_mod_by_id['rp:OLD']={'id':'rp:OLD','slug':'old-pack','name':'Old Pack','kind':'resourcepack'}
  with patch.object(mr,'get_latest_compatible_version',return_value=None):r=self.a.install_mod('rp:OLD')
  self.assertFalse(r['ok']);self.assertEqual(list(Path(self.a._resourcepacks_dir).glob('*.zip')),[])
 def test_resource_detail_and_project_page_route(self):
  self.a._search_mod_by_id['rp:RP']={'id':'rp:RP','slug':'my-pack','kind':'resourcepack'}
  with patch('webbrowser.open') as open_page:self.a.open_project_page('mod','rp:RP');open_page.assert_called_once_with('https://modrinth.com/resourcepack/my-pack')
  with patch.object(mr,'get_project_author',return_value='Author'),patch.object(mr,'get_project_info',return_value={}),patch.object(mr,'get_latest_compatible_version',return_value={'version_number':'2'}) as latest:
   self.assertEqual(self.a.get_project_detail('mod','rp:RP')['version'],'2');self.assertIsNone(latest.call_args.args[2])
 def test_resource_update_keeps_active_filename(self):
  root=Path(self.a._resourcepacks_dir);old=root/'my-active-pack.zip';old.write_bytes(b'old')
  version={'project_id':'RP','version_number':'2','files':[{'filename':'server-name-v2.zip','url':'https://cdn.modrinth.com/new.zip','hashes':{'sha1':'hash'}}]}
  def download(url,path,**kwargs):Path(path).write_bytes(b'verified new pack')
  with patch.object(mr,'get_latest_compatible_version',return_value=version),patch.object(mr,'download_file',side_effect=download):
   r=mr.install_resourcepack_by_slug('pack',str(root),target_filename=old.name)
  self.assertEqual(r['filename'],old.name);self.assertEqual(old.read_bytes(),b'verified new pack')
 def test_resource_version_installs_into_pack_registry(self):
  self.a._search_mod_by_id['rp:RP']={'id':'rp:RP','kind':'resourcepack','slug':'my-pack','name':'Pack'}
  old=Path(self.a._resourcepacks_dir,'old.zip');old.write_bytes(b'old');self.a._resourcepack_registry.record_install('rp:RP','old.zip','1','RP')
  def install(slug,directory,*args,**kwargs):
   Path(directory,'new.zip').write_bytes(b'new');return {'status':'installed','filename':'new.zip','version':'2','project_id':'RP','requires':[]}
  with patch.object(mr,'install_resourcepack_by_slug',side_effect=install),patch.object(mr,'get_latest_versions_from_hashes',return_value={}):r=self.a.install_version('rp:RP','version-2')
  self.assertTrue(r['ok'],r);self.assertTrue(Path(self.a._resourcepacks_dir,'new.zip').exists());self.assertFalse(old.exists());self.assertTrue(self.a._resourcepack_registry.is_installed('rp:RP'));self.assertIsNone(self.a._registry.get('rp:RP'))
if __name__=='__main__':unittest.main()
