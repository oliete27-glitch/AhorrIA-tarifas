"""AhorrIA: monitor de precios. No cambia el workflow V3.
Una coincidencia solo valida un precio de referencia, no descubre precios nuevos.
"""
import json
import re
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]

class Texto(HTMLParser):
    def __init__(self):
        super().__init__(); self.partes=[]; self.ocultar=0
    def handle_starttag(self, tag, attrs):
        if tag in ('script','style'): self.ocultar += 1
    def handle_endtag(self, tag):
        if tag in ('script','style') and self.ocultar: self.ocultar -= 1
    def handle_data(self, data):
        if not self.ocultar: self.partes.append(data)

def obtener(url):
    req=urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0 (compatible; AhorrIA/2.1)'})
    with urllib.request.urlopen(req, timeout=25) as response:
        if response.status != 200: raise ValueError(f'HTTP {response.status}')
        html=response.read(2000000).decode('utf-8','replace')
    p=Texto(); p.feed(html)
    return re.sub(r'\s+',' ',' '.join(p.partes)).casefold()

def precios(texto, importe):
    """Posiciones de importes con EUR o euro; no confundir 4,99 con 14,99."""
    v=f'{importe:.2f}'
    numero=r'(?<![\d.,])'+re.escape(v).replace(r'\.',r'[.,]')+r'(?![\d.,])'
    if v.endswith('.00'):
        numero=r'(?<![\d.,])'+re.escape(v[:-3])+r'(?:[.,]00)?(?![\d.,])'
    return [m.start() for m in re.finditer(numero+r'\s*(?:€|eur\b|euros?\b)', texto, re.I)]

def verificado(item, texto):
    valor=item.get('precio_mensual_eur',item.get('precio_anual_eur'))
    if valor is None:return False
    posiciones=precios(texto,float(valor))
    if item['categoria']=='fibra_movil':
        velocidad=int(item['fibra_mbps'])
        velocidad_pat=(rf'\b{velocidad}\s*(?:mb|mbps)\b' if velocidad<1000
                        else r'\b(?:1\s*gb|1000\s*mb|1\s*gbps)\b')
        datos=int(item['datos_gb'])
        # Para dos lineas con 10+40 GB no basta detectar 50 GB de otro plan.
        datos_pat=r'\b10\s*gb\b.{0,70}\b40\s*gb\b' if item['id']=='o2-600-10-40' else rf'\b{datos}\s*gb\b'
        for pos in posiciones:
            tramo=texto[max(0,pos-260):pos+260]
            if re.search(velocidad_pat,tramo) and re.search(datos_pat,tramo):return True
        return False
    token={
      'netflix-ads':'anuncios','disney-ads':'anuncios','disney-standard':'estándar',
      'disney-premium':'prémium','spotify-individual':'individual',
      'spotify-student':'estudiantes','spotify-duo':'duo','spotify-family':'familiar',
      'apple-tv':'apple tv','amazon-prime-month':'prime','amazon-prime-year':'prime'
    }.get(item['id'])
    return bool(token and any(token in texto[max(0,p-180):p+180] for p in posiciones))

def main():
    base=json.loads((ROOT/'datos/ofertas_base.json').read_text(encoding='utf-8'))
    if not isinstance(base,list):raise ValueError('ofertas_base debe ser una lista')
    paginas={};errores={};normalizados=[]
    for item in base:
        item=dict(item)
        url=item['fuente_url'].strip()
        if url.startswith('['):url=url[1:]
        if urlparse(url).scheme!='https':raise ValueError('URL no HTTPS: '+url)
        item['fuente_url']=url
        normalizados.append(item)
    for url in sorted({x['fuente_url'] for x in normalizados}):
        try: paginas[url]=obtener(url)
        except Exception as exc:errores[url]=str(exc)
    ruta=ROOT/'catalogo.json'; anteriores={}
    if ruta.exists():
        viejo=json.loads(ruta.read_text(encoding='utf-8'))
        for grupo in viejo.get('tarifas',{}).values():
            if isinstance(grupo,list):
                for item in grupo:
                    if isinstance(item,dict):anteriores[item.get('id')]=item
    ahora=datetime.now(timezone.utc).isoformat(timespec='seconds')
    grupos={'electricidad':[],'fibra_movil':[],'streaming':[]};reporte=[]
    for item in normalizados:
        entry=dict(item);texto=paginas.get(item['fuente_url'])
        if texto is not None and verificado(item,texto):
            entry.update(estado='verificado',verificado_el=ahora)
        else:
            entry['estado']='pendiente_revision'
            previo=anteriores.get(item['id'],{})
            entry['ultima_verificacion_valida']=previo.get('verificado_el') or previo.get('ultima_verificacion_valida')
        grupos[item['categoria']].append(entry)
        reporte.append({'id':item['id'],'estado':entry['estado']})
    catalogo={'app':'AhorrIA','version':'2.1','moneda':'EUR','generado_el':ahora,
      'aviso':'Mostrar como actuales solo ofertas verificadas recientemente. Confirmar cobertura, condiciones y promociones.',
      'tarifas':grupos}
    ruta.write_text(json.dumps(catalogo,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (ROOT/'informe_revision.json').write_text(json.dumps({'generado_el':ahora,'errores_fuentes':errores,'ofertas':reporte},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    ok=sum(x['estado']=='verificado' for x in reporte)
    print(f'Ofertas: {len(reporte)} verificadas: {ok} pendientes: {len(reporte)-ok}')

if __name__=='__main__':main()
