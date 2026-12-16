#!/usr/bin/env bash
# Instala una pista descargada en la biblioteca de MPD/ncmpcpp:
# remux/transcodifica a .opus, escribe tags y refresca la base de datos.
set -euo pipefail

MUSIC_DIR="${MUSIC_DIR:-$HOME/Music}"
STAGE_DIR="${STAGE_DIR:-/tmp}"
FORMAT="${FORMAT:-opus}"   # opus | flac

usage() {
  cat <<'EOF'
uso: add-track.sh [-f ARCHIVO] [--id ID] [-d] [--artist A] [--album B] [--title T] [--year Y] [--track N]

  -f ARCHIVO   pista ya bajada (si se omite, se descarga el --id)
  --id ID      id de YouTube (necesario si no se pasa -f)
  -d           descarga el --id a $STAGE_DIR antes de instalar
  --artist/--album/--title/--year/--track   overrides de metadata
  FORMAT=flac  como variable de entorno, para lossless
EOF
  exit 1
}

file=""; id=""; download=0
artist=""; album=""; title=""; year=""; track=""
while [ $# -gt 0 ]; do
  case "$1" in
    -f) file="$2"; shift 2;;
    --id) id="$2"; shift 2;;
    -d) download=1; shift;;
    --artist) artist="$2"; shift 2;;
    --album) album="$2"; shift 2;;
    --title) title="$2"; shift 2;;
    --year) year="$2"; shift 2;;
    --track) track="$2"; shift 2;;
    -h|--help) usage;;
    *) echo "arg desconocido: $1" >&2; usage;;
  esac
done

[ -n "$id" ] || [ -n "$file" ] || usage

meta() { # campo de yt-dlp para el id
  timeout 40 yt-dlp --no-warnings --print "$1" "https://music.youtube.com/watch?v=$id" 2>/dev/null | head -1
}

if [ -n "$id" ]; then
  [ -n "$artist" ] || artist="$(meta '%(artist,creator,uploader)s')"
  [ -n "$album"  ] || album="$(meta '%(album)s')"
  [ -n "$title"  ] || title="$(meta '%(title)s')"
  [ -n "$year"   ] || year="$(meta '%(release_year,upload_date)s')"
  [ -n "$track"  ] || track="$(meta '%(track_number)s')"
fi

if [ "$download" = 1 ] || [ -z "$file" ]; then
  [ -n "$id" ] || usage
  for client in "default,web_safari" "default,mweb" "web_safari" "android_vr"; do
    rm -f "$STAGE_DIR/$id".*
    if yt-dlp -f "bestaudio[ext=webm]/bestaudio" --no-progress \
        --extractor-args "youtube:player_client=$client" \
        -o "$STAGE_DIR/%(id)s.%(ext)s" "https://music.youtube.com/watch?v=$id" >/dev/null 2>&1; then
      break
    fi
  done
  file="$(ls "$STAGE_DIR/$id".* 2>/dev/null | head -1)"
  [ -n "$file" ] || { echo "no se pudo descargar $id" >&2; exit 1; }
fi

[ -f "$file" ] || { echo "no existe: $file" >&2; exit 1; }

clean() { printf '%s' "$1" | sed 's|[/:*?"<>|]|_|g; s/  */ /g; s/^ *//; s/ *$//'; }
artist="$(clean "${artist:-Unknown Artist}")"
album="$(clean "${album:-Singles}")"
title="$(clean "${title:-$(basename "$file")}")"
year="${year:0:4}"
case "$year" in
  ''|NA) year="";; esac
case "$track" in
  ''|NA) track="";; esac

dir="$MUSIC_DIR/$artist/$album"
dest="$dir/$artist - $title.$FORMAT"
mkdir -p "$dir"
if [ -e "$dest" ]; then
  echo "ya existe, no se toca: $dest"
  exit 0
fi

acodec="$(ffprobe -v error -select_streams a:0 -show_entries stream=codec_name -of csv=p=0 "$file")"
tmp_dest="$dest.part"
case "$FORMAT" in
  opus)
    if [ "$acodec" = "opus" ]; then
      ffmpeg -hide_banner -loglevel error -y -i "$file" -vn -c:a copy -f ogg -map_metadata -1 \
        -metadata title="$title" -metadata artist="$artist" -metadata album="$album" \
        -metadata album_artist="$artist" ${year:+-metadata date="$year"} \
        ${track:+-metadata track="$track"} "$tmp_dest"
    else
      ffmpeg -hide_banner -loglevel error -y -i "$file" -vn -c:a libopus -b:a 160k -f ogg -map_metadata -1 \
        -metadata title="$title" -metadata artist="$artist" -metadata album="$album" \
        -metadata album_artist="$artist" ${year:+-metadata date="$year"} \
        ${track:+-metadata track="$track"} "$tmp_dest"
    fi
    ;;
  flac)
    ffmpeg -hide_banner -loglevel error -y -i "$file" -vn -c:a flac -f flac -map_metadata -1 \
      -metadata title="$title" -metadata artist="$artist" -metadata album="$album" \
      -metadata album_artist="$artist" ${year:+-metadata date="$year"} \
      ${track:+-metadata track="$track"} "$tmp_dest"
    ;;
  *) echo "FORMAT no soportado: $FORMAT" >&2; exit 1;;
esac
mv "$tmp_dest" "$dest"

mpc update >/dev/null 2>&1 || { echo "aviso: mpc no responde, ¿está corriendo mpd?" >&2; exit 0; }
rel="${dest#"$MUSIC_DIR"/}"
for i in $(seq 1 30); do
  mpc listall 2>/dev/null | grep -Fxq "$rel" && break
  sleep 0.3
done
if mpc listall 2>/dev/null | grep -Fxq "$rel"; then
  echo "ok: $dest"
else
  echo "aviso: instalado pero aún no indexado por mpd: $dest" >&2
fi
