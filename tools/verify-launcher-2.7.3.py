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
assert stub==newstub and a.keys()==b.keys();assert set(k for k in a if a[k]!=b[k])=={'PYZ.pyz','frontend\\nether-glass-launcher-standalone.html'}
def pyz(d):
 t=dict(marshal.loads(d[struct.unpack('!i',d[8:12])[0]:]));return {m:d[o:o+n] for m,(_,o,n) in t.items()}
old,new=pyz(a['PYZ.pyz']),pyz(b['PYZ.pyz']);assert old.keys()==new.keys();assert set(k for k in old if old[k]!=new[k])=={'api','app_meta','modrinth_api'}
for name in ('api','modrinth_api'):
 c=marshal.loads(zlib.decompress(new[name]));assert isinstance(c,types.CodeType)
 expected=compile((r/f'{name}.py').read_text(),c.co_filename,'exec')
 assert marshal.dumps(expected)==marshal.dumps(c)
print('PASS: archive integrity; Python 3.12 code; launcher stub, all JARs, login and other modules unchanged')

meta={};exec(marshal.loads(zlib.decompress(new['app_meta'])),meta)
assert meta['APP_VERSION']=='2.7.3' and meta['APP_CHANNEL']=='release'
assert '2.7.3-mod-test' not in b['frontend\\nether-glass-launcher-standalone.html'].decode('utf-8')
print('PASS: official version 2.7.3, release channel')
