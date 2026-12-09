"""Similaridade de texto visível entre páginas de cidade (difflib, por palavra).
Uso: python3 sim.py <site_dir|URL_base> [main|todo] [pag1,pag2,...]   -> 'main' mede só o conteúdo de <main>;
3º argumento opcional = outras páginas (ex.: as de volume) no lugar das cidades."""
import re, difflib, itertools, html, sys, os, subprocess
root = sys.argv[1]; MAIN = len(sys.argv) > 2 and sys.argv[2] == 'main'
cs = ['itapema','balneario-camboriu','camboriu','itajai','navegantes','porto-belo','bombinhas',
      'tijucas','governador-celso-ramos','penha','balneario-picarras']
if len(sys.argv) > 3: cs = sys.argv[3].split(',')
def ler(c):
    if root.startswith('http'):
        return subprocess.run(['curl','-s',f'{root}/{c}/'],capture_output=True,text=True).stdout
    p = os.path.join(root, c, 'index.html')
    return open(p, encoding='utf-8').read() if os.path.exists(p) else None
def txt(s):
    if MAIN: s = re.search(r'<main>.*?</main>', s, re.S).group(0)
    s = re.sub(r'<head>.*?</head>|<script.*?</script>|<style.*?</style>|<svg.*?</svg>', '', s, flags=re.S)
    return html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s))).split()
T = {c: txt(s) for c in cs if (s := ler(c))}
rs = sorted(((difflib.SequenceMatcher(None, T[a], T[b], autojunk=False).ratio(), a, b)
             for a, b in itertools.combinations(T, 2)), reverse=True)
print("acima de 50%:", sum(r>=0.5 for r,_,_ in rs))
for r, a, b in (rs if len(sys.argv) > 3 else rs[:5]): print(f'{r:5.1%}  {a} × {b}')
print(f'menor {rs[-1][0]:.1%} | média {sum(r for r,_,_ in rs)/len(rs):.1%} | maior {rs[0][0]:.1%} | {len(rs)} pares')
