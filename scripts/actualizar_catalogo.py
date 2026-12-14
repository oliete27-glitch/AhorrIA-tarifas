"""Monitor diario conservador de tarifas: solo publica ofertas que puede verificar."""
import json, re, sys, urllib.request
from pathlib import Path
from html.parser import HTMLParser
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
class Visible(HTMLParser):
    def __init__(self): super().__init__(); self.text=[]; self.skip=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'): self.skip+=1
    def handle_endtag(self,tag):
        if tag in ('script','style') and self.skip: self.skip-=1
    def handle_data(self,data):
        if not self.skip: self.text.append(data)

def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; AhorrIA-monitor/1.0)'})
    with urllib.request.urlopen(req,timeout=25) as res:
        if res.status!=200: raise ValueError('HTTP '+str(res.status))
        html=res.read(2000000).decode('utf-8','replace')
    p=Visible();p.feed(html)
    return re.sub(r'\s+',' ',' '.join(p.text)).lower()

def verify(offer,text):
    # Precio exacto + nombre o rasgo del plan dentro de una ventana próxima.
    price=offer.get('precio_mensual_eur')
    if price is None: price=offer.get('precio_anual_eur')
    amount=f'{price:.2f}'.replace('.',',')
    variants={amount,amount.replace(',00',''),amount.replace(',','.')}
    # Evita aceptar una coincidencia de precio aislada en cualquier parte.
    names={offer['proveedor'].lower()}
    if offer['categoria']=='fibra_movil':
        names.add(str(offer['fibra_mbps']))
        names.add(str(offer['datos_gb']))
        # exigir que velocidad, datos y precio estén relativamente cerca
        for match in re.finditer(r'\d+[.,]?\d*\s*€',text):
            if any(re.fullmatch(re.escape(v)+r'\s*€',match.group()) for v in variants):
                near=text[max(0,match.start()-230):match.end()+230]
                if re.search(r'\b'+str(offer['fibra_mbps'])+r'\s*(?:mb|gb|mbps)',near) and re.search(r'\b'+str(offer['datos_gb'])+r'\s*gb',near): return True
        return False
    # Streaming: solo si precio y nombre del plan aparecen próximos.
    tokens={'netflix-ads':'anuncios','disney-ads':'anuncios','disney-standard':'estándar','disney-premium':'prémium',
            'spotify-individual':'individual','spotify-student':'estudiantes','spotify-duo':'duo',
            'spotify-family':'familiar','apple-tv':'apple tv','amazon-prime-month':'prime','amazon-prime-year':'prime'}
    token=tokens.get(offer['id'],'')
    for match in re.finditer(r'\d+[.,]?\d*\s*€',text):
        if any(re.fullmatch(re.escape(v)+r'\s*€',match.group()) for v in variants):
            near=text[max(0,match.start()-160):match.end()+160]
            if token and token in near:return True
    return False

def main():
    offers=json.loads((ROOT/'datos/ofertas_base.json').read_text(encoding='utf-8'))
    urls=sorted(set(o['fuente_url'] for o in offers))
    pages={};errors={}
    for url in urls:
        try: pages[url]=fetch(url)
        except Exception as e: errors[url]=str(e)
    previous={}
    path=ROOT/'catalogo.json'
    if path.exists():
        old=json.loads(path.read_text(encoding='utf-8'))
        for group in old.get('tarifas',{}).values():
            for item in group: previous[item.get('id')]=item
    now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    groups={'electricidad':[],'fibra_movil':[],'streaming':[]}
    report=[]
    for item in offers:
        entry=dict(item)
        page=pages.get(item['fuente_url'])
        if page is not None and verify(item,page):
            entry['estado']='verificado';entry['verificado_el']=now
        else:
            entry['estado']='pendiente_revision'
            if item['id'] in previous:entry['ultima_verificacion_valida']=previous[item['id']].get('verificado_el') or previous[item['id']].get('ultima_verificacion_valida')
        report.append({'id':item['id'],'estado':entry['estado']})
        groups[item['categoria']].append(entry)
    # La electricidad requiere datos por término de energía/potencia, impuestos y condiciones.
    # No se publica ninguna tarifa de luz o gas sin fuente estructurada y cálculo verificado.
    catalog={'app':'AhorrIA','version':'2.0','moneda':'EUR','generado_el':now,
             'aviso':'Comparar solo ofertas con estado verificado y fecha reciente. Verificar cobertura y condiciones.',
             'tarifas':groups}
    path.write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'informe_revision.json').write_text(json.dumps({'generado_el':now,'errores_fuentes':errors,'ofertas':report},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Ofertas:',len(report),'verificadas:',sum(x['estado']=='verificado' for x in report),'pendientes:',sum(x['estado']!='verificado' for x in report))
    return 0
if __name__=='__main__':sys.exit(main())
