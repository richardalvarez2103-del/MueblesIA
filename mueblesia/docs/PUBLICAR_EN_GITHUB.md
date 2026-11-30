# Publicar en GitHub

## Texto para el repositorio

- **Nombre sugerido:** `mueblesia`
- **Descripción (About):** `Diseña y fabrica muebles de melamina en tu PC: 3D, optimizador de cortes con retazos, herrajes y planos de armado. Local, en español, sin suscripciones.`
- **Topics:** `carpinteria`, `woodworking`, `cabinet-design`, `cutlist`, `nesting`, `furniture`, `fastapi`, `python`, `webgl`, `spanish`
- **Licencia:** MIT (edita el nombre en `LICENSE`).

## Qué subir

Sube el código tal como lo tienes en tu carpeta `mueblesia` **más** los archivos de este paquete:

```
README.md  LICENSE  .gitignore  requirements.txt  CHANGELOG.md  CONTRIBUTING.md
docs/      .github/workflows/tests.yml
```

**No subas** la carpeta `data/` (tus proyectos) ni `.venv/`: el `.gitignore` ya los excluye.

## Pasos con Git (PowerShell)

```powershell
cd C:\Users\TU_USUARIO\Desktop\mueblesia
git init
git add .
git status          # revisa que NO aparezcan data/ ni .venv/
git commit -m "Primera versión de MueblesIA"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/mueblesia.git
git push -u origin main
```

Crea antes el repositorio vacío en github.com (sin README ni .gitignore, para no generar conflictos).

## Después de subir

1. Agrega capturas a `docs/img/` y enlázalas en el README (vista 3D, vista explotada, plano de perforado).
2. Crea una *Release* `v0.7` con un ZIP del proyecto para quien no use Git.
3. Verifica que la pestaña **Actions** muestre las pruebas en verde (el flujo `tests.yml` no se ha ejecutado aún en un repositorio real).
