# AhorrIA: fase 2, automatizacion segura

**No reemplaces `catalogo.json`**, que ya funciona en GitHub Pages.

## Subir desde el navegador

En el repositorio `oliete27-glitch/AhorrIA-tarifas`, usa **Add file > Create new file** y crea estos tres archivos con las rutas exactas:

1. `scripts/actualizar.py`
2. `.github/workflows/actualizacion-diaria.yml`
3. `fuentes/ofertas_verificadas.json`

Puedes copiar el contenido de cada archivo del ZIP. Haz **Commit changes** en cada uno. Alternativamente, usa **Add file > Upload files**, arrastrando las carpetas `scripts`, `.github` y `fuentes` completas si el navegador lo permite. No subas INSTRUCCIONES.md si no lo deseas.

Después: **Actions > AhorrIA - revision diaria > Run workflow**. La ejecución debería terminar verde y mostrar «No hay ofertas verificadas; catalogo intacto». Si GitHub solicita habilitar Actions, actívalo. Si falla al publicar por permisos, revisa **Settings > Actions > General > Workflow permissions > Read and write permissions** (solo si hace falta).

## Qué hace y qué NO hace

- Se ejecuta cada día a las 05:30 UTC, equivalente a 06:30 en invierno y 07:30 en verano en Zaragoza.
- Valida ofertas con precio, proveedor, enlace HTTPS, fecha de verificación y caducidad.
- Publica cambios en `catalogo.json` y deja GitHub Pages actualizarse.
- Si no hay datos verificados, no altera el catálogo ni inventa precios.
- **Todavía no consulta automáticamente webs de DIGI, O2, Jazztel, Netflix, Disney+, HBO Max o Spotify**. Los conectores se deben desarrollar y probar por proveedor, verificando condiciones de uso, precios, impuestos, promociones y disponibilidad.
- El esquema de ofertas definitivo debe adaptarse al lector JSON de la app Android antes de poblar el catálogo; este paquete solo prepara la infraestructura.

## Ejemplo de oferta para cuando se haya verificado realmente

No copies el siguiente ejemplo al JSON de producción: los importes y fechas son ficticios.

```json
[
  {
    "id": "ejemplo-no-publicar",
    "categoria": "fibra_movil",
    "proveedor": "Jazztel",
    "nombre": "Ejemplo ficticio",
    "precio_mensual_eur": 25.0,
    "fuente_url": "https://www.jazztel.com/",
    "verificado_el": "2026-12-14",
    "vigente_hasta": "2026-12-15"
  }
]
```
