"""Build the editable XeLaTeX body, add running heads and folios with ReportLab, verify print output."""
from pathlib import Path
import tempfile,subprocess,re,io,os
import pymupdf as fitz
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
P=Path(__file__).resolve().parent
src=(P/'article.tex').read_text('utf8')
cited=set(k for s in re.findall(r'\\cite\{(.+?)\}',src) for k in s.split(','))
items=re.findall(r'\\bibitem\{(.*?)\}',(P/'references.tex').read_text('utf8'))
assert len(items)==len(set(items)) >=35 and set(items)==cited,(len(items),set(items)^cited)
name=(P/'header.txt').read_text('utf8').strip()
title=re.search(r'\\paper\{(.*?)\}\s*\n',src)[1].replace('\\emph{','').replace('}','').replace('\\\\',' ')
with tempfile.TemporaryDirectory() as td:
    for _ in range(2):
        result=subprocess.run(['xelatex','-halt-on-error','-interaction=nonstopmode','-output-directory='+td,'article.tex'],cwd=P,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if result.returncode:raise RuntimeError(result.stdout.decode(errors='replace')[-1600:])
    log=(Path(td)/'article.log').read_text('utf8',errors='replace')
    for line in log.splitlines():
        if 'Overfull' in line or 'Warning' in line or 'Missing character' in line:print(line)
    assert 'Overfull' not in log and 'undefined citations' not in log and 'Missing character' not in log
    doc=fitz.open(Path(td)/'article.pdf')
    widths=[]
    for i,page in enumerate(doc):
        text=page.get_text()
        assert '??' not in text and not page.get_links()
        contents=page.get_text('blocks')
        print(i+1,len(text),round(max(b[3] for b in contents)),text[:54].replace('\n',' '))
        f=io.BytesIO()
        w,h=page.rect.width,page.rect.height
        c=Canvas(f,pagesize=(w,h),invariant=True)
        c.setFillColor(HexColor('#006B66'))
        c.setFont('Helvetica-Bold',8)
        c.drawString(68,h-38,'RESEARCH ARTICLE')
        c.setFillColor(HexColor('#465F6B'))
        c.setFont('Helvetica',8)
        c.drawRightString(w-68,h-38,name)
        c.setStrokeColor(HexColor('#C2CFD3'));c.setLineWidth(.55)
        c.line(68,h-46,w-68,h-46);c.line(68,47,w-68,47)
        c.drawString(68,32,'Gounder and Schmidt     /     December 2026')
        c.drawRightString(w-68,32,f'{i+1}   /   {len(doc)}')
        c.showPage();c.save()
        layer=fitz.open(stream=f.getvalue(),filetype='pdf')
        page.show_pdf_page(page.rect,layer,0)
    doc.set_metadata({'title':title,'author':'Robin Gounder and Samuel Schmidt','keywords':re.findall(r'\\keywords\{([^}]+)\}',src)[-1]})
    doc.save(P/'article.pdf',garbage=4,deflate=True)
    doc.close()
