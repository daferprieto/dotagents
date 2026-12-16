---
name: musica-ncmcpp
description: >-
  Descargar una canción de YouTube Music y dejarla lista en la biblioteca de
  MPD/ncmpcpp, con tags y formato correctos. Activar cuando el usuario pida
  "bájame/descárgame <canción>", "pon esta canción en mi biblioteca", "agrégala
  a ncmpcpp/mpd", "quiero escucharla en ncmpcpp", o pase un enlace de
  music.youtube.com para escucharlo luego. No usar para escucha efímera en
  segundo plano con mpv: eso es reproducción, no biblioteca.
---

# Canciones para MPD/ncmpcpp

Convierte "quiero esta canción" en un archivo indexado por MPD, con tags reales
(título, artista, álbum, año) y en un contenedor que MPD decodifica de forma
nativa. El reproductor es `ncmpcpp`, pero quien lee los archivos es `mpd`.

## Formato: qué usar y por qué

| Origen | Acción | Resultado |
|---|---|---|
| YouTube sirve Opus (`.webm`, itag 251) | remux sin recodificar (`-c:a copy`) | `.opus` (Ogg) — default |
| Solo hay AAC (`.m4a`, itag 140) | transcodificar a Opus 160k | `.opus` |
| Usuario pide lossless/archivo | transcodificar a FLAC | `.flac` |

`.opus` es el default porque MPD tiene decoder `[opus]` nativo, acepta Vorbis
comments (tags) y hace seek exacto sin plugin extra. `.webm` también suena en
MPD vía `[ffmpeg]`, pero es peor para tags y para cualquier otro reproductor.
Nunca subas la calidad: si el origen es Opus/AAC, FLAC solo aporta tamaño.

Comprobar soporte del sistema: `mpd --version | rg -i 'opus|ffmpeg'`.

## Flujo

1. **Resolver la canción** (si es búsqueda, no enlace):

   ```bash
   yt-dlp --flat-playlist --no-warnings \
     --print "%(channel)s | %(title)s | %(id)s | %(duration)ss" \
     "ytsearch8:<consulta>"
   ```

   Reglas de elección:
   - Preferir `channel == "<Artista> - Topic"`: es el master oficial, con tags y
     audio limpio. Si no existe, el canal oficial de la banda (`... OFICIAL`,
     VEVO) o un upload con buena nota.
   - Descartar salvo pedido explícito: `slowed`, `reverb`, `sped up`, `karaoke`,
     `cover`, `8D`, `letra/lyrics` subidos por terceros, versiones en vivo.
   - Si piden "la versión antigua" o "la original": mirar `upload_date` y la
     formación (en covers/regrabaciones cambia el vocalista). Un `- Topic` de
     2023 puede ser una regrabación moderna, no el original.
   - Si hay dos canciones distintas con el mismo nombre, preguntar antes de bajar.

2. **Metadata** (para los tags y la ruta):

   ```bash
   yt-dlp --no-warnings \
     --print "%(artist,creator,uploader)s|%(album)s|%(title)s|%(release_year,upload_date)s|%(track_number)s" \
     "https://music.youtube.com/watch?v=<ID>"
   ```

   Si `album` es `NA`, usar `Singles`. Si `artist` es `NA` o es un canal de
   terceros (`Music MGP`, `WeLoveDisneyVEVO`, `7clouds`…), poner el artista real,
   que sale del título o del conocimiento del tema. Limpiar del título el ruido
   de YouTube (`[Official Video]`, `(Audio)`, `| Letra |`).

3. **Descargar a staging** (no directo a la biblioteca):

   ```bash
   yt-dlp -f "bestaudio[ext=webm]/bestaudio" \
     --extractor-args "youtube:player_client=default,web_safari" \
     --no-progress -o "$STAGE/%(id)s.%(ext)s" "https://music.youtube.com/watch?v=<ID>"
   ```

   Si sale `HTTP Error 403`: reintentar con otros clientes en este orden
   `default,web_safari` → `default,mweb` → `web_safari` → `android_vr`. Si ese
   vídeo no expone Opus, yt-dlp bajará `.m4a`: es normal, el paso 4 transcodifica.

4. **Instalar en la biblioteca** con `scripts/add-track.sh`, que remuxa/transcodifica,
   escribe tags y llama a `mpc update`:

   ```bash
   scripts/add-track.sh -f "$STAGE/<ID>.webm" --id <ID> \
       [--artist "..."] [--album "..."] [--title "..."] [--year ...]
   ```

   Destino: `~/Music/<Artist>/<Album>/<Artist> - <Title>.opus` (slashes y
   caracteres problemáticos saneados a `_`). Esa ruta es la de `music_directory`
   en `~/.config/mpd/mpd.conf`; comprobar con `rg music_directory ~/.config/mpd/mpd.conf`.

5. **Verificar el indexado** (esto es la prueba de que quedó bien):

   ```bash
   mpc search title "<Title>"
   mpc listall | grep -F "<ruta relativa a ~/Music>"
   ```

   Si no aparece: `mpc status` (¿está `mpd` vivo?), `mpc update`, y revisar tags
   con `ffprobe -v error -show_streams -of json <archivo> | rg tags -A6`.

6. **Reportar** ruta final, título/artista/álbum y duración. Nada más.

## Reglas

- `mpd` corre como proceso de usuario con `~/.config/mpd/mpd.conf` (en este
  sistema no hay unidad systemd: se levanta con `mpd` y se comprueba con
  `mpc status`).
- `/tmp` es solo staging. La biblioteca es `~/Music`; nada vive ahí sin tags.
- Nunca sobrescribir una pista existente sin pedirlo: si el destino ya existe,
  saltar e informar.
- No borrar el archivo de staging hasta que `mpc find file` lo muestre.
- Nunca usar `-x --audio-format best` a ciegas; el default de esta skill es
  Opus, y FLAC solo si lo piden.
- Reproducir en segundo plano con `mpv` es otra tarea: no mezclar descarga de
  biblioteca con escucha efímera.
