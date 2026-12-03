# mbom: EBOM → MBOM/SBOM servisi

ERP'nin yanında çalışan ayrı bir modül. Yerel SQLite kullanır, ERP'ye ya da canlı veritabanına **yazmaz**.
Analiz ve plan: `analysis/` (başlangıç: `analysis/ROADMAP.md`).

```powershell
python -m venv .venv; .venv\Scripts\pip install -e .[dev]

.venv\Scripts\erp analyze                                           # analysis/ raporlarını yeniden üret
.venv\Scripts\erp import-ebom --source data/raw/GE070101_Sayfa1.csv --dry-run   # fark + hata raporu, yazmaz
.venv\Scripts\erp import-ebom --source data/raw/GE070101_Sayfa1.csv             # yerel mbom.db'ye yazar (idempotent)
.venv\Scripts\erp tree GE070101 --level 2           # ağaç; --where-used, --as-of 2027-01-01, --bom-type SBOM
.venv\Scripts\erp cost GE070101 --params config/cost_params.json
.venv\Scripts\erp wo GE070101000800 --qty 2         # iş emri önizleme; --save taslak, --approve WO-… --user ad
.venv\Scripts\erp mrp --demand GE070102=60 --stock stok.csv
.venv\Scripts\erp eco list | eco review ECO-GE070101-001 --user ad | eco released … --effective 2027-01-15
.venv\Scripts\erp serial create --code GE070101 ; erp serial trace --serial-no …
.venv\Scripts\erp ship GE070101 --serial VNC-0001
.venv\Scripts\python -m pytest
```

Kaynak `--source` olarak csv, xlsx (Sayfa1) ya da Google Sheets URL'i (`…/edit#gid=…`, CSV export üzerinden) alır.
