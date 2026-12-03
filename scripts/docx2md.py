"""docx -> markdown-ish text (pandoc yerine). Paragraf + tabloları belge sırasıyla döker."""
import sys, docx
from docx.table import Table
from docx.text.paragraph import Paragraph
d = docx.Document(sys.argv[1])
out = []
for el in d.element.body.iterchildren():
    tag = el.tag.split('}')[1]
    if tag == 'p':
        p = Paragraph(el, d)
        t = p.text.strip()
        if not t: continue
        st = p.style.name if p.style is not None else ''
        if st.startswith('Heading'):
            lvl = ''.join(c for c in st if c.isdigit()) or '1'
            out.append('#' * int(lvl) + ' ' + t)
        elif 'List' in st:
            out.append('- ' + t)
        else:
            out.append(t)
        out.append('')
    elif tag == 'tbl':
        tb = Table(el, d)
        rows = [[c.text.strip().replace('\n', ' ').replace('|', '/') for c in r.cells] for r in tb.rows]
        if not rows: continue
        n = max(len(r) for r in rows)
        rows = [r + [''] * (n - len(r)) for r in rows]
        out.append('| ' + ' | '.join(rows[0]) + ' |')
        out.append('|' + '---|' * n)
        for r in rows[1:]:
            out.append('| ' + ' | '.join(r) + ' |')
        out.append('')
sys.stdout.reconfigure(encoding='utf-8')
print('\n'.join(out))
