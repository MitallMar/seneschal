from pathlib import Path
import sys
from reportlab import rl_config
from reportlab.pdfgen import canvas
from pypdf import PdfReader

root=Path(sys.argv[1])
pages=sorted((root/'Листы').glob('*.png'))
assert len(pages)==10
rl_config.useA85=False
out=root/'Интерфейс.pdf'
doc=canvas.Canvas(str(out),pagesize=(960,540),pageCompression=1)
doc.setTitle('Две зарубки · Интерфейс')
doc.setAuthor('Устье')
doc.setSubject('Пять экранов. Имена, значения и контуры карты служат образцами.')
for n in [1,2,5,8,9,10,3,6,4,7]:
    f=pages[n-1]
    k='plate-'+str(n)
    doc.bookmarkPage(k)
    doc.addOutlineEntry(f.stem[3:].replace('-',' '),k,0)
    doc.drawImage(str(f),0,0,960,540)
    doc.showPage()
doc.save()
pdf=PdfReader(out,strict=True)
assert len(pdf.outline)==len(pdf.pages)==10
assert all(len(p.images)==1 for p in pdf.pages)
print('PDF',len(pdf.pages),out.stat().st_size)
