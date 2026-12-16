# Formato de salida

La regla es simple: **la persona tiene que poder decidir en 5 segundos**. Si hay
que leer 20 filas para encontrar la mejor fecha, la tabla falló.

## Contenido

- [Tabla buena](#tabla-buena)
- [Tabla mala](#tabla-mala)
- [Ida y vuelta](#ida-y-vuelta)
- [Cuando no hay dato](#cuando-no-hay-dato)
- [Equipaje](#equipaje)
- [Comparaciones entre escenarios](#comparaciones-entre-escenarios)

## Tabla buena

```
SCL → CUZ · solo ida · 1 adulto · sin equipaje facturado
Fuente: Google Flights · consultado hoy 14:20 · CLP

  06 ene   171.484    LA2367  08:50 → 10:30   (3h40)
  07 ene   171.484    LA2367  08:50 → 10:30
  01 ene   172.481    LA2367  08:50 → 10:30
  evitar 04 ene: 365.899 (2,1× la mediana)

Resto del rango: 180.457 – 298.103 (mediana 180.457)
```

Tres fechas, el peor día como advertencia, y una línea con el resto. El horario
va en la tabla porque a esa altura ya es parte de la decisión.

## Tabla mala

```
2026-11-25  257.226
2026-11-26  224.325
2026-11-27  171.484
2026-11-28  444.662
2026-11-29  171.484
2026-11-30  259.220
... (20 filas más)
```

Por qué falla: no hay jerarquía, los días caros se mezclan con los baratos, y el
usuario tiene que hacer el trabajo de filtrar. Si de verdad necesita el detalle
completo, va a CSV:

```
Guardé el rango completo en ~/viajes/scl-cuz-enero.csv (127 días).
```

## Ida y vuelta

Se cotiza por tramos salvo que la fuente dé el combinado. Nunca sumes un
combinado + tramos: se cuenta doble.

```
SCL → CUZ → SCL · ida y vuelta · 1 adulto

  ida 06 ene + vuelta 10 feb   319.160    (combinado)
  ida 07 ene + vuelta 12 feb   319.160
  ida 01 ene + vuelta 14 feb   328.900

Vuelta: 1–18 feb está plana a 173.024. Evitar 26 feb (693.307).
```

Nota útil y honesta cuando aparece: si la tarifa de vuelta no cambia según la
duración, decilo — cambia la decisión ("quedate hasta febrero, sale lo mismo").

## Cuando no hay dato

Nunca rellenes con un número inventado ni con "aproximadamente". Se dice:

```
No pude obtener precio para 09 feb: la fuente devolvió vacío (posible bloqueo),
no es que no haya vuelo. Los días vecinos están a 173.024.
¿Reintento en unos minutos o sigo con las fechas que tengo?
```

## Equipaje

Google devuelve la tarifa más baja y el filtro de equipaje no la altera. Entonces:

```
Sin maleta: 171.484 (tarifa Light, dato)
Con maleta 23 kg: +30.000 a +60.000 aprox. (estimación, no dato)
```

Etiquetar siempre. Si la diferencia entre dos opciones depende del equipaje, decir
explícitamente que la conclusión se mantiene o se invierte.

## Comparaciones entre escenarios

Si el usuario pide comparar dos formas de viajar, calcular **solo lo que pidió**.
No agregar tramos terrestres, peajes, cruces, comidas ni noches de hotel por
iniciativa propia: primero preguntar si ese escenario entra en la comparación.

Cuando sí lo pide, una tabla con una fila por ítem, subtotal y la diferencia
porcentual al final. Y separar en dos columnas lo que es dato de lo que es
supuesto del usuario.
