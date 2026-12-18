from pathlib import Path
import struct,zlib,marshal,types,json,hashlib
r=Path(__file__).resolve().parents[1]
def unpack(path):
 p=path.read_bytes();a=p.rfind(b'MEI\014\013\012\013\016');_,n,to,tl,pv,lib=struct.unpack('!8sIIII64s',p[a:a+88]);s=a+88-n;i=s+to;out={}
 assert pv==312 and a+88==len(p)
 while i<s+to+tl:
  size,off,l,raw,c,k=struct.unpack('!IIIIBc',p[i:i+18]);name=p[i+18:i+size].rstrip(b'\0').decode();i+=size;d=p[s+off:s+off+l];d=zlib.decompress(d) if c else d;assert len(d)==raw;out[name]=d
 return p[:s],out
stub,a=unpack(r/'work/release-baseline.exe');newstub,b=unpack(r/'dist/Yoonseul_Launcher.exe')
assert stub==newstub and set(b)==set(a)|{'assets\\recommended-packs.json'};assert set(k for k in a if a[k]!=b[k])=={'PYZ.pyz','frontend\\nether-glass-launcher-standalone.html','assets\\girin-required-index.json','assets\\girin-required-seed.zip'}
def pyz(d):
 t=dict(marshal.loads(d[struct.unpack('!i',d[8:12])[0]:]));return {m:d[o:o+n] for m,(_,o,n) in t.items()}
old,new=pyz(a['PYZ.pyz']),pyz(b['PYZ.pyz']);assert old.keys()==new.keys();assert set(k for k in old if old[k]!=new[k])=={'api','app_meta','modrinth_api'}
for name in ('api','modrinth_api'):
 c=marshal.loads(zlib.decompress(new[name]));assert isinstance(c,types.CodeType)
 expected=compile((r/f'{name}.py').read_text(),c.co_filename,'exec')
 assert marshal.dumps(expected)==marshal.dumps(c)
print('PASS: archive integrity; Python 3.12 code; launcher stub, all JARs, login and other modules unchanged')

import io,zipfile
with zipfile.ZipFile(io.BytesIO(a['assets\\girin-required-seed.zip'])) as old,zipfile.ZipFile(io.BytesIO(b['assets\\girin-required-seed.zip'])) as new:
 assert new.testzip() is None
 for name in old.namelist(): assert old.read(name)==new.read(name)
 extra=set(new.namelist())-set(old.namelist());assert len(extra)==1
 assert hashlib.sha256(new.read(next(iter(extra)))).hexdigest()=='f75148aa7206910400db860e1094a4872d8116912fe0fec744e39bc6a389222a'
assert len(json.loads(b['assets\\girin-required-index.json']))==7
print('PASS: seven required mods, verified official voice JAR, all original seed members preserved')

recommendations=json.loads(b['assets\\recommended-packs.json'])
assert len(recommendations)==6 and len({p['project_id'] for p in recommendations})==6
print('PASS: all six identified resource-pack recommendations are bundled as metadata/icons')
