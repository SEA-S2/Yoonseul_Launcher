import os,sys,tempfile,unittest,hashlib
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ['APPDATA']=tempfile.mkdtemp()
import api,modrinth_api as mr

class InventoryTests(unittest.TestCase):
 def test_channel_fallback_matches_install_policy(self):
  calls=[]
  def post(url,payload):
   calls.append(payload.copy())
   return {'release':{'a':{'version_type':'release'}},'beta':{'b':{'version_type':'beta'}},'alpha':{'c':{'version_type':'alpha'}}}[payload['version_types'][0]]
  with patch.object(mr,'_post_json',side_effect=post):
   out=mr.get_latest_versions_from_hashes(['A','B','C'],'26.2','fabric')
  self.assertEqual(set(out),{'a','b','c'})
  self.assertEqual([c['hashes'] for c in calls],[['a','b','c'],['b','c'],['c']])
 def test_old_versions_backed_up_only_after_success(self):
  with tempfile.TemporaryDirectory() as tmp:
   mods=Path(tmp)/'mods';mods.mkdir()
   for n in ('old.jar','older.jar','new.jar','unrelated.jar'):(mods/n).write_text(n)
   a=api.Api.__new__(api.Api);a._mods_dir=str(mods);a._mod_files_by_pid={'pid':['old.jar','older.jar']}
   reg=mr.ModRegistry(str(mods));reg.record_install('mr:pid','old.jar','1','pid')
   a._retire_mod_versions(reg,'mr:pid','pid','new.jar')
   self.assertTrue((mods/'new.jar').is_file());self.assertTrue((mods/'unrelated.jar').is_file())
   self.assertFalse((mods/'old.jar').exists());self.assertFalse((mods/'older.jar').exists())
   self.assertEqual((Path(tmp)/'launcher-backups/mod-versions/old.jar').read_text(),'old.jar')
 def test_dependency_and_search_mod_survive_restart(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);mods=root/'mods';mods.mkdir();rp=root/'resourcepacks';rp.mkdir()
   for n in ['parent','dependency','searched']:(mods/(n+'.jar')).write_text(n)
   hashes={n:mr.sha1_of_file(str(mods/(n+'.jar'))) for n in ['parent','dependency','searched']}
   found={h:{'project_id':n,'version_number':'1','dependencies':[{'dependency_type':'required','project_id':'dependency'}] if n=='parent' else []} for n,h in hashes.items()}
   meta={n:{'slug':n,'title':n.title()} for n in hashes}
   def fresh():
    a=api.Api.__new__(api.Api);a._mods_dir=str(mods);a._registry=mr.ModRegistry(str(mods));a._resourcepacks_dir=str(rp);a._resourcepack_registry=mr.ModRegistry(str(rp));a._config={};a._pid_cache={};a._mod_statuses={};a._mod_versions={};a._search_mod_by_id={};return a
   with patch.object(mr,'get_projects_batch',return_value={}),patch.object(mr,'get_versions_from_hashes',return_value=found),patch.object(mr,'get_latest_versions_from_hashes',return_value={}),patch.object(mr,'get_projects_meta',return_value=meta):
    a=fresh();first=api._gr_original_scan(a);b=fresh();second=api._gr_original_scan(b)
    for result in [first,second]:
     self.assertEqual(len(result['managed']),3)
     self.assertIn('__dep__:dependency',result['statuses'])
     self.assertEqual(result['extra'],[])
    self.assertIn('__dep__:dependency',b._search_mod_by_id)
    with patch.object(mr,'get_project_versions',return_value=[{'id':'old','version_number':'0.5'}]):
     self.assertTrue(b.list_versions('__dep__:dependency')['ok'])
    with patch.object(mr,'search_mods',return_value={'mods':[],'total':0}):b.search_mods('other')
    self.assertIn('__dep__:dependency',b._search_mod_by_id)
    with patch.object(mr,'install_mod_by_slug',return_value={'status':'error','message':'interrupted'}):
     r=b.install_version('__dep__:dependency','old')
    self.assertFalse(r['ok']);self.assertTrue((mods/'dependency.jar').is_file())
    self.assertTrue(b._registry.is_installed('__dep__:dependency'))
    with patch.object(mr,'get_versions_from_hashes',return_value=None),patch.object(mr,'get_projects_meta',return_value={}):
     offline=api._gr_original_scan(fresh())
    self.assertEqual(len(offline['managed']),3)

if __name__=='__main__':unittest.main()
