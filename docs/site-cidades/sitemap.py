import re, sys, xml.dom.minidom
p = sys.argv[1]; s = open(p, encoding='utf-8').read()
for c in ['itapema','balneario-camboriu','camboriu','itajai','navegantes','porto-belo','bombinhas']:
    s, k = re.subn(rf'(<loc>https://www\.fluxapiscinas\.com\.br/{c}/</loc><lastmod>)[^<]*', r'\g<1>2026-11-28', s); assert k == 1, c
if 'tijucas/' not in s:
    novas = ''.join(f'  <url><loc>https://www.fluxapiscinas.com.br/{c}/</loc><lastmod>2026-11-28</lastmod><priority>0.6</priority></url>\n'
                    for c in ['tijucas','governador-celso-ramos','penha','balneario-picarras'])
    s = s.replace('  <url><loc>https://www.fluxapiscinas.com.br/codigo-de-erro', novas + '  <url><loc>https://www.fluxapiscinas.com.br/codigo-de-erro', 1)
open(p, 'w', encoding='utf-8').write(s); xml.dom.minidom.parse(p); print('sitemap', s.count('<url>'))
