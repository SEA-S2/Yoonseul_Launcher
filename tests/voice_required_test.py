import os,sys,json,zipfile,tempfile,hashlib,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ['APPDATA']=tempfile.mkdtemp()
import api,modrinth_api as mr,preflight

class VoiceRequiredTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
  self.root=Path(self.tmp.name);self.mods=self.root/'mods';self.mods.mkdir()
  self.a=api.Api.__new__(api.Api);self.a._mods_dir=str(self.mods);self.a._registry=mr.ModRegistry(str(self.mods))
  self.a._config={};self.a._policy_applied=True;self.a._mod_statuses={};self.a._mod_versions={}
  self.patches=[patch.object(api.Api,'game_running',lambda s:{'running':False}),patch.object(api,'_gr_game_active',lambda s:False),patch.object(preflight,'write_log',lambda *a:None)]
  for p in self.patches:p.start();self.addCleanup(p.stop)
 def test_voice_is_one_official_required_item(self):
  items=self.a.get_catalog()['mods'];voice=[m for m in items if m['id']=='simple-voice-chat']
  self.assertEqual(len(voice),1);self.assertTrue(voice[0]['required']);self.assertTrue(voice[0]['server_managed'])
  self.assertEqual(len([m for m in items if m['server_managed']]),7)
 def test_existing_newer_voice_is_detected_and_not_replaced(self):
  path=self.mods/'voice-installed-by-server.jar'
  with zipfile.ZipFile(path,'w') as z:z.writestr('fabric.mod.json',json.dumps({'id':'voicechat','version':'2.6.28+26.2'}))
  original=path.read_bytes();ok,reason=self.a._install_single('simple-voice-chat')
  self.assertTrue(ok,reason);self.assertEqual(path.read_bytes(),original)
  self.assertEqual(self.a._registry.get_installed_filename('simple-voice-chat'),path.name)
  self.assertEqual(self.a._mod_versions['simple-voice-chat']['installed'],'2.6.28+26.2')
  self.assertEqual(self.a._mod_statuses['simple-voice-chat'],'installed')
 def test_missing_voice_installs_verified_official_jar_and_preserves_settings(self):
  config=self.root/'config';config.mkdir();(config/'giraffe-updater.json').write_text('keep existing config')
  ok,reason=self.a._install_single('simple-voice-chat');self.assertTrue(ok,reason)
  seed=api._GR_ITEMS['simple-voice-chat'];data=(self.mods/seed['filename']).read_bytes()
  self.assertEqual(hashlib.sha256(data).hexdigest(),'f75148aa7206910400db860e1094a4872d8116912fe0fec744e39bc6a389222a')
  self.assertEqual((config/'giraffe-updater.json').read_text(),'keep existing config')
  self.assertEqual(len(list(self.mods.glob('*.jar'))),1)

if __name__=='__main__':unittest.main()
