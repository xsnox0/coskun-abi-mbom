import csv, sys, collections
sys.stdout.reconfigure(encoding='utf-8')
f = sys.argv[1]
rows = list(csv.reader(open(f, encoding='utf-8')))
h = rows[0]; print(len(h), h)
print('rows', len(rows)-1)
for r in rows[1:int(sys.argv[2]) if len(sys.argv)>2 else 40]:
    print(r[:15], [x for x in r[15:] if x])
