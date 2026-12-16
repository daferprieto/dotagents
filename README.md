# dotagents

Mis skills de agentes (OpenCode, Claude y cualquier agente que lea
`~/.agents/skills`) en un solo repositorio, manejado como un dotfiles: el
contenido vive en el repo y en `$HOME` solo hay enlaces simbólicos.

## Instalación en una máquina nueva

Requisitos: `git`, GNU `stow` y los binarios de las skills que se vayan a usar
(ver [Dependencias](#dependencias-y-skillstoml)).

```sh
git clone git@github.com:daferprieto/dotagents.git ~/dotagents
~/dotagents/init-packages
```

`init-packages` aparta lo que estorbe a
`~/.dotagents-backup-<timestamp>/`, enlaza con `stow` y prepara los entornos de
las skills (`uv` para `pdfmd` y `flight-search`). Si falta algún binario, avisa
y omite el setup de esa skill sin abortar el resto.

Equivalente manual con stow (sin apartar conflictos ni correr setups; en una
máquina nueva crea antes los contenedores para que stow no enlace directorios
completos):

```sh
cd ~/dotagents
mkdir -p ~/.agents/skills ~/.claude/skills ~/.config/opencode/skills
stow --restow .
```

## Estructura

```text
dotagents/
├── .agents/skills/<id>/          # fuente de verdad de cada skill
├── .claude/skills/<id>           # symlink -> ../../.agents/skills/<id>
├── .config/opencode/skills/<id>  # symlink -> ../../../.agents/skills/<id>
├── skills.toml                   # dependencias y setup por skill
├── init-packages                 # enlaza con stow y prepara las skills
├── AGENTS.md                     # contexto para agentes que trabajen en este repo
└── README.md
```

La raíz del repo es un solo paquete de stow: sus directorios ocultos replican la
forma de `$HOME`. `stow .` desde `~/dotagents` enlaza `.agents`, `.claude` y
`.config/opencode/skills` en `~`.

`~/.agents/skills` es la ubicación común que leen OpenCode y otros agentes;
`.claude/skills` y `.config/opencode/skills` son symlinks relativos dentro del
repo para que Claude Code y OpenCode vean las mismas skills sin duplicar
archivos.

## Skills

| ID | Qué hace | Dependencias |
|---|---|---|
| `commit-personal` | Mensajes de commit Conventional Commits en español e impersonales | — |
| `dev-arquitecto-software` | Implementa código siguiendo la arquitectura del usuario, con investigación y aprobación previas | `python3` (opcional, para `scripts/init_docs.py`) |
| `flight-search` | Busca y verifica precios de vuelos con caché local | `uv` (crea `.venv` con `flights` y `click`) |
| `musica-ncmcpp` | Descarga canciones de YouTube Music y las deja en MPD/ncmpcpp | `yt-dlp`, `ffmpeg`, `ffprobe`, `mpc`, `mpd` |
| `pagina-minimal` | Genera sitios estáticos minimalistas en HTML+CSS | — |
| `pdfmd` | Convierte PDF a Markdown, con OCR para escaneados | `uv`, `make`, `tesseract` y datos de idioma (`tesseract-data-spa` en Arch/Artix; `tesseract-ocr-spa` en Debian/Ubuntu) |
| `unix-philosophy` | Aplica la filosofía Unix al diseñar, escribir o revisar código | — |

Los nombres de directorio coinciden con el ID de la skill (el que usa OpenCode
para cargarla). Las skills que venían de repositorios `opencode-skill-*` se
renombraron a su nombre de frontmatter: `opencode-skill-commit-messages` →
`commit-personal`, `opencode-skill-pdf2md` → `pdfmd`,
`opencode-skill-software-architect` → `dev-arquitecto-software`.

## Dependencias y `skills.toml`

`skills.toml` declara, por skill, los binarios que se comprueban con
`command -v` (`deps`) y el comando idempotente que prepara su entorno (`setup`).
Lo lee `init-packages` antes de preparar cada skill:

```toml
[skills.pdfmd]
deps = "uv make tesseract"
setup = "make setup"
```

En Arch/Artix, los paquetes del sistema que hacen falta son:

```sh
sudo pacman -S stow uv make tesseract tesseract-data-spa yt-dlp ffmpeg mpd mpc python
```

(Ajustar a lo que se use; el script no instala paquetes del sistema.)

## Agregar una skill

1. Crear `.agents/skills/<id>/SKILL.md` (ID en minúsculas kebab-case, igual al
   nombre del directorio).
2. Enlazarla para los otros agentes:

   ```sh
   cd ~/dotagents
   ln -s ../../.agents/skills/<id> .claude/skills/<id>
   ln -s ../../../.agents/skills/<id> .config/opencode/skills/<id>
   ```

3. Si necesita binarios o setup, agregar su sección en `skills.toml`.
4. `./init-packages` para enlazarla en esta máquina y probar.

## Actualizar en otra máquina

Las skills en uso son symlinks al repo, así que basta:

```sh
git -C ~/dotagents pull
~/dotagents/init-packages
```

`init-packages` solo hace falta si cambiaron symlinks, `skills.toml` o
dependencias; para cambios de contenido con `git pull` es suficiente.

## Notas

- Los entornos `.venv/`, `__pycache__/`, `*.pyc` y la caché
  `.agents/skills/flight-search/scripts/prices.db` están en `.gitignore`; cada
  máquina los recrea con `init-packages`.
- El repo viejo `~/skills/` no se toca: quedó como respaldo de la migración. La
  fuente de verdad es `~/dotagents`.
