from pathlib import Path
import struct,zlib,marshal,types,hashlib,json
ROOT=Path(__file__).resolve().parents[1]
VERSION='2.7.5'
BASE_SHA='8af510fa91b49ddc7b543c979ce3ef4039f24157dc51ca42c79a5d617cdfd1c7'
original=(ROOT/'work/release-2.7.4.exe').read_bytes()
assert hashlib.sha256(original).hexdigest()==BASE_SHA
magic=b'MEI\014\013\012\013\016';a=original.rfind(magic)
_,length,tocoff,toclen,pyver,pylib=struct.unpack('!8sIIII64s',original[a:a+88])
assert pyver==312 and a+88==len(original)
start=a+88-length;pos=start+tocoff;entries=[];changed=[];module_changes=[]
def version(c):
 return c.replace(co_consts=tuple(VERSION if v=='2.7.4' else version(v) if isinstance(v,types.CodeType) else v for v in c.co_consts))
while pos<start+tocoff+toclen:
 size,off,n,raw,comp,kind=struct.unpack('!IIIIBc',original[pos:pos+18]);name=original[pos+18:pos+size].rstrip(b'\0').decode();packed=original[start+off:start+off+n];data=zlib.decompress(packed) if comp else packed
 if name=='PYZ.pyz':
  table=struct.unpack('!i',data[8:12])[0];toc=marshal.loads(data[table:]);out=bytearray(data[:12]);newtoc=[]
  for mod,(typ,ofs,count) in (toc.items() if isinstance(toc,dict) else toc):
   chunk=data[ofs:ofs+count]
   if mod in ('api','modrinth_api','app_meta'):
    old=marshal.loads(zlib.decompress(chunk))
    code=version(old) if mod=='app_meta' else compile((ROOT/f'{mod}.py').read_text(),old.co_filename,'exec')
    chunk=zlib.compress(marshal.dumps(code),6);module_changes.append(mod)
   newtoc.append((mod,(typ,len(out),len(chunk))));out.extend(chunk)
  code=compile((ROOT/'recommended_settings.py').read_text(),'recommended_settings.py','exec')
  chunk=zlib.compress(marshal.dumps(code),6);newtoc.append(('recommended_settings',(0,len(out),len(chunk))));out.extend(chunk);module_changes.append('recommended_settings')
  out[8:12]=struct.pack('!i',len(out));out.extend(marshal.dumps(newtoc));data=bytes(out);changed.append(name)
 elif name.endswith('nether-glass-launcher-standalone.html'):
  data=(ROOT/'frontend/nether-glass-launcher-standalone.html').read_bytes().replace(b'2.7.4',VERSION.encode());changed.append(name)
 if name in changed:raw=len(data);packed=zlib.compress(data,9) if comp else data
 entries.append((name,kind,comp,raw,packed));pos+=size
asset_name='assets\\recommended-settings.json'
asset_data=(ROOT/'assets/recommended-settings.json').read_bytes()
assert not any(e[0]==asset_name for e in entries)
asset_kind=next(e[1] for e in entries if e[0].endswith('girin-required-index.json'))
entries.append((asset_name,asset_kind,1,len(asset_data),zlib.compress(asset_data,9)));changed.append(asset_name)
archive=bytearray();toc=bytearray()
for name,kind,comp,raw,packed in entries:
 off=len(archive);archive.extend(packed);encoded=name.encode()+b'\0';size=(18+len(encoded)+15)//16*16
 toc.extend(struct.pack('!IIIIBc',size,off,len(packed),raw,comp,kind)+encoded+b'\0'*(size-18-len(encoded)))
off=len(archive);archive.extend(toc);archive.extend(struct.pack('!8sIIII64s',magic,len(archive)+88,off,len(toc),pyver,pylib))
(ROOT/'dist').mkdir(exist_ok=True)
output=ROOT/'dist/Yoonseul_Launcher.exe';output.write_bytes(original[:start]+archive)
info={'version':VERSION,'file':output.name,'size':output.stat().st_size,'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),'baseline_sha256':BASE_SHA,'changed_archive_entries':changed,'changed_modules':module_changes}
(ROOT/'dist/build-result.json').write_text(json.dumps(info,ensure_ascii=False,indent=2));print(json.dumps(info,ensure_ascii=False))
