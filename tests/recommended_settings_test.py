import json,os,sys,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import recommended_settings as p
MANIFEST=json.loads((Path(__file__).resolve().parents[1]/'assets/recommended-settings.json').read_text())
class SettingsTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);(self.root/'mods').mkdir()
  (self.root/'options.txt').write_text('version:4903\nrenderDistance:4\nmaxFps:60\nsoundDevice:my-device\nresourcePacks:["mine"]\nkey_key.chat:key.keyboard.t\n')
 def mod(self,mid):
  with zipfile.ZipFile(self.root/'mods'/f'{mid}.jar','w') as z:z.writestr('fabric.mod.json',json.dumps({'id':mid}))
 def put(self,rel,data):
  path=self.root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data));return path
 def apply(self,groups):
  q=p.plan(self.root,MANIFEST,groups);return p.apply(self.root,MANIFEST,groups,q['token'])
 def test_identical_crlf_options_and_spaced_properties_are_not_rewritten(self):
  q=p.plan(self.root,MANIFEST,['keys','comfort'])
  self.apply(['keys','comfort'])
  (self.root/'options.txt').write_bytes((self.root/'options.txt').read_bytes().replace(b'\n',b'\r\n'))
  core=self.root/'config/yoonseul-core.properties'
  core.write_bytes(b'\xef\xbb\xbf'+core.read_bytes().replace(b'=',b' = ').replace(b'\n',b'\r\n'))
  before={f:f.read_bytes() for f in [self.root/'options.txt',core]}
  q=p.plan(self.root,MANIFEST,['keys','comfort']);self.assertEqual(q['changes'],[])
  result=p.apply(self.root,MANIFEST,['keys','comfort'],q['token']);self.assertEqual(result['changed'],0)
  for f,b in before.items():self.assertEqual(f.read_bytes(),b)
 def test_value_change_preserves_surrounding_lines_and_newlines(self):
  text='# header\r\nother = keep\r\n  enabled = false  \r\n'
  self.assertEqual(p.merge_lines(text,{'enabled':'true'},'='),'# header\r\nother = keep\r\n  enabled = true  \r\n')
  self.assertEqual(p.merge_lines('key:true',{'key':'true'},':'),'key:true')
  self.assertEqual(p.merge_lines('key:true',{'new':'yes'},':'),'key:true\nnew:yes\n')
 def test_no_mod_only_core_and_vanilla_and_original_keys(self):
  self.apply(['keys']);text=(self.root/'options.txt').read_text();self.assertIn('key_key.chat:key.keyboard.enter',text);self.assertIn('key_퀵메뉴 열기:key.keyboard.c',text);self.assertNotIn('key_key.push_to_talk:',text);self.assertFalse((self.root/'config/giraffe-hud.json').exists())
 def test_mod_detection_selects_original_unchanged_bindings(self):
  for mid in ['voicechat','inventoryhud','punchy','xaerominimap']:self.mod(mid)
  self.apply(['keys']);text=(self.root/'options.txt').read_text()
  for line in ['key_key.push_to_talk:key.keyboard.x','key_gui.xaero_enlarge_map:key.keyboard.z','key_key.inventoryhud.toggle:key.keyboard.i','key_key.punchy.inspect:key.keyboard.i']:self.assertIn(line,text)
 def test_mod_patch_preserves_other_fields_and_personal_files(self):
  self.mod('giraffe_clientinfo');hud=self.put('config/giraffe-hud.json',{'untouched':123});private=self.put('config/giraffe-quest.json',{'private':'do-not-change'})
  self.apply(['hud']);self.assertEqual(json.loads(hud.read_text())['untouched'],123);self.assertEqual(json.loads(private.read_text()),{'private':'do-not-change'})
 def test_keep_graphics_audio_and_pack_selection(self):
  self.apply(['keys','comfort']);text=(self.root/'options.txt').read_text()
  for l in ['renderDistance:4','maxFps:60','soundDevice:my-device','resourcePacks:["mine"]']:self.assertIn(l,text)
 def test_ledger_only_existing_hud(self):
  self.mod('nakin');hud=self.put('config/giraffe-ledger/local/test/hud.json',{'enabled':False,'extra':12});records=self.put('config/giraffe-ledger/local/test/2026-12-01.json',{'private':'transactions'});self.apply(['hud'])
  self.assertEqual(json.loads(hud.read_text())['scale'],70);self.assertEqual(json.loads(hud.read_text())['extra'],12);self.assertEqual(json.loads(records.read_text()),{'private':'transactions'})
 def test_backup_restore_exact_original_and_remove_new_files(self):
  self.mod('inventoryhud');before=(self.root/'options.txt').read_bytes();self.apply(['keys','hud']);self.assertTrue((self.root/'config/inventoryhud.json').exists());r=p.restore(self.root);self.assertTrue(r['ok']);self.assertEqual((self.root/'options.txt').read_bytes(),before);self.assertFalse((self.root/'config/inventoryhud.json').exists())
 def test_stale_preview_does_not_write(self):
  q=p.plan(self.root,MANIFEST,['keys']);(self.root/'options.txt').write_text('new-user-setting:true\n')
  with self.assertRaisesRegex(ValueError,'다시'):p.apply(self.root,MANIFEST,['keys'],q['token'])
  self.assertEqual((self.root/'options.txt').read_text(),'new-user-setting:true\n')
 def test_game_running_blocks_apply(self):
  q=p.plan(self.root,MANIFEST,['keys'])
  with self.assertRaisesRegex(ValueError,'게임'):p.apply(self.root,MANIFEST,['keys'],q['token'],lambda:True)
 def test_invalid_json_does_not_replace(self):
  self.mod('inventoryhud');f=self.root/'config/inventoryhud.json';f.parent.mkdir();f.write_text('{oops')
  with self.assertRaises(ValueError):p.plan(self.root,MANIFEST,['hud'])
  self.assertEqual(f.read_text(),'{oops')
 def test_failed_write_rolls_back(self):
  self.mod('inventoryhud');before=(self.root/'options.txt').read_bytes();q=p.plan(self.root,MANIFEST,['keys','hud']);original=p.atomic_write
  def write(path,data):
   if str(path)==str(self.root/'config/inventoryhud.json'):raise OSError('locked')
   return original(path,data)
  with patch.object(p,'atomic_write',side_effect=write):
   with self.assertRaises(OSError):p.apply(self.root,MANIFEST,['keys','hud'],q['token'])
  self.assertEqual((self.root/'options.txt').read_bytes(),before)
 def test_modified_after_apply_is_not_overwritten_by_restore(self):
  self.apply(['keys']);(self.root/'options.txt').write_text('my-new-setting:true\n')
  with self.assertRaisesRegex(ValueError,'자동 되돌리기'):p.restore(self.root)
  self.assertEqual((self.root/'options.txt').read_text(),'my-new-setting:true\n')
 def test_symlink_rejected(self):
  self.mod('inventoryhud');outside=self.root/'outside';outside.mkdir();(self.root/'config').symlink_to(outside,target_is_directory=True)
  with self.assertRaises(ValueError):p.plan(self.root,MANIFEST,['hud'])
 def test_unselected_keys_unchanged(self):
  before=(self.root/'options.txt').read_text();self.mod('inventoryhud');self.apply(['hud']);self.assertEqual((self.root/'options.txt').read_text(),before)
 def test_api_preview_does_not_apply_and_uses_own_game_folder(self):
  import api
  a=api.Api.__new__(api.Api);a._mods_dir=str(self.root/'mods')
  original=(self.root/'options.txt').read_bytes()
  with patch.object(api,'_resource',return_value=str(Path(__file__).resolve().parents[1]/'assets/recommended-settings.json')),patch.object(api,'_gr_game_active',return_value=False):
   preview=a.preview_recommended_settings(['keys']);self.assertTrue(preview['ok']);self.assertEqual((self.root/'options.txt').read_bytes(),original)
   result=a.apply_recommended_settings(['keys'],preview['token']);self.assertTrue(result['ok'],result)
   self.assertTrue(a.restore_recommended_settings()['ok'])
  self.assertEqual((self.root/'options.txt').read_bytes(),original)
 def test_game_started_during_apply_rolls_back(self):
  self.mod('inventoryhud');before=(self.root/'options.txt').read_bytes();q=p.plan(self.root,MANIFEST,['keys','hud'])
  with self.assertRaisesRegex(ValueError,'게임'):
   with patch('recommended_settings.commit_changes',wraps=p.commit_changes) as commit:
    count=[0]
    def active():count[0]+=1;return count[0]>=4
    p.apply(self.root,MANIFEST,['keys','hud'],q['token'],active)
  self.assertEqual((self.root/'options.txt').read_bytes(),before)
 def test_preset_has_no_personal_paths_or_records(self):
  text=json.dumps(MANIFEST,ensure_ascii=False)
  self.assertNotRegex(text,r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')
  for secret in ['giraffemc.com','mcef-modern','sodium-fingerprint','player-volumes','username-cache','onboarding_finished','microphone_activation_type']:self.assertNotIn(secret,text)
 def test_no_overwriting_other_profiles(self):
  self.mod('xaerominimap');other=self.root/'config/xaero/minimap/profiles/personal.cfg';other.parent.mkdir(parents=True);other.write_text('minimap_zoom=5\n');self.apply(['hud']);self.assertEqual(other.read_text(),'minimap_zoom=5\n')
if __name__=='__main__':unittest.main()
