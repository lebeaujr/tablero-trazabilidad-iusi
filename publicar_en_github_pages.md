# Como publicarlo en GitHub Pages

## Opcion simple desde la web

1. Entra a [GitHub](https://github.com) y crea un repositorio nuevo.
2. Ponle un nombre claro, por ejemplo:
   - `tablero-iusi-guatemala`
3. Sube el contenido completo de esta carpeta al repositorio.
4. En GitHub, abre:
   - `Settings`
   - `Pages`
5. En `Build and deployment`, elige:
   - `Deploy from a branch`
6. Selecciona:
   - rama: `main`
   - carpeta: `/ (root)`
7. Guarda.
8. Espera unos minutos y GitHub te dara una URL publica.

## Opcion con Git local

```bash
git init
git add .
git commit -m "Publica tablero de trazabilidad del IUSI"
git branch -M main
git remote add origin https://github.com/TUUSUARIO/tablero-iusi-guatemala.git
git push -u origin main
```

Despues activa `Pages` en la configuracion del repositorio.

## Recomendaciones

- deja `index.html` en la raiz para que GitHub Pages lo publique directo
- conserva `.nojekyll` para evitar conflictos de compilacion
- documenta claramente:
  - fuente de datos
  - fecha de corte
  - metodologia
  - limites del tablero

## Actualizacion futura

Cuando tengas una nueva base:

1. actualiza el CSV fuente en tu proyecto local;
2. corre `scripts/build_traceability_dashboard.py`;
3. copia los nuevos archivos a esta carpeta;
4. vuelve a subir cambios a GitHub.
