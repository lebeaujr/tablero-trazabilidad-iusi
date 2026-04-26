# Metodologia breve

## Objetivo

El tablero busca hacer visible, de manera simple, cuanto recauda cada municipalidad por IUSI y cual seria la magnitud minima de inversion que deberia ser trazable publicamente bajo la regla legal del `70%`.

## Fuente utilizada

Se parte de una base municipal 2025 de IUSI con estas columnas principales:

- `cod_entidad`
- `municipalidad`
- `departamento`
- `region`
- `iusi_vigente_Q`
- `iusi_devengado_Q`
- `iusi_percibido_Q`
- `meses_con_datos`

## Variables derivadas

Para cada municipio se calculan:

- `obras_minimas_70_Q = iusi_percibido_Q * 0.70`
- `administracion_maxima_30_Q = iusi_percibido_Q * 0.30`
- `brecha_vigente_percibido_Q = iusi_vigente_Q - iusi_percibido_Q`
- `tasa_cobro_pct = iusi_percibido_Q / iusi_vigente_Q * 100`

## Alcance

El tablero sirve para mostrar:

- recaudo observado
- obligacion legal estimada
- brecha de trazabilidad publica

## Limites

El tablero no permite atribuir automaticamente proyectos u obras especificas al IUSI. Para una siguiente fase seria necesario cruzar:

- `Servicios GL` para recaudo
- `SICOIN GL / SIAF` para ejecucion de gasto
- `Portal de Gobiernos Locales` para publicacion
- `SNIP / SEGEPLAN` para proyectos de inversion

## Reproducibilidad

El archivo `scripts/build_traceability_dashboard.py` regenera:

- `data/iusi_traceability_2025.json`
- `index.html`

a partir de la base fuente local del proyecto.
