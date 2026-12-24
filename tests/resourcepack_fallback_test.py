from content_management_test import ContentTests
from unittest.mock import patch
from pathlib import Path
import unittest
import modrinth_api as mr

class FallbackTests(ContentTests):
 def setUp(self):
  super().setUp();self.a._search_mod_by_id['rp:OLD']={'id':'rp:OLD','slug':'old-pack','name':'Old Pack','kind':'resourcepack'}
  self.v={'id':'OLD1','version_number':'3.1.1','version_type':'release','game_versions':['1.21.3'],'files':[{'filename':'old.zip','url':'https://cdn.modrinth.com/pack.zip','hashes':{'sha1':'hash'}}]}
 def test_confirm_required_before_any_download(self):
  with patch.object(mr,'get_latest_compatible_version',return_value=None),patch.object(mr,'get_latest_resourcepack_version',return_value=self.v),patch.object(mr,'download_file') as dl:
   r=self.a.install_resourcepack('rp:OLD');self.assertTrue(r['requires_confirmation']);self.assertEqual(r['version_id'],'OLD1');dl.assert_not_called()
  self.assertEqual(list(Path(self.a._resourcepacks_dir).glob('*.zip')),[])
 def test_confirmed_download_and_registry(self):
  def download(url,path,**kw):Path(path).write_bytes(b'new zip')
  with patch.object(mr,'get_latest_compatible_version',return_value=None),patch.object(mr,'get_latest_resourcepack_version',return_value=self.v),patch.object(mr,'get_version_by_id',return_value=self.v),patch.object(mr,'download_file',side_effect=download) as dl:
   r=self.a.install_resourcepack('rp:OLD','OLD1');self.assertTrue(r['ok'],r);self.assertTrue(r['unsupported']);dl.assert_called_once()
  self.assertTrue(self.a._resourcepack_registry.is_installed('rp:OLD'));self.assertFalse(self.a._registry.is_installed('rp:OLD'))
 def test_wrong_confirmation_reprompts(self):
  with patch.object(mr,'get_latest_compatible_version',return_value=None),patch.object(mr,'get_latest_resourcepack_version',return_value=self.v),patch.object(mr,'download_file') as dl:
   r=self.a.install_resourcepack('rp:OLD','different');self.assertTrue(r['requires_confirmation']);dl.assert_not_called()
 def test_compatible_still_preferred(self):
  with patch.object(mr,'get_latest_compatible_version',return_value=self.v),patch.object(mr,'get_latest_resourcepack_version') as fallback,patch.object(self.a,'_install_single',return_value=(True,None)) as install:
   self.assertTrue(self.a.install_resourcepack('rp:OLD')['ok']);fallback.assert_not_called();install.assert_called_once_with('rp:OLD',resourcepack_version_id='OLD1')
 def test_mod_cannot_use_fallback_endpoint(self):
  self.a._search_mod_by_id['normal']={'kind':'mod','slug':'normal'}
  with patch.object(mr,'get_latest_resourcepack_version') as fallback:self.assertFalse(self.a.install_resourcepack('normal','OLD1')['ok']);fallback.assert_not_called()
 def test_failure_keeps_existing_pack(self):
  path=Path(self.a._resourcepacks_dir,'old.zip');path.write_bytes(b'keep')
  with patch.object(mr,'get_latest_compatible_version',return_value=None),patch.object(mr,'get_latest_resourcepack_version',return_value=self.v),patch.object(mr,'get_version_by_id',return_value=self.v),patch.object(mr,'download_file',side_effect=OSError('offline')):
   self.assertFalse(self.a.install_resourcepack('rp:OLD','OLD1')['ok'])
  self.assertEqual(path.read_bytes(),b'keep')
 def test_unfiltered_api_and_release_preference(self):
  beta=dict(self.v,id='BETA',version_type='beta',date_published='2026-12-20T00:00:00Z');release=dict(self.v,date_published='2025-01-01T00:00:00Z')
  with patch.object(mr,'_get_json',return_value=[beta,release]) as get:
   self.assertEqual(mr.get_latest_resourcepack_version('old-pack')['id'],'OLD1');self.assertNotIn('game_versions',get.call_args.args[0]);self.assertNotIn('loaders',get.call_args.args[0])
if __name__=='__main__':unittest.main()
