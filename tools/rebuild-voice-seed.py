from pathlib import Path
import struct,zlib,zipfile,io,json,hashlib
r=Path(__file__).resolve().parents[1]
p=(r/'work/release-baseline.exe').read_bytes()
assert hashlib.sha256(p).hexdigest()=='bfea52ec10085b9eb31db5d88d722964c734d34eafacfd8338a3f0e6bb2d861a'
voice=(r/'work/official-voicechat.jar').read_bytes()
assert hashlib.sha256(voice).hexdigest()=='f75148aa7206910400db860e1094a4872d8116912fe0fec744e39bc6a389222a'
items=json.loads((r/'assets/girin-required-index.json').read_text());item=next(x for x in items if x['id']=='simple-voice-chat');assert len(items)==7
at=p.rfind(b'MEI\014\013\012\013\016');_,size,to,tl,pv,lib=struct.unpack('!8sIIII64s',p[at:at+88]);start=at+88-size;pos=start+to
while pos<start+to+tl:
 n,off,l,raw,c,k=struct.unpack('!IIIIBc',p[pos:pos+18]);name=p[pos+18:pos+n].rstrip(b'\0').decode();pos+=n
 if name.replace('\\','/')=='assets/girin-required-seed.zip':
  d=p[start+off:start+off+l];d=zlib.decompress(d) if c else d;break
else:raise AssertionError('original seed not found')
b=io.BytesIO(d)
with zipfile.ZipFile(b,'a',zipfile.ZIP_DEFLATED) as z:
 assert item['member'] not in z.namelist();z.writestr(item['member'],voice)
(r/'assets/girin-required-seed.zip').write_bytes(b.getvalue())
print('Official voice payload added; original members preserved')
