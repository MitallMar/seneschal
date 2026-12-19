"""Check PDF structure and internal navigation separately from the page renders."""
import sys
from pathlib import Path
from pypdf import PdfReader

book = Path(sys.argv[1])
reader = PdfReader(book, strict=True)
assert len(reader.pages) == len(reader.outline) == 22
assert not reader.is_encrypted
pages = {page.indirect_reference.idnum: i for i, page in enumerate(reader.pages, 1)}
heads = [reader.get_destination_page_number(o) + 1 for o in reader.outline]
assert heads == list(range(1,23))
counts = 0
for i, page in enumerate(reader.pages, 1):
    assert (page.mediabox.width, page.mediabox.height) == (1200,750)
    text = page.extract_text()
    assert len(text)>50 and not any(b in text for b in ('\ufffd','\x00','□','■'))
    nav = []
    for link in page.get('/Annots', []):
        obj = link.get_object()
        assert obj['/Subtype']=='/Link' and obj['/Dest'][0].idnum in pages
        left,bottom,right,top=obj['/Rect']
        assert 0<=left<right<=1200 and 0<=bottom<top<=750
        nav.append(pages[obj['/Dest'][0].idnum])
    assert nav == ([3,5,10,14,17,19,21] if i==2 else [2]), (i,nav)
    counts += len(nav)
    if i == 2: assert '14 нажатий' in text
    if i == 15: assert 'На четыре доли' in text
    if i == 20: assert '45 минут' in text
    if i == 22: assert 'Свет для зала' in text
print('OK pages', len(reader.pages), 'bookmarks', len(reader.outline), 'links',counts)
