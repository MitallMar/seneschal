"""Независимые пробы CLI и отказы на испорченных копиях в памяти."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas


def run(*words):
    return subprocess.check_output(
        [sys.executable, '-I', '-B', '-X', 'utf8', str(atlas.ROOT / 'atlas.py'), *words],
        encoding='utf8')


def find(*words):
    args = ['find', *words, '--format', 'sketch', '--limit', '0']
    text = run(*args)
    assert text == run(*args)
    return [json.loads(row) for row in text.splitlines()]


class Retrieval(unittest.TestCase):
    def test_artist(self):
        for inputs, expected in [
            (['овальный щит', '--type', 'Щиты'], ['Y551','ZU308']),
            (['фигурный топор'], ['M694438','M30797','M30812']),
            (['--type','Арбалеты','--use','состязание'], ['M33741','M27376']),
            (['--type','Комплекты','--use','верхом','--era','5'], ['C95824','C170162','M27792']),
        ]:
            rows = find(*inputs)
            self.assertEqual([x['id'] for x in rows], expected)
            self.assertTrue(all(x['view'] and x['form'] and x['idea'] for x in rows))

    def test_loading(self):
        self.assertIn('C95881',run('sheet','axe','--format','sketch'))
        self.assertEqual(run('find','--code','EQ05'),run('find','eq05'))
        self.assertEqual(run('find','стеганка'),run('find','СТЁГАНКА'))
        self.assertEqual(run('find','--type','Щиты','--code','EQ02'),'')
        self.assertEqual([x['id'] for x in atlas.select(['M694438','Y551'])],['M694438','Y551'])
        self.assertNotIn('M27128',[x['id'] for x in find('--era','4','--type','Шлемы')])
        self.assertIn('M27128',[x['id'] for x in find('--era','6','--type','Шлемы')])
        self.assertNotIn('M244118',[x['id'] for x in find('--era','1')])
        with self.assertRaisesRegex(ValueError,'Не найдены'):
            atlas.select(['BAD'])

    def test_reject(self):
        original=list(atlas.stream())
        sec,mp=atlas.read('sections.json'),atlas.read('mapping.json')
        source=atlas.sheets()
        first=next(i for i,c in enumerate(original) if c['id']=='M694438')
        for path,wrong,cause in [
            (['size'],'12','единицы'),
            (['source','url'],'missing','ссылка Met'),
            (['source','license'],'?','права'),
            (['codes'],['EQ99'],'codes'),
            (['related'],['BAD'],'перекрёстная'),
            (['source','photos',1,'sha256'],original[first]['source']['photos'][0]['sha256'],'дубль снимка'),
        ]:
            cards=original.copy()
            cards[first]=deepcopy(cards[first])
            x=cards[first]
            for k in path[:-1]:
                x=x[k]
            x[path[-1]]=wrong
            with self.subTest(path=path),self.assertRaisesRegex(ValueError,cause):
                atlas.verify(cards,source,sec,mp)
        with self.assertRaisesRegex(ValueError,'Повтор или формат'):
            atlas.verify(original+[original[0]],source,sec,mp)
        pages=deepcopy(source)
        pages[0]['items'][0]['other']=999
        with self.assertRaisesRegex(ValueError,'ракурс'):
            atlas.verify(original,pages,sec,mp)
        atlas.verify(original,source,sec,mp)


if __name__ == '__main__':
    unittest.main()
