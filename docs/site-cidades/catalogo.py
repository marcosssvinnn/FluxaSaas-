"""Converte o "Catálogo de bombas de calor inverter" (exportado da planilha como .xlsx ou .csv) no arquivo de
dados da calculadora: site-fluxa/assets/catalogo-bombas.json. Pra trocar ou incluir modelos, exporta a planilha de
novo e roda isto — o código da calculadora não muda.
Uso: python3 -I catalogo.py <catalogo.xlsx|catalogo.csv> <site_dir>   (29/11/2026)"""
import sys, os, json, csv, re
ARQ, SITE = sys.argv[1], sys.argv[2]
COLS = {'Marca': 'marca', 'Modelo': 'modelo', 'Capacidade nominal (BTU/h)': 'nominal', 'Capacidade a 15 °C (BTU/h)': 'cap15',
        'Tensão': 'tensao', 'Link afiliado Mercado Livre': 'link', 'Foto (URL)': 'foto', 'Destaque': 'destaque', 'Corrente máx. (A)': 'corrente'}

def linhas():
    if ARQ.lower().endswith('.xlsx'):
        import openpyxl
        wb = openpyxl.load_workbook(ARQ, data_only=True)   # data_only: lê o valor calculado das fórmulas (75%)
        ws = wb['Catálogo'] if 'Catálogo' in wb.sheetnames else wb.worksheets[0]
        it = ws.iter_rows(values_only=True)
    else:
        f = open(ARQ, encoding='utf-8-sig', newline='')
        amostra = f.read(4096); f.seek(0)
        it = csv.reader(f, dialect=csv.Sniffer().sniff(amostra, delimiters=',;\t'))
    cab = [str(c or '').strip() for c in next(it)]
    for r in it:
        yield {cab[i]: r[i] for i in range(min(len(cab), len(r)))}

def num(v):
    if v is None or v == '': return None
    if isinstance(v, (int, float)): return float(v)
    s = str(v).strip().replace(' ', '').replace(' ', '')
    if re.fullmatch(r'\d{1,3}(\.\d{3})+(,\d+)?', s): s = s.replace('.', '').replace(',', '.')   # 26.000 / 18,74
    else: s = s.replace(',', '.')
    try: return float(s)
    except ValueError: return None

def bool_(v):
    if isinstance(v, bool): return v
    return str(v or '').strip().lower() in ('true', 'verdadeiro', 'sim', 'x', '1', '✓')

saida = os.path.join(SITE, 'assets', 'catalogo-bombas.json')
# link já preenchido no JSON (à mão ou por catalogo-fotos.py) não se perde se a planilha vier sem link (05/12/2026)
_chave = lambda marca, modelo: (str(marca).strip().lower(), re.sub(r'\s+', ' ', str(modelo).strip().lower()))
try: _antigos = json.load(open(saida, encoding='utf-8'))['modelos']
except (OSError, ValueError, KeyError): _antigos = []
_links_antigos = {_chave(m['marca'], m['modelo']): m.get('link', '') for m in _antigos}
modelos, faltando = [], []
for r in linhas():
    d = {COLS[k]: r.get(k) for k in COLS}
    if not (d['marca'] and d['modelo']): continue
    m = {'marca': str(d['marca']).strip(), 'modelo': str(d['modelo']).strip(), 'nominal': num(d['nominal']), 'cap15': num(d['cap15']),
         'tensao': str(d['tensao'] or '').strip(), 'link': str(d['link'] or '').strip(), 'foto': str(d['foto'] or '').strip(),
         'destaque': bool_(d['destaque']), 'corrente': num(d['corrente'])}
    if not m['link']: m['link'] = str(_links_antigos.get(_chave(m['marca'], m['modelo'])) or '').strip()
    if not m['nominal'] or not m['cap15']: raise SystemExit(f'capacidade faltando em {m["marca"]} {m["modelo"]}')
    for k in ('link', 'foto'):
        if m[k] and not m[k].startswith('https://'): raise SystemExit(f'{k} precisa começar com https:// em {m["marca"]} {m["modelo"]}')
    if not m['link']: faltando.append(m['marca'] + ' ' + m['modelo'])
    modelos.append(m)
# modelo que está no JSON com link mas não na planilha (incluído à mão, ex.: Sodramar em 05/12/2026) continua no catálogo
_na_planilha = {_chave(m['marca'], m['modelo']) for m in modelos}
mantidos = [m for m in _antigos if m.get('link') and _chave(m['marca'], m['modelo']) not in _na_planilha]
modelos += mantidos
import datetime
json.dump({'atualizado': datetime.date.today().isoformat(), 'modelos': modelos}, open(saida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(modelos), 'modelos ·', len(modelos) - len(faltando), 'com link de afiliado (só esses aparecem na calculadora)')
if faltando: print('sem link:', ', '.join(faltando))
if mantidos: print('mantidos do JSON (não estão na planilha, conferir se ainda valem):', ', '.join(m['marca'] + ' ' + m['modelo'] for m in mantidos))
