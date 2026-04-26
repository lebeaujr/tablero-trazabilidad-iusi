# Tablero Nacional de Trazabilidad del IUSI

Este repositorio contiene una version publicable del prototipo de tablero nacional de trazabilidad del IUSI para Guatemala.

## Contenido

- `index.html`
  - Dashboard publico listo para GitHub Pages.
- `data/iusi_traceability_2025.json`
  - Base consolidada municipal 2025 usada por el tablero.
- `scripts/build_traceability_dashboard.py`
  - Script para regenerar el tablero y el JSON a partir de la base fuente.
- `nota_corta_transparencia_uso_iusi.md`
  - Nota breve sobre transparencia y trazabilidad del uso del IUSI.
- `metodologia.md`
  - Explicacion corta de fuentes, calculos y limites.
- `publicar_en_github_pages.md`
  - Pasos concretos para dejarlo publico con GitHub Pages.

## Que muestra hoy

El tablero permite ver:

- IUSI percibido por municipio en 2025
- monto minimo legal estimado para obras y servicios basicos (`70%`)
- monto maximo estimado para administracion (`30%`)
- brecha entre `vigente` y `percibido`
- concentracion regional y municipal de la recaudacion

## Que no muestra aun

El tablero no demuestra todavia, municipio por municipio, que obras concretas fueron financiadas con recursos del IUSI. Para eso haria falta una segunda fase de integracion con sistemas de gasto y proyectos.

## Fuente base

La version actual usa como insumo principal:

- `Datos Kevin/data/raw/sat/iusi_minfin_municipal_2025.csv`

## Recomendacion de publicacion

La forma mas simple de volver publico este tablero es:

1. crear un repositorio nuevo en GitHub;
2. subir esta carpeta completa;
3. activar `GitHub Pages` desde la rama principal;
4. publicar desde la raiz del repositorio.

Si el repositorio se llama, por ejemplo, `tablero-iusi`, la URL suele quedar parecida a:

- `https://TUUSUARIO.github.io/tablero-iusi/`
