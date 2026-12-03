import csv, sys, collections, re
sys.stdout.reconfigure(encoding='utf-8')
for f in sys.argv[1:]:
    rows = list(csv.reader(open(f, encoding='utf-8')))[1:]
    print('#####', f, len(rows))
    bad = [ (i+2, r[:4]) for i,r in enumerate(rows) if not re.fullmatch(r'\d+(\.\d+)*', r[0].strip())]
    print('non-std item no:', bad[:30], len(bad))
    c = collections.Counter(re.sub(r'\s+',' ',r[9]).strip() for r in rows)
    for k,v in c.most_common(): print(f'  {v:4} | {k!r}')
    print('rev', collections.Counter(r[4].strip() for r in rows))
    ops = collections.Counter(x.strip() for r in rows for x in r[15:] if x.strip())
    print('ops', ops.most_common())
    pn = collections.Counter(r[2].strip() for r in rows)
    print('pn odd:', [p for p in pn if not re.match(r'^(GE|SC|STD-|RM-)', p)][:60])
    print('suppliers', collections.Counter(r[12].strip() for r in rows).most_common(15))
    print('ozel', collections.Counter(re.sub(r'\s+',' ',r[7]).strip() for r in rows).most_common(30))
    print('mat', collections.Counter(re.sub(r'\s+',' ',r[5]).strip() for r in rows).most_common(40))
    print('qty odd', [(r[0], r[1], r[14]) for r in rows if not re.fullmatch(r'\d+', r[1].strip()) or not re.fullmatch(r'\d+', r[14].strip())][:30])
    print('lead', collections.Counter(r[10].strip() for r in rows).most_common(10))
    print('std', collections.Counter(r[6].strip() for r in rows).most_common(30))
