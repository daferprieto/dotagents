---
name: flight-search
description: Buscar, comparar y verificar precios de vuelos con cache y fuentes cruzadas. Usala siempre que el usuario pregunte por precios de vuelos, "cuánto sale volar", pasajes, tarifas, qué aerolínea conviene, si un viaje "sale a cuenta", vuelos con maleta, o cualquier planificación de viaje con fechas y rutas — incluso si no dice la palabra "vuelo", y aunque ya haya hablado de un viaje antes en la conversación.
---

# Flight Search

Objetivo: dar precios **reales, verificados y baratos** gastando la menor cantidad
posible de consultas. La fuente gratuita (Google Flights) bloquea por IP cuando se
la golpea seguido, así que la disciplina de consultas es parte del trabajo, no un
detalle.

Cinco reglas que ordenan todo lo demás:

1. **Preguntar antes de buscar.** Nunca asumir origen, destino, tipo de viaje,
   fechas, pasajeros ni equipaje. Un supuesto equivocado cuesta una búsqueda
   entera (y una respuesta inútil).
2. **Cache antes que red.** Si el dato ya está, se usa y se dice que viene de cache.
3. **Date-grid antes que fecha-por-fecha.** Un rango entero se cotiza en 1 request.
4. **Poco y relevante en la salida.** 3 fechas, no 20. El resto se resume.
5. **Distinguir dato de estimación.** Un precio scrapeado y un cálculo propio no
   se mezclan sin etiqueta.

---

## Paso 0 — Intake (obligatorio, siempre)

Antes de cualquier consulta, reúne estos siete datos. Usa la herramienta de
preguntas para los que falten; no los deduzcas del historial sin confirmarlos si
la búsqueda es nueva.

| Dato | Por qué |
|---|---|
| Origen y destino (ciudad o IATA) | define la ruta |
| Solo ida / ida y vuelta | cambia el precio y el motor |
| Fechas exactas **o** rango | define el barrido |
| Pasajeros (adultos, menores) | multiplica todo |
| Equipaje facturado | LATAM cobra aparte; cambia la comparación |
| Moneda / punto de venta | el mismo vuelo cambia de precio según país |
| Flexibilidad | si no hay fechas fijas, se busca el mínimo del rango |

Reglas del intake:

- Si el usuario da un rango mayor a **21 días**, no lo aceptes en silencio:
  propón sub-rangos (p. ej. "¿la primera quincena o todo el mes?") y explica que
  rangos grandes son más lentos y menos precisos. El script rechaza rangos
  grandes por diseño; si insiste, se corre en tramos.
- Si dice "lo más barato" sin fechas, ofrece buscar dentro de una ventana
  acotada que él elija (p. ej. próximos 60 días) en vez de un año.
- Si ya dio los datos en un mensaje anterior de la misma búsqueda, úsalos y
  repítelos en una línea de confirmación al inicio de la respuesta.
- Preguntar es más barato que equivocarse. Nunca inventes una fecha "típica".

---

## Paso 1 — Revisar el cache

```bash
cd ~/.agents/skills/flight-search && ./.venv/bin/python scripts/flightcache.py cache
```

La salida lista qué rutas, rangos y configuraciones de equipaje ya están
guardadas. Si la consulta cae dentro de lo ya cacheado, respóndele directo —sin
tocar la red— y menciona que el precio viene de una consulta previa con su hora.
Si el usuario necesita frescura, borra solo lo viejo:

```bash
./.venv/bin/python scripts/flightcache.py purge --older-than 0
```

## Paso 2 — Barrido del rango (1 request)

```bash
./.venv/bin/python scripts/flightcache.py sweep SCL CUZ 2027-01-01 2027-01-07
./.venv/bin/python scripts/flightcache.py sweep SCL CUZ 2027-01-01 2027-01-07 --bags 1 --json
```

Ya devuelve el resumen compacto: las 3 fechas más baratas, la peor y el rango del
resto. **No imprimas la tabla completa** aunque la tengas; si el usuario la pide
explícitamente, guárdala a CSV y entrégale la ruta.

`--stops NON_STOP` es el default. Usa `ONE` o `ANY` solo si el usuario acepta
escalas (y dilo: una escala puede ser la diferencia entre 170k y 90k).

## Paso 3 — Detalle de los finalistas

Solo para 2-3 fechas, nunca para todo el rango:

```bash
./.venv/bin/python scripts/flightcache.py detail SCL CUZ 2027-01-06
```

Devuelve vuelo, aerolínea, horario y duración. Aquí aparecen cosas que el precio
solo no muestra: madrugadas, llegadas después de medianoche, 14 h de viaje.

## Paso 4 — Delegación a subagentes

Delegar sirve para **multiplicar fuentes**, no para multiplicar consultas a la
misma fuente. La cuota es por IP: cinco subagentes contra Google se bloquean
cinco veces más rápido, no cinco veces más lento.

| Subagente | Fuente / método | Entrada | Devuelve |
|---|---|---|---|
| `sweep-grid` | Google Flights date-grid (`sweep`) | ruta + rango ≤21 días | JSON `{fecha, precio, moneda}` |
| `verify-detail` | Google Flights detalle (`detail`) | ruta + 1 fecha | JSON vuelos con horarios |
| `source-b` | Fuente independiente: Trip.com, Kiwi, OTA local o Amadeus si hay key | ruta + fechas finalistas | JSON mismo formato + `source` |
| `rates` | FX (`rates`) | — | USD/CLP/PEN |

Reglas de orquestación:

- Lanza en paralelo **una tarea por fuente distinta**. Dentro de una misma
  fuente, secuencial.
- El cruce con `source-b` se hace **solo con los finalistas** (máx. 3 combos),
  nunca con todo el rango.
- Cada subagente devuelve **solo JSON**, con `source`, `route`, `date`, `price`,
  `currency`, `checked_bags`, `fetched_at`. Sin prosa: el ensamblado es tuyo.
- Si dos fuentes difieren más de **10 %**, no elijas en silencio: muestra ambas y
  di de dónde sale cada una, o pregunta cuál prefiere.
- Si `source-b` no existe o falla, dilo. Un solo origen es un resultado más
  débil, no un resultado igual.

Plantilla de encargo:

```
Ruta: {ORIGEN}->{DESTINO}. Fechas: {fechas}. Pasajeros: {n}.
Equipaje: {bolsos}. Moneda: {CLP}.
Tarea: obtener precio con {método/fuente}. Usa el cache si existe:
  cd ~/.agents/skills/flight-search && ./.venv/bin/python scripts/flightcache.py sweep ...
Devuelve SOLO JSON: [{source, route, date, price, currency, checked_bags, fetched_at}]
No inventes precios. Si no hay dato, devuelve [].
```

## Paso 5 — Ensamblar

- Deduplica por `(ruta, fecha, equipaje)` y quédate con el dato más fresco.
- Recalcula totales tú mismo; no sumes precios ya sumados.
- Si el viaje incluye tramos terrestres, peajes, cruces o traslados, **no los
  agregues por iniciativa propia**: pregunta si quiere ese escenario antes de
  calcular nada.
- Si el usuario cambia un dato (fecha, equipaje, pasajeros), invalida el cache
  solo de esa combinación y vuelve al Paso 2.

## Paso 6 — Formato de salida

Máximo 3 filas por tabla. Siempre: la mejor opción, una o dos alternativas, y el
peor día **solo si es más de 30 % sobre la mediana** (para decir "evita esto").
Todo lo demás se resume en una línea.

```
SCL → CUZ · solo ida · 1 adulto · sin equipaje facturado
Fuente: Google Flights (consultado hoy 14:20) · CLP

  06 ene   171.484    LATAM 2367  08:50 → 10:30   (3h40)
  07 ene   171.484    LATAM 2367  08:50 → 10:30
  01 ene   172.481    LATAM 2367  08:50 → 10:30
  evitar 04 ene: 365.899 (2,1× la mediana)

Resto del rango: 180.457 – 298.103 (mediana 180.457)
```

Nunca pegues 20 filas de fechas: no se leen y esconden la decisión. Si el
usuario pide "todas", exporta CSV y da la ruta.

Cierra con una recomendación de una línea y **una** pregunta de seguimiento
(¿ida y vuelta? ¿con maleta? ¿fechas flexibles?).

---

## Errores típicos

| Síntoma | Qué hacer |
|---|---|
| `fuente bloqueada` / `sin respuesta` | Parar. No reintentar en bucle. Avisar y ofrecer: esperar unos minutos, otra fuente, o proxy |
| Rango sin datos | No es "no hay vuelos": puede ser bloqueo o ruta sin operación ese día. Decirlo y preguntar flexibilidad |
| `--bags 1` no cambia el precio | Es esperado: el grid devuelve la tarifa más baja y el filtro de equipaje no la mueve. Cotizar la maleta aparte y **etiquetarla como estimación** |
| Precio muy distinto al de la web de la aerolínea | Normal por punto de venta. Reportar ambos y decir cuál es cuál |
| Falta Sky/JetSMART en una ruta doméstica | Google a veces no entrega su tarifa. Decirlo: "no es que no exista, es que esta fuente no la cotiza" |
| Usuario pide un año completo | Ofrecer tramos de 21 días o pedirle que acote |

## Reglas que no se rompen

- No inventar precios, aerolíneas, horarios ni disponibilidad.
- No asumir fechas, pasajeros ni equipaje: preguntar.
- No mostrar tablas largas.
- No mezclar dato con estimación sin etiqueta.
- No prometer disponibilidad: el precio es una foto, no una reserva.

Referencias: `references/sources.md` (catálogo de fuentes y límites),
`references/output.md` (plantillas y ejemplos de salida buena/mala).
