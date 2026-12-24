"""Selective, reversible settings patches. No account data or executable payloads."""
import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
import uuid
from datetime import datetime, timezone
import zipfile

_LOCK = threading.Lock()
GROUPS = {'keys', 'hud', 'comfort'}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def safe_path(root, relative):
    relative = Path(relative)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('잘못된 설정 경로')
    target = root / relative
    target.resolve().relative_to(root.resolve())
    for item in [target, *target.parents]:
        if item == root: break
        if item.is_symlink(): raise ValueError('링크된 설정 경로는 적용할 수 없습니다.')
    return target

def installed_mods(root):
    result = set()
    for p in sorted((root/'mods').glob('*.jar')):
        try:
            with zipfile.ZipFile(p) as z:
                data = z.read('fabric.mod.json')
                if len(data) > 1024*1024: continue
                mid = json.loads(data).get('id', '')
                result.add(''.join(c for c in mid.lower() if c.isalnum()))
        except (OSError, ValueError, KeyError, zipfile.BadZipFile):
            continue
    return result

def matches(ids, installed):
    return not ids or any(''.join(c for c in v.lower() if c.isalnum()) in installed for v in ids)

def merge_json(old, patch):
    if not isinstance(old, dict): raise ValueError('설정 JSON 형식이 객체가 아닙니다.')
    result = copy.deepcopy(old)
    for key, value in patch.items():
        if isinstance(value, dict):
            result[key] = merge_json(result.get(key, {}), value)
        else:
            result[key] = copy.deepcopy(value)
    return result

def merge_lines(text, values, separator):
    """Patch values, retaining unchanged lines, spacing and newline convention."""
    result = []; seen = set()
    newline = '\r\n' if '\r\n' in text else '\n'
    for line in text.splitlines(keepends=True):
        body = line.rstrip('\r\n'); ending = line[len(body):]
        if body.lstrip().startswith(('#', '!')) or separator not in body:
            result.append(line); continue
        prefix, current = body.split(separator, 1)
        key = prefix.strip()
        if key not in values:
            result.append(line); continue
        seen.add(key)
        desired = str(values[key])
        if current.strip() == desired:
            result.append(line)
        else:
            leading = current[:len(current)-len(current.lstrip())]
            trailing = current[len(current.rstrip()):]
            result.append(prefix+separator+leading+desired+trailing+ending)
    missing = [k for k in values if k not in seen]
    if missing and result and not result[-1].endswith(('\n', '\r')):
        result[-1] += newline
    result.extend(k+separator+str(values[k])+newline for k in missing)
    return ''.join(result)

def plan(root, manifest, groups):
    root = Path(root).resolve(); groups = set(groups)
    if not groups or not groups <= GROUPS: raise ValueError('적용할 설정 항목을 선택해 주세요.')
    if not (root/'options.txt').is_file(): raise ValueError('먼저 게임을 한 번 실행하고 완전히 종료해 주세요.')
    installed = installed_mods(root); patches = []; skipped = []
    values = {}
    if 'keys' in groups:
        values.update(manifest['options']['keys']['vanilla']); values.update(manifest['options']['keys']['core'])
        for entry in manifest['options']['keys']['mods']:
            if matches(entry['mods'], installed): values.update(entry['values'])
    if 'comfort' in groups: values.update(manifest['options']['comfort'])
    if values: patches.append(('options.txt', 'options', values))
    for item in manifest['files']:
        if item['group'] not in groups: continue
        if not matches(item['mods'], installed):
            skipped.append(item['path']); continue
        if item.get('existing_glob'):
            # The fixed preset contains values only, never the sender's account path.
            paths = [p.relative_to(root).as_posix() for p in sorted(root.glob(item['existing_glob'])) if p.is_file()]
            if not paths: skipped.append(item['path']+' (최초 설정 파일 없음)')
        else: paths = [item['path']]
        for path in paths: patches.append((path,item['format'],item['values']))
    changes=[]; fingerprints=[]
    for rel,fmt,patch in patches:
        path=safe_path(root,rel); old=path.read_bytes() if path.exists() else None
        if old is not None and len(old)>2*1024*1024: raise ValueError('설정 파일 크기가 예상보다 큽니다: '+rel)
        text=(old or b'').decode('utf-8-sig')
        if fmt=='json':
            before=json.loads(text) if text.strip() else {}
            after=merge_json(before,patch)
            new=old if old is not None and before==after else (json.dumps(after,ensure_ascii=False,indent=2)+'\n').encode()
        elif fmt in ('options','properties'):
            merged=merge_lines(text,patch,':' if fmt=='options' else '=')
            new=old if old is not None and merged==text else ((b'\xef\xbb\xbf' if old and old.startswith(b'\xef\xbb\xbf') else b'')+merged.encode())
        elif fmt=='text': new=patch.encode()
        else: raise ValueError('알 수 없는 설정 형식')
        fingerprints.append([rel, digest(old) if old is not None else None, digest(new)])
        if old!=new: changes.append({'path':rel,'old':old,'new':new})
    token=digest(json.dumps([manifest['id'], sorted(groups),sorted(installed), fingerprints],ensure_ascii=False).encode())
    return {'changes':changes,'skipped':sorted(set(skipped)),'token':token}

def atomic_write(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix='.yoonseul-preset-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as out: out.write(data); out.flush(); os.fsync(out.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name): os.unlink(name)

def commit_changes(root, changes, game_active=lambda:False):
    applied=[]
    try:
        for c in changes:
            if game_active(): raise ValueError('게임이 실행되어 설정 변경을 중단했습니다.')
            path=safe_path(root,c['path'])
            # Catch edits that occurred after planning, before any overwrite.
            current=path.read_bytes() if path.exists() else None
            if current!=c['old']: raise ValueError('설정 파일이 변경되었습니다. 다시 미리 확인해 주세요.')
            if c['new'] is None:
                if path.exists(): path.unlink()
            else: atomic_write(path,c['new'])
            applied.append(c)
    except Exception:
        errors=[]
        for c in reversed(applied):
            try:
                path=safe_path(root,c['path'])
                if c['old'] is None: path.unlink(missing_ok=True)
                else: atomic_write(path,c['old'])
            except OSError as exc: errors.append(str(exc))
        if errors: raise RuntimeError('일부 설정 복구가 보류되었습니다. 백업 폴더를 확인해 주세요.')
        raise

def apply(root, manifest, groups, token, game_active=lambda:False):
    with _LOCK:
        if game_active(): raise ValueError('게임을 완전히 종료한 뒤 적용해 주세요.')
        root=Path(root).resolve(); p=plan(root,manifest,groups)
        if token!=p['token']: raise ValueError('설정이 변경되었습니다. 미리 확인을 다시 눌러 주세요.')
        if not p['changes']: return {'ok':True,'changed':0,'message':'이미 같은 설정입니다.'}
        batch=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+uuid.uuid4().hex[:10]
        backup=safe_path(root,'launcher-backups/recommended-settings/'+batch); backup.mkdir(parents=True)
        record={'schema':1,'preset':manifest['id'],'root':str(root),'state':'prepared','files':[]}
        for c in p['changes']:
            record['files'].append({'path':c['path'],'existed':c['old'] is not None,'old_hash':digest(c['old']) if c['old'] is not None else None,'applied_hash':digest(c['new'])})
            if c['old'] is not None: atomic_write(safe_path(backup,c['path']),c['old'])
        atomic_write(backup/'backup.json',json.dumps(record,ensure_ascii=False,indent=2).encode())
        if game_active(): raise ValueError('게임이 실행되어 적용을 중단했습니다. 종료 후 다시 시도해 주세요.')
        commit_changes(root,p['changes'],game_active)
        try:
            record['state']='applied';atomic_write(backup/'backup.json',json.dumps(record,ensure_ascii=False,indent=2).encode())
        except Exception:
            commit_changes(root,[{'path':c['path'],'old':c['new'],'new':c['old']} for c in reversed(p['changes'])])
            raise
        return {'ok':True,'changed':len(p['changes']),'backup':str(backup),'message':'기본 설정을 적용했습니다. 게임을 실행해 확인해 주세요.'}

def restore(root, game_active=lambda:False):
    with _LOCK:
        if game_active(): raise ValueError('게임을 완전히 종료한 뒤 되돌려 주세요.')
        root=Path(root).resolve(); parent=safe_path(root,'launcher-backups/recommended-settings')
        for path in sorted(parent.glob('*/backup.json'),reverse=True):
            safe_path(root,path.relative_to(root)); record=json.loads(path.read_text())
            if record.get('state')=='applied': break
        else: raise ValueError('되돌릴 기본 설정 백업이 없습니다.')
        if record.get('root')!=str(root): raise ValueError('현재 게임 폴더의 백업이 아닙니다.')
        changes=[]
        for item in record['files']:
            target=safe_path(root,item['path']); current=target.read_bytes() if target.exists() else None
            if current is None or digest(current)!=item['applied_hash']:
                raise ValueError('적용 후 수정되거나 게임에서 다시 저장한 설정이 있습니다. 자동 되돌리기를 중단했습니다. 백업 폴더에서 필요한 파일만 복원해 주세요.')
            old=safe_path(path.parent,item['path']).read_bytes() if item['existed'] else None
            if old is not None and digest(old)!=item['old_hash']: raise ValueError('백업 파일을 검증하지 못했습니다.')
            changes.append({'path':item['path'],'old':current,'new':old})
        if game_active(): raise ValueError('게임이 실행되어 되돌리기를 중단했습니다.')
        commit_changes(root,changes,game_active)
        record['state']='restored';atomic_write(path,json.dumps(record,ensure_ascii=False,indent=2).encode())
        return {'ok':True,'changed':len(changes),'message':'적용 전 설정으로 되돌렸습니다.'}
