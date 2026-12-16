---
name: commit-personal
description: Usar siempre que se vaya a escribir un mensaje de commit o a crear, cerrar o manipular ramas en un repositorio que NO sea de la empresa. Genera mensajes Conventional Commits en español e impersonales y gestiona las ramas siempre con Git Flow (feature, release, hotfix, etc.). Activar ante "commit", "commitear", "git commit", "mensaje de commit", "guarda los cambios", "sube los cambios", "rama", "branch", "git flow", "feature", "release", "hotfix".
---

# Commits personales

Skill para proyectos personales: define cómo construir el mensaje de commit y
cómo manejar las ramas con Git Flow. No cubre la resolución manual de
conflictos: si aparece uno, se detiene y se consulta.

Si el repositorio es de la empresa (rama con código `COD###`, `DEV_`, `DOC_`,
`release/` o `hotfix/`, o remoto en el host interno), no uses esta skill: usa
`commit-empresa`. Si el remoto es personal, las ramas `release/...` y
`hotfix/...` creadas por Git Flow sí usan esta skill.

## Ramas y Git Flow

Siempre que se cree, cierre o manipule una rama en un proyecto personal se usa
**Git Flow (AVH Edition)**. Las ramas se crean, se publican, se cierran y se
eliminan con `git flow`; nunca a mano con `git branch`, `git checkout -b`,
`git switch -c`, `git merge` ni `git branch -d`.

1. **Inicialización.** Si el repo no tiene Git Flow inicializado (no existe la
   rama `develop` o faltan las claves `gitflow.*`), ejecutar primero
   `git flow init -d`, que crea `master` y `develop` con los valores por
   defecto. `master` es lo estable y `develop` la integración; se usan siempre.
2. **Crear ramas.** Siempre con `git flow <tipo> start <nombre>`:
   `git flow feature start <nombre>`, `git flow release start <versión>`,
   `git flow hotfix start <versión>`, etc.
3. **Cerrar ramas.** Siempre con `git flow <tipo> finish <nombre>`:
   `git flow feature finish <nombre>`, `git flow release finish <versión>`,
   `git flow hotfix finish <versión>`, etc. Nunca cerrar ni integrar con merge
   manual.
4. **Releases.** Siempre con `git flow release start <versión>` y
   `git flow release finish <versión>`; nunca hacer un release a mano.
5. **Sin `git flow` instalado.** Avisar y detenerse; no reemplazarlo por ramas
   manuales.

## Formato

```text
<tipo>: <descripción en español, impersonal, sin punto final>
```

## Tipos permitidos

`feat`, `fix`, `docs`, `style`, `test`, `perf`, `build`, `ci`, `chore`, `revert`

No existe `refactor` en esta convención.

## Reglas

1. Un commit = un cambio lógico. Si hay dos cambios distintos, dos commits.
2. Tipo en minúsculas. Descripción en minúsculas salvo nombres propios.
3. Descripción impersonal: `se agrega`, `se corrige`, `se elimina`, `se actualiza`.
   Nunca `agregué`, `agrega tú`, `agregado`.
4. Máximo 72 caracteres en el asunto. Sin punto final.
5. Cuerpo solo si hace falta explicar el porqué. Una línea en blanco después del asunto.
6. Cambio incompatible: `feat!:` o footer `BREAKING CHANGE: <qué se rompe>`.
7. Nunca uses `git commit --no-verify`.
8. No agregues firmas de IA ni `Co-Authored-By`.

## Ejemplos

```text
feat: se agrega validación de RUC en el formulario
fix: se corrige cálculo de totales con descuento
docs: se actualiza guía de instalación
chore: se actualiza versión de dependencias
test: se agregan casos borde del parser
feat!: se elimina el parámetro `legacy` de la API
```

Con cuerpo:

```text
fix: se corrige cálculo de totales con descuento

El descuento se aplicaba antes de sumar el impuesto, lo que producía
diferencias de centavos en facturas con más de diez ítems.
```
