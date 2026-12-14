#!/usr/bin/env python3
"""Publica ofertas revisadas, nunca inventa ni renueva fechas de verificacion."""
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CAT = ROOT / 'catalogo.json'
INPUT = ROOT / 'fuentes' / 'ofertas_verificadas.json'
CATEGORIES = {'electricidad', 'fibra_movil', 'streaming'}
PROVIDERS = {'DIGI', 'O2', 'Jazztel', 'Netflix', 'Disney+', 'HBO Max', 'Spotify'}

def main():
    if not CAT.exists():
        raise SystemExit('Falta catalogo.json en la raiz del repositorio')
    catalog = json.loads(CAT.read_text(encoding='utf-8'))
    assert catalog.get('app') == 'AhorrIA', 'Catalogo de otra aplicacion'
    assert isinstance(catalog.get('tarifas'), dict), 'Falta tarifas'
    if not INPUT.exists():
        print('Sin fuentes verificadas. Catalogo sin cambios.')
        return
    records = json.loads(INPUT.read_text(encoding='utf-8'))
    assert isinstance(records, list), 'Las ofertas deben ser una lista'
    today = date.today()
    active = {key: [] for key in CATEGORIES}
    for i, item in enumerate(records):
        try:
            cat = item['categoria']
            assert cat in CATEGORIES
            assert item['proveedor'] in PROVIDERS
            assert isinstance(item['nombre'], str) and item['nombre'].strip()
            assert isinstance(item['precio_mensual_eur'], (int, float)) and not isinstance(item['precio_mensual_eur'], bool)
            assert 0 <= item['precio_mensual_eur'] <= 10000
            assert urlparse(item['fuente_url']).scheme == 'https'
            checked = date.fromisoformat(item['verificado_el'])
            expiry = date.fromisoformat(item['vigente_hasta'])
            assert checked <= today and expiry >= checked
            assert isinstance(item['id'], str) and item['id']
        except (KeyError, ValueError, TypeError, AssertionError) as exc:
            raise SystemExit(f'Oferta {i} no valida: {exc}')
        if expiry >= today:
            active[cat].append(item)
    # No sustituir catalogos existentes por listas vacias si no hay ofertas revisadas.
    if not records:
        print('No hay ofertas verificadas; catalogo intacto.')
        return
    if all(not v for v in active.values()):
        print('Todas las ofertas han caducado; no se publican precios como actuales.')
    if catalog['tarifas'] == active:
        print('Sin cambios en tarifas.')
        return
    catalog['tarifas'] = active
    # No se modifica ultima_actualizacion: no implica verificacion en vivo.
    CAT.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Catalogo actualizado con ofertas revisadas; activas:', sum(map(len, active.values())))

if __name__ == '__main__':
    main()
