"""Проверка среза или восстановление в новой папке, без изменения проекта."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import zipfile


def require(ok, message):
    if not ok:
        raise ValueError(str(message))


def plain(p):
    for node in (*reversed(p.parents), p):
        s = node.lstat()
        require(not (getattr(s, 'st_file_attributes', 0) & 1024 or node.is_symlink()), node)
    require(p == p.resolve(strict=True), p)
    return p


def local(name):
    path = Path(name)
    require(name and not path.anchor and ':' not in name and '\\' not in name, name)
    require(name == path.as_posix() and path.parts, name)
    for part in path.parts:
        require(part not in ('.','..') and not part.endswith(('.', ' ')), name)
        require(part.casefold() not in ('.git','.ssh','.codex','.agents'), name)
    return path


def sha(path):
    with plain(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def read(path):
    return json.loads(plain(path).read_text('utf-8-sig'))


def stream(f, length):
    require(length >= 0, 'Недопустимый размер')
    while length:
        b = f.read(min(length, 2 * 1024 * 1024))
        require(b, 'Обрыв данных')
        length -= len(b)
        yield b


def recovery(source, bundle, key, prefix='', output=None):
    """Use only the declared objects. Never run files extracted from an archive."""
    source = plain(source.absolute())
    bundle = plain(bundle.absolute())
    require(key.isidentifier(), key)
    if prefix:
        local(prefix.rstrip('/'))
    if key == 'layer02':
        spec = read(bundle / 'layer-complete.json')
        archive = plain(source / local(spec['archive']))
        expected = spec['sha256']
        parent = local(spec['archive']).parent
        files = {(parent / local(k)).as_posix(): (n, h, k, None)
                 for k,(n,h) in spec['files'].items()}
    else:
        folder = bundle / 'recovery'
        spec = read(folder / (key + '.json'))
        proof = read(folder / (key + '.verified.json'))
        archive = plain(folder / (key + '.zip'))
        if key == 'yards':
            expected = spec['sha']
            require(proof['sha'] == expected, 'Контрольные суммы расходятся')
            files = {path:(item['size'],item['hash'],'delta',None)
                     for path,item in spec['files'].items()}
        else:
            require(sha(folder / (key+'.json')) == proof['sha'], 'Изменилась опись')
            expected = spec['archiveSha']
            require(expected == proof['zip'], 'Изменился отпечаток архива')
            files = spec['index']
    require(sha(archive) == expected, 'Архив не совпадает с описью')
    chosen = {name:rec for name,rec in files.items() if name.startswith(prefix)}
    require(chosen and len({name.casefold() for name in chosen}) == len(chosen),
            'Пустая выборка или совпадающие имена')
    for name in chosen:
        local(name)
    if output is not None:
        output = output.absolute()
        plain(output.parent)
        require(not os.path.lexists(output) and output == output.resolve(), output)
        output.mkdir()
        plain(output)
    count = size = 0
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), 'Повтор имён в архиве')
        if key != 'layer02':
            require(json.loads(z.read('index.json')) == spec['files' if key=='yards' else 'index'],
                    'Не совпадает внутренняя опись')
        def chunks(name, ref, length):
            if key == 'yards':
                item = spec['files'][name]
                original = source / local(item['base'])
                require(sha(original) == item['source'], original)
                pos = 0
                with original.open('rb') as f:
                    for offset, n, start in item['rows']:
                        require(offset == pos and 0 < n <= length - pos, name)
                        if start >= 0:
                            f.seek(start)
                            yield from stream(f,n)
                        else:
                            chunk = item['hash']+'/'+str(pos)
                            require(z.getinfo(chunk).file_size == n, chunk)
                            with z.open(chunk) as fragment:
                                yield from stream(fragment,n)
                        pos += n
                require(pos == length, name)
            elif ref.startswith('local/') and key != 'layer02':
                f = plain(source / local(ref[6:]))
                s = f.lstat()
                require(stat.S_ISREG(s.st_mode) and s.st_size == length, f)
                with f.open('rb') as inp:
                    yield from stream(inp,length)
            else:
                require(key == 'layer02' or ref.startswith('items/'), ref)
                require(z.getinfo(ref).file_size == length, ref)
                with z.open(ref) as inp:
                    yield from stream(inp,length)
        for name,(n,digest,ref,modified) in chosen.items():
            dest = None
            if output is not None:
                new = output / local(name)
                new.parent.mkdir(exist_ok=True,parents=True)
                plain(new.parent)
                dest = new.open('xb')
            h = hashlib.sha256()
            written = 0
            try:
                for block in chunks(name,ref,n):
                    h.update(block)
                    written += len(block)
                    if dest:
                        dest.write(block)
            finally:
                if dest:
                    dest.close()
            require(written == n and h.hexdigest() == digest, name)
            if dest:
                require(sha(new) == digest, new)
                if modified is not None:
                    os.utime(new, ns=(modified,modified))
            count += 1
            size += n
    return count, size


if __name__ == '__main__':
    here = Path(__file__).absolute().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('key',choices=['ue','layer02','beasts','gear','qascenes','layers','stages','yards'])
    parser.add_argument('--store',type=Path,default=here)
    parser.add_argument('--root',type=Path)
    parser.add_argument('--prefix',default='')
    parser.add_argument('--to',type=Path,help='Только новая папка. По умолчанию сверка без записи.')
    args = parser.parse_args()
    total, length = recovery(args.root or args.store.parent.parent, args.store,
                             args.key, args.prefix, args.to)
    print('Восстановлено' if args.to else 'Проверено', total, 'файлов, байт', length)
