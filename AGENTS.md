# AGENTS.md

Contexto para cualquier agente (o persona) que trabaje en este repositorio.

## Qué es esto

Mis skills personales de agentes, centralizadas en un solo lugar y gestionadas
como un dotfiles con **GNU Stow**. La fuente de verdad es
`.agents/skills/<id>/SKILL.md`; `.claude/skills/<id>` y
`.config/opencode/skills/<id>` son symlinks relativos a esa misma carpeta para
que Claude Code y OpenCode las descubran.

La raíz del repo es un único paquete de stow que replica la forma de `$HOME`:
`.agents/...` se enlaza en `~/.agents/...`. `init-packages` hace el enlace
completo (`stow .`) y prepara las skills; `stow .` desde la raíz del repo es la
alternativa manual.

## Filosofía

- **Cambios chicos y verificables.** Un cambio lógico por commit. Si hay dos,
  van dos commits.
- **Sin abstracciones nuevas** hasta que hagan falta de verdad. Un `case` de
  tres líneas es mejor que un framework de configuración.
- **Una sola copia de cada skill.** El contenido vive en `.agents/skills`; los
  demás directorios de agentes solo tienen symlinks relativos. No dupliques
  archivos.
- **Skills agnósticas al LLM y al harness.** Todas las skills son solo
  instrucciones para hacer algo: no dependen de un modelo, agente o harness
  concreto (OpenCode, Claude Code, etc.) ni asumen herramientas exclusivas de
  uno. Deben poder cargarse en cualquier agente que lea `SKILL.md`.
- **IDs = nombre del directorio.** En OpenCode el ID de una skill sale de la
  ruta (`<dir>/SKILL.md`), no del `name` del frontmatter. Usa minúsculas
  kebab-case y mantén `name` alineado con el directorio.
- **Nada de submódulos ni `.git` anidados.** Si copias una skill desde otro
  repo, excluye `.git`, `.venv`, `__pycache__`, `*.pyc` y bases de caché.
- **El script no instala paquetes del sistema.** Comprueba binarios y ejecuta
  los setups declarados en `skills.toml`; los paquetes del sistema se instalan
  a mano (ver README).
- **Shell scripts en `sh` POSIX**, con `set -eu`, mensajes `:: ...` y rutas
  derivadas de la ubicación del script, nunca hardcodeadas.

## Estructura

- `.agents/skills/<id>/`: skill completa (`SKILL.md`, scripts, references...).
- `.claude/skills/<id>`: symlink `../../.agents/skills/<id>`.
- `.config/opencode/skills/<id>`: symlink `../../../.agents/skills/<id>`.
- `skills.toml`: manifiesto por skill con `deps` (binarios en `PATH`) y `setup`
  (comando idempotente que se ejecuta dentro de la carpeta de la skill).
- `init-packages`: `./init-packages [--no-setup]`.
- `.stow-local-ignore`: excluye del enlace la documentación y metadatos del
  repo; las skills sí se enlazan.

## init-packages

1. `apartar`: recorre `.agents`, `.claude` y `.config` del repo y mueve lo que
   estorbe en `$HOME` a `~/.dotagents-backup-<timestamp>/<ruta>`. Los
   contenedores compartidos (`.claude`, `.claude/skills`, `.config/opencode`)
   se respetan; las skills completas y los enlaces ajenos se apartan enteros.
   Los respaldos van fuera de los directorios que leen los agentes para que no
   aparezcan como skills duplicadas.
2. `enlazar`: `stow --dir=... --target="$HOME" --restow .`.
3. `preparar`: por cada skill en `.agents/skills`, lee `skills.toml`; avisa si
   falta un binario de `deps` y ejecuta `setup` en la carpeta de la skill.
   `--no-setup` omite este paso.

Probar sin tocar el `$HOME` real:

```sh
mkdir -p /tmp/t/home
HOME=/tmp/t/home ./init-packages --no-setup
find /tmp/t/home -maxdepth 4 -ls
rm -rf /tmp/t
```

## Git

Rama `master`. Flujo de ramas: **Git Flow (AVH Edition)**. Si el repo no tiene
Git Flow inicializado (no existe `develop` o faltan las claves `gitflow.*`),
ejecutar primero `git flow init -d`, que crea `master` y `develop` con los
valores por defecto; `master` es lo estable y `develop` la integración, y se
usan siempre. Las ramas se crean, publican, cierran y eliminan solo con
`git flow` (`git flow feature start/finish`, `git flow release start/finish`,
`git flow hotfix start/finish`, etc.); nunca a mano con `git branch`,
`git checkout -b`, `git switch -c`, `git merge` ni `git branch -d`. Los
releases se hacen siempre con `git flow release`. Si `git flow` no está
instalado, avisar y detenerse.

Convención de mensajes: Conventional Commits **en español e impersonales**
(skill `commit-personal`).

```text
<tipo>: <descripción en minúsculas, sin punto final>
```

Tipos: `feat`, `fix`, `docs`, `style`, `test`, `perf`, `build`, `ci`, `chore`,
`revert`. No existe `refactor`. Máximo 72 caracteres en el asunto; cuerpo solo
si el porqué no es obvio (una línea en blanco después del asunto). Nada de
firmas ni `Co-Authored-By`.

Commits solo cuando se piden. `push` y tags, solo si se piden explícitamente.

## Trampas conocidas

- **`.git` dentro de una skill** se convierte en gitlink silencioso si se agrega
  al índice. Verifica con `git ls-files -s | grep '^160000'`; no debe haber
  ninguno.
- **Las skills viven solo en `.agents/skills/`**: el viejo `~/skills/` se
  eliminó tras la migración; todo cambio va en el repo y se refleja al estar
  enlazado.
- **Symlinks relativos**: si agregas una skill, respeta la profundidad
  (`../../` desde `.claude/skills/`, `../../../` desde
  `.config/opencode/skills/`).
- **Backups**: `init-packages` los deja en `~/.dotagents-backup-<timestamp>/`,
  nunca dentro de `.agents/skills`, `.claude/skills` o
  `.config/opencode/skills`.
- **OpenCode y Claude no requieren reinicio**: releen skills al cambiar
  archivos; si no aparecen, `/reload` en OpenCode o revisar la precedencia de
  `~/.config/opencode/skills`.
