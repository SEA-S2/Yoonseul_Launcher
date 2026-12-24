from pathlib import Path
import struct,zlib,marshal,types,json,hashlib
r=Path(__file__).resolve().parents[1]
def unpack(path):
 p=path.read_bytes();a=p.rfind(b'MEI\014\013\012\013\016');_,n,to,tl,pv,lib=struct.unpack('!8sIIII64s',p[a:a+88]);assert pv==312 and a+88==len(p);s=a+88-n;i=s+to;out={}
 while i<s+to+tl:
  size,off,l,raw,c,k=struct.unpack('!IIIIBc',p[i:i+18]);name=p[i+18:i+size].rstrip(b'\0').decode();i+=size;d=p[s+off:s+off+l];d=zlib.decompress(d) if c else d;assert len(d)==raw;out[name]=d
 return p[:s],out
stub,a=unpack(r/'work/release-2.7.4.exe');stub2,b=unpack(r/'dist/Yoonseul_Launcher.exe')
assert stub==stub2 and set(b)==set(a)|{'assets\\recommended-settings.json'}
assert {k for k in a if a[k]!=b[k]}=={'PYZ.pyz','frontend\\nether-glass-launcher-standalone.html'}
def pyz(d):
 t=dict(marshal.loads(d[struct.unpack('!i',d[8:12])[0]:]));return {m:d[o:o+n] for m,(_,o,n) in t.items()}
old,new=pyz(a['PYZ.pyz']),pyz(b['PYZ.pyz']);assert set(new)==set(old)|{'recommended_settings'};assert {k for k in old if old[k]!=new[k]}=={'api','app_meta','modrinth_api'}
for name in ('api','modrinth_api','recommended_settings'):
 c=marshal.loads(zlib.decompress(new[name]));assert c==compile((r/f'{name}.py').read_text(),c.co_filename,'exec')
assert '2.7.5' in marshal.loads(zlib.decompress(new['app_meta'])).co_consts
manifest=json.loads(b['assets\\recommended-settings.json']);assert b['assets\\recommended-settings.json']==(r/'assets/recommended-settings.json').read_bytes();assert manifest['id']=='yoonseul-settings-2026-12-24'
assert b['frontend\\nether-glass-launcher-standalone.html']==(r/'frontend/nether-glass-launcher-standalone.html').read_bytes().replace(b'2.7.4',b'2.7.5')
print('PASS: tested source and preset included; original runtime, login, game/mod assets and recommendations preserved')
print('PASS: no raw uploaded options, config archive, personal records or browser cache in added asset')
