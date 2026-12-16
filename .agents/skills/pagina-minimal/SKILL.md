---
name: pagina-minimal
description: >-
  Crear la página web de una empresa o rubro como sitio estático minimalista y
  ligero: fondo blanco, header y footer (contacto + navegación), imágenes con su
  descripción al lado. Por defecto HTML+CSS sin JavaScript, pero permite
  animaciones y 3D cuando el usuario los pida (CSS/SVG, y WASM/Rust para lo
  pesado). Activar cuando el usuario pida "hazme la página", "landing", "sitio
  web", "página web", "web para [empresa/rubro]", o quiera pasar la información
  de una empresa para generar su web. Dos entregables en orden: un reporte para
  aprobar, y luego el sitio.
---

# Página web minimalista (HTML + CSS, sin bloat)

Convierte la información de una empresa/rubro en una web estática minimalista,
blanca y liviana. La regla no es "sin herramientas", es **sin bloat**: el default
es HTML+CSS plano, y cuando el usuario pide animaciones o 3D se agregan con la
opción más liviana para el caso.

> **Nunca des por hecho las herramientas.** Antes de usar una herramienta
> específica (compilador, engine, librería, formato, comandos, `wgpu` vs `glow`,
> etc.) pregunta o confirma con el usuario. El único default tácito es HTML+CSS
> plano; cualquier otra herramienta se **propone con su porqué y se espera el OK**
> antes de usarla.

## Principios (default)

- **HTML5 semántico** (`header`, `nav`, `main`, `section`, `footer`, `figure`,
  `figcaption`) + **un solo CSS** (o inline si cabe en ~4 KB).
- **Fondo blanco, mucho aire.** Tipografía de sistema (`system-ui,
  -apple-system, "Segoe UI", Roboto, sans-serif`). Sin fuentes externas salvo
  que el usuario las pida y se sirvan en local.
- **Header** (nombre/logo + nav) y **footer** (contacto + nav + redes) en todas
  las páginas.
- **Imagen + descripción al lado**, en bloque. Sin carruseles/sliders/lightbox
  a menos que el usuario los pida (y en ese caso ver "Animaciones y 3D").
- **Optimizado de verdad:** imágenes comprimidas (WebP/AVIF si se puede, si no
  JPG/PNG), `loading="lazy"`, `decoding="async"`, `width`/`height` explícitos
  (evita CLS), `alt` descriptivo. CSS mínimo, sin reglas muertas.
- **Sin JavaScript por defecto.** No es dogma: es la base. Lo que necesite
  interactividad/animación se resuelve con la herramienta más liviana (abajo),
  nunca con un framework.

## Animaciones y 3D (solo si el usuario los pide)

Cuando pidan "animaciones bacanes", 3D, WebGL o interactividad, presenta esta
escalera — de menor a mayor peso — como opciones, recomienda la primera que
alcance y espera confirmación. No elijas ni instales nada en automático:

1. **CSS puro** — transitions, keyframes, `@media (prefers-reduced-motion)`,
   scroll-driven animations (`animation-timeline: scroll()`) si el soporte lo
   permite. Cero JS. Cubre fades, reveals, parallax suave, hover.
2. **SVG + CSS/SMIL** — animación de trazos, logos, morphing ligero.
3. **WebGL/WebGPU vía WASM (Rust)** — para 3D real o render pesado. Compilar
   con `wasm32-unknown-unknown` + `wgpu`/`glow`/`macroquad`, servir el `.wasm`
   en local y cargarlo con un loader mínimo (~10 líneas de JS de glue para
   `WebAssembly.instantiate`; es el único JS inevitable para correr WASM y no
   es un framework). Mantener el `.wasm` pequeño, cargarlo `lazy` y dar fallback
   estático (imagen/video) si no carga.
4. **JS vanilla mínimo** — solo si lo anterior no alcanza y el usuario lo
   acepta. Sin React/Vue/Next/Tailwind/bundlers: un `<script>` chico y plano.

Reglas de la escalera:

- Siempre preguntar **qué efecto quiere** (fade/parallax/3D interactivo/escena
  fija) antes de elegir herramienta, y **confirmar la herramienta** antes de
  usarla (p. ej. "¿te parece CSS puro, o querés WASM-Rust para 3D real?").
- Medir el peso antes/después (`du`, tamaño del `.wasm`) y reportarlo.
- Respetar `prefers-reduced-motion` siempre.
- Si el resultado necesita servidor (módulos ES o WASM por CORS), avisar que hay
  que servirlo y dar el comando (`python3 -m http.server`).
- Nunca meter una librería/engine "por si acaso": solo la pieza que hace falta.

## Paso 0 — Intake

Reúne antes de escribir nada. Si falta algo, pregunta; no inventes datos de
contacto, imágenes ni textos.

| Dato | Por qué |
|---|---|
| Nombre de la empresa / marca | encabezado, title, footer |
| Rubro y qué hace (1-2 frases) | resumen y hero |
| Servicios o proyectos (lista + 1-2 líneas c/u) | secciones y descripciones |
| Imágenes (carpeta, formato, cuántas, y descripción de cada una) | bloques imagen+texto |
| Contacto (email, teléfono, ubicación, redes, links) | footer |
| Navegación deseada (secciones) | header |
| Idioma y tono | textos |
| Animaciones/3D deseados (si los hay) | escalera de arriba |

## Paso 1 — Referencias reales PRIMERO (verificadas)

Antes de proponer estructura, textos o herramientas, entrega **solo las
referencias** para que el usuario se inspire y elija estilo. Este paso es
obligatorio y va primero, siempre.

- **4 por categoría**:
  - Estudios/empresas reales del rubro (internacional).
  - Referentes latinoamericanos / locales.
  - Servicio "adicional a futuro" que **no** está incluido (marcado NO
    INCLUIDO; en arquitectura suele ser "visualización 3D").
- Por cada una: **nombre — URL — qué tomar de ella (una línea)**. Sin prosa.
- **Verificar que la URL existe antes de mostrarla**:
  ```bash
  curl -sS -o /dev/null -w '%{http_code}\n' -m 10 <URL>
  ```
  Mostrar solo las que respondan 2xx/3xx. Si una no responde, se descarta y se
  busca otra; si no se puede verificar (sin red), se dice explícitamente:
  "no pude verificar estas URLs".
- **Nunca inventar** nombres de estudios, proyectos ni URLs. Si no se conoce un
  referente real del rubro, se dice y se pregunta al usuario por referencias
  que ya tenga en vez de rellenar con invenciones.
- Cerrar con una pregunta corta: "¿alguna te gusta como norte, o mezclamos?".
  Esperar respuesta antes de pasar al reporte.

## Paso 2 — Reporte (aprobación obligatoria)

Con las referencias ya elegidas, entrega el reporte y **espera aprobación
explícita**. No construyas sin ese OK.

1. **Resumen** — 2-3 líneas: qué es, a quién va, qué comunica.
2. **Norte visual** — referencias aprobadas del Paso 1 y qué se toma de cada
   una (2-3 líneas, sin repetir la lista entera).
3. **Estructura de la página** — header, secciones (hero, proyectos, servicios,
   contacto…), footer, y qué va en cada una.
4. **Técnica y peso esperado** — archivos, tamaño aproximado, formato de
   imágenes, y si hay animación/3D: qué herramienta de la escalera se propone
   usar y por qué (queda pendiente de tu OK, como el resto del reporte).
5. **Pendientes** — lo que falta del usuario (imágenes finales, textos, dominio,
   etc.) para no bloquear después.

## Paso 3 — Construir

1. Crea un directorio para el sitio (p. ej. `~/<proyecto>/` o donde indique el
   usuario).
2. Escribe `index.html` + `styles.css` (o un único `index.html` si el CSS cabe
   en ~4 KB). Base HTML+CSS; agrega animación/3D solo si se aprobó en el
   reporte, con la herramienta de la escalera elegida.
3. Imágenes: usa las que el usuario dé; si no hay, usa placeholders SVG locales
   y déjalo claro en Pendientes. No descargues imágenes de internet sin permiso.
4. Si hay WASM/Rust: compila, pon el `.wasm` en el sitio y escribe el loader
   mínimo. Documenta cómo se recompila (una línea de README o comentario).
5. Contacto: `mailto:` o texto plano. Un formulario funcional requiere backend;
   se marca fase futura salvo que se pida y se acuerde el backend.

Plantilla base (HTML+CSS puro; punto de partida, adáptala):

```html
<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="...">
  <title>Nombre — rubro</title>
  <style>
    :root { --fg:#111; --muted:#666; --line:#e5e5e5; --pad:clamp(1rem,4vw,3rem); }
    * { box-sizing: border-box; margin: 0; }
    body { font: 16px/1.6 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
           color: var(--fg); background: #fff; max-width: 1080px; margin: 0 auto;
           padding: var(--pad); }
    a { color: inherit; text-decoration-thickness: 1px; }
    header, footer { display: flex; justify-content: space-between; gap: 1rem;
                     flex-wrap: wrap; padding: 1.5rem 0;
                     border-bottom: 1px solid var(--line); }
    footer { border-top: 1px solid var(--line); border-bottom: 0; margin-top: 4rem; }
    nav { display: flex; gap: 1.5rem; }
    h1 { font-size: clamp(2rem, 6vw, 4rem); line-height: 1.05; letter-spacing: -0.02em; }
    .obra { display: grid; grid-template-columns: 1fr 1fr; gap: 2rem; align-items: center;
            padding: 3rem 0; border-bottom: 1px solid var(--line); }
    .obra img { width: 100%; height: auto; display: block; background: #f4f4f4; }
    .obra h2 { font-size: 1.25rem; margin-bottom: .5rem; }
    .muted { color: var(--muted); }
    @media (max-width: 700px) { .obra { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <header>
    <strong>Nombre</strong>
    <nav><a href="#proyectos">Proyectos</a><a href="#servicios">Servicios</a><a href="#contacto">Contacto</a></nav>
  </header>
  <main>
    <section style="padding:5rem 0">
      <h1>Título corto y directo.</h1>
      <p class="muted">Una frase sobre qué hace la empresa.</p>
    </section>
    <section id="proyectos">
      <article class="obra">
        <figure><img src="img/01.webp" alt="Descripción de la imagen" width="1200" height="800" loading="lazy" decoding="async"></figure>
        <div><h2>Proyecto 01</h2><p>Descripción corta y puntual al lado de la imagen.</p></div>
      </article>
      <!-- repetir por cada imagen/proyecto -->
    </section>
    <section id="contacto" style="padding:4rem 0">
      <h2>Contacto</h2>
      <p>email@ejemplo.com · +51 999 999 999 · Ciudad</p>
      <p class="muted">Visualización 3D: fase futura, no incluida en esta entrega.</p>
    </section>
  </main>
  <footer>
    <span>© 2025 Nombre</span>
    <nav><a href="#proyectos">Proyectos</a><a href="#contacto">Contacto</a></nav>
  </footer>
</body>
</html>
```

## Paso 4 — Verificar antes de entregar

- Default (sin animación): `grep -rniE '<script|\.js|onclick|onload' .` debe
  dar vacío. Si se aprobó animación/3D con WASM o JS vanilla, debe dar solo el
  glue/script mínimo acordado, nada más.
- Tamaños: `du -sh .`, peso por archivo y del `.wasm`; avisa si algo pesa de más.
- Validar lo básico: tags cerrados, un solo `<h1>`, `alt` en todas las imágenes.
- Si hace falta servidor (WASM/módulos ES), probar con
  `python3 -m http.server` y capturar; si no hay navegador, decir que falta
  revisión visual.
- Entrega: rutas + cómo abrirlo (`firefox index.html` o el comando de servidor)
  + los pendientes que siguen.

## Errores típicos

| Síntoma | Qué hacer |
|---|---|
| Piden slider/lightbox | Ofrecer CSS puro o grid; si insisten, JS vanilla mínimo, nunca una librería |
| Piden 3D pesado | Rust→WASM con `wgpu`/`glow`, `.wasm` en local, loader mínimo; medir peso |
| Creen que WASM no necesita JS | Aclarar: el `.wasm` necesita ~10 líneas de glue JS para instanciarse; eso es lo único permitido y no es bloat |
| Imágenes enormes (fotos de 8 MB) | Comprimir/convertir a WebP con `cwebp`/ImageMagick; reportar peso antes/después |
| No dan imágenes | Placeholders SVG locales + listar en Pendientes; no descargar de la web |
| Piden formulario de contacto funcional | Requiere backend: usar `mailto:` y marcar el resto a futuro |
| Fuente externa (Google Fonts) | Por defecto NO. Si insisten, descargarla y servirla en local |
| Ignoran `prefers-reduced-motion` | Respetarlo siempre |
| No se conoce un referente real del rubro | Decirlo y pedir refs al usuario; nunca rellenar con URLs inventadas |
| URL de referencia caída o 404 | Descartarla y buscar otra; mostrar solo las verificadas 2xx/3xx |
