# 🪚 MueblesIA

**Diseña, calcula y fabrica muebles de tableros (melamina) desde tu PC, sin suscripciones.**
Aplicación local en español para Windows 11 (unidades en mm): genera el mueble por medidas, lo edita en 3D, optimiza los cortes aprovechando retazos, calcula materiales y herrajes, y entrega planos de armado con las distancias de cada tornillo, tarugo y bisagra. Se consulta también desde el celular por la red local.

> *English summary:* MueblesIA is a local, offline-first (Spanish-language) web app to design panel furniture, nest cuts using offcuts first, compute hardware and generate assembly drawings with drilling positions. Python + FastAPI + SQLite + a dependency-free WebGL viewer. Optional local AI via Ollama.

---

## ✨ Qué hace

| Área | Funciones |
|---|---|
| **Diseño** | Asistente rápido (módulos, repisas, puertas, cajones) y **distribución por columnas** (`x2: puerta 418, cajon 178`). Varios muebles y copias por proyecto. |
| **3D** | Visor WebGL propio (sin librerías ni internet): girar, **desplazar libremente**, acercar, selección múltiple, mover piezas con deslizadores/flechas, cortes de sección, rayos X, **medidas en pantalla**. |
| **Grupos** | Un cajón o puerta es un grupo que se mueve completo; agrupado automático o manual. |
| **Puertas** | Puerta **a medida de un vano** (sobrepuesta/embutida) con lado de bisagras y sentido de apertura; guía de taladros de cazoleta. |
| **Corte** | Usa primero **retazos**, luego planchas nuevas; prueba varias estrategias y deja el sobrante agrupado. Secuencia de cortes paso a paso. |
| **Materiales** | Superficie neta, planchas a comprar, tapacanto, cola, herrajes, costo estimado. Inventario de planchas/retazos y catálogo de herrajes propios. |
| **Armado** | Detecta uniones por contacto y compara métodos (Confirmat, Minifix, tarugos, tornillo oculto, perno de anclaje, tornillo directo) con unidades necesarias por cada uno. |
| **Planos** | Vista **explotada** (piezas separadas en el aire, con las tapadas difuminadas), mueble armado, orden de armado, vistas acotadas y **plano de perforado por pieza**. Imprimible / PDF. |
| **Revisión** | Detección de choques y piezas flotantes, avisos de repisas largas, vuelcos, material sin asignar. |
| **IA (opcional)** | Con [Ollama](https://ollama.com) local: interpreta tu descripción y comenta el diseño. La IA **no calcula**: solo extrae datos y opina sobre números ya calculados por el programa. |

## 🚀 Inicio rápido (Windows 11)

1. Instala **Python 3.11 o superior** desde [python.org](https://www.python.org/downloads/) y marca *Add python.exe to PATH*.
2. Descarga o clona este repositorio.
3. Haz doble clic en **`INICIAR.bat`**.
   La primera vez crea el entorno e instala dependencias (requiere internet). Luego abre el navegador en `http://localhost:8000`.

Instalación manual:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Desde el celular (misma red WiFi)

1. En el PC ejecuta `ipconfig` y anota la dirección **IPv4**.
2. En el celular abre `http://IP-DEL-PC:8000`.
3. Si Windows pregunta por el Firewall, permite redes privadas.

> ⚠️ **No hay autenticación.** Úsalo solo en tu red local; no lo expongas a internet.

## 🧭 Flujo de trabajo

`1 Proyectos → 2 Diseño → 3 Material → 4 Armado → 5 Resultados → 6 Planos`

Todo se guarda solo y puedes avanzar y retroceder sin perder datos. Consulta el **[manual de uso](docs/MANUAL.md)**.

## 📚 Documentación

- [Manual de uso](docs/MANUAL.md) – instructivo paso a paso, controles del 3D, sintaxis de columnas, solución de problemas.
- [Arquitectura y funciones](docs/ARQUITECTURA.md) – módulos, funciones y decisiones de diseño.
- [API HTTP](docs/API.md) – endpoints REST.
- [Cambios](CHANGELOG.md) · [Cómo contribuir](CONTRIBUTING.md) · [Publicar en GitHub](docs/PUBLICAR_EN_GITHUB.md)

## 🧪 Pruebas

```bash
pip install -r requirements.txt
pytest -q
```

## ⚠️ Alcance y límites

- Es una **herramienta de planificación**, no un cálculo estructural. Los avisos (luz de repisas, vuelco) son reglas generales editables.
- Los valores de herrajes (Ø cazoleta, K, distancias de bisagra, penetración de tornillos, separaciones) son **puntos de partida editables**. Contrástalos con la ficha de tu fabricante y prueba en un retazo antes de perforar.
- El 3D usa cajas alineadas a los ejes (piezas rectangulares). No hay piezas curvas ni inclinadas.
- Los herrajes con perforaciones propias (Minifix, perno de anclaje, correderas) se marcan en posición; los detalles finos los define su ficha.
- El visor 3D requiere un navegador con WebGL.

## 🗂 Estructura

```
app/            backend FastAPI, lógica y frontend estático
  core/         motor de cálculo (geometría, corte, herrajes, planos, IA…)
  static/       index.html (interfaz) + planos.js (medidas 3D y planos)
tests/          pruebas automáticas (pytest)
data/           base SQLite local (se crea sola; no se versiona)
docs/           documentación
INICIAR.bat     arranque con un clic en Windows
```

## 🙏 Créditos

Idea general de optimización de cortes inspirada en Panelizer (licencia MIT); la implementación de este proyecto es propia.

## 📄 Licencia

[MIT](LICENSE).
