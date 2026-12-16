# Fuentes y límites

Qué hay disponible, qué tan confiable es y cuánto se puede golpear. La cuota es
**por IP**, no por herramienta: dos librerías distintas contra Google comparten
el mismo límite y se bloquean a la vez.

## Contenido

- [Google Flights (default)](#google-flights-default)
- [Segunda fuente independiente](#segunda-fuente-independiente)
- [Tipos de cambio](#tipos-de-cambio)
- [Lo que no funciona](#lo-que-no-funciona)
- [Cómo detectar un bloqueo](#cómo-detectar-un-bloqueo)

## Google Flights (default)

Es la mejor cobertura gratuita y la única que muestra inventario de LATAM con
precios finales (impuestos incluidos).

| Método | Script | Costo | Devuelve |
|---|---|---|---|
| date-grid | `sweep` | 1 request por rango | precio más bajo por día |
| detalle | `detail` | 1 request por fecha | vuelos, horarios, aerolínea, duración |

Límites observados: tolera del orden de 8-12 consultas seguidas y después
devuelve vacío por varios minutos. El date-grid es ~20× más eficiente que ir
fecha por fecha, así que casi siempre alcanza.

Implementación: `fli` (PyPI: `flights`) envuelve el endpoint interno de Google.
`fast-flights` es equivalente pero su modo ida-y-vuelta está roto en v3.1
(devuelve `payload[3] = None`); para ida y vuelta se cotizan los dos tramos por
separado y se suman, salvo que una fuente las dé juntas.

Punto de venta importa: `currency=CLP`, `language=es-419`, `country=CL` para
Chile. Cambiar esto cambia el precio del mismo vuelo.

**Cobertura parcial en rutas domésticas chilenas:** en algunos tramos Google
lista a Sky (y a veces JetSMART) **sin tarifa**. El script descarta esos
resultados porque un precio 0 no es un precio. Consecuencia: en rutas como
SCL-ARI puede haber opciones más baratas que las que devuelve esta fuente, y hay
que decirlo al usuario en vez de afirmar que lo mostrado es lo más barato.

## Segunda fuente independiente

Solo para finalistas (≤3 combos). Sirve para detectar que el precio de Google
está desactualizado o que hay una tarifa mejor.

| Fuente | Acceso | Estado |
|---|---|---|
| Trip.com | web/API interna | funciona, útil como contraste |
| Despegar / Viajes Falabella | web (venden LATAM) | útil para precio con equipaje incluido |
| Amadeus Self-Service | API oficial, key gratis | la más sólida; requiere que el usuario cree la cuenta y pegue el key |
| Kiwi (umbrella GraphQL) | público pero requiere query armada | frágil, exige estructura exacta |
| SerpAPI | pago (~US$75/mes) | elimina el problema de bloqueo |

`latam.com` responde **403** desde este entorno: está bloqueado y no se debe
insistir.

Regla: si la segunda fuente existe y discrepa >10 %, mostrar ambas. Si no existe,
decir que el resultado tiene un solo origen.

## Tipos de cambio

```bash
./.venv/bin/python scripts/flightcache.py rates
```

Usa `open.er-api.com` con cache de 6 h. Devuelve USD/CLP y PEN/CLP. Necesario
para comparar precios en soles con precios en pesos, y para nada más: no conviertas
precios de vuelo que ya vienen en CLP.

## Lo que no funciona

- **API legacy de Kiwi** (`api.skypicker.com/flights`): 404, muerta.
- **`latam.com`**: 403 desde este entorno.
- **Skyscanner**: protección anti-bot agresiva, no vale el intento.
- **Rodar varias librerías de Google en paralelo**: mismo backend, misma IP,
  misma cuota. Solo acelera el bloqueo.

## Cómo detectar un bloqueo

- `sweep` devuelve `{}` para un rango donde antes había datos.
- `count = 0` de forma consistente en fechas distintas.
- Varias llamadas seguidas con respuesta vacía y luego una que sí funciona
  (rate-limit intermitente, no ruta inexistente).

Cuando pasa: parar, avisar al usuario y esperar. Reintentar en bucle empeora el
bloqueo y quema el tiempo de la persona.
