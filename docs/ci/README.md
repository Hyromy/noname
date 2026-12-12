# CI / CD

Documentación de la integración y entrega continua del proyecto **Noname**.

Este documento es la referencia única de qué hace cada workflow, cuándo se dispara, qué necesita para
funcionar y **qué decisiones de diseño están tomadas a propósito**. Está pensado para humanos y para
agentes: si un workflow cambia, este archivo se actualiza en el mismo PR.

- Workflows: [`.github/workflows/`](../../.github/workflows/)
- Dependabot: [`.github/dependabot.yml`](../../.github/dependabot.yml)
- Guías para agentes: [`AGENTS.md`](../../AGENTS.md)

> El proyecto es joven: hay piezas planificadas que todavía no existen. Cada una está marcada
> explícitamente como **pendiente** para que no se confunda con una omisión.

## Estado actual vs. diseño objetivo

Cada proyecto se despliega como **su propia imagen de contenedor** en Dokploy. Backend y frontend ya
tienen su `Dockerfile`; el frontend todavía no se publica desde `docker.yml`.

| Componente | Dockerfile | Imagen | CI | CD |
| --- | --- | --- | --- | --- |
| Backend | [`backend/Dockerfile`](../../backend/Dockerfile) | `hyromy/noname-backend` | `tests.yml` + `docker.yml` | Dokploy (CD pendiente) |
| Frontend | [`frontend/Dockerfile`](../../frontend/Dockerfile) | `hyromy/noname-frontend` (prevista) | `tests.yml` | Dokploy (CD pendiente) |

La convención de nombres es `hyromy/noname-<servicio>`. El `Dockerfile` del frontend existe, pero
`docker.yml` todavía solo publica la imagen del backend.

## Resumen de workflows

| Workflow | Archivo | Se dispara en | Qué hace |
| --- | --- | --- | --- |
| Tests | [`tests.yml`](../../.github/workflows/tests.yml) | `push` a `dev`, PRs a `dev`/`main`, `workflow_call` | Lint, checks de Django, deriva de migraciones y tests del backend; lint y build del frontend |
| Docker | [`docker.yml`](../../.github/workflows/docker.yml) | `push` a `main`, tags `v*.*.*`, manual | Ejecuta los tests y publica la imagen del backend en Docker Hub |

El **despliegue no está en GitHub Actions**: lo gestiona **Dokploy** en el VPS. El CD todavía no está
definido (ver [Despliegue](#despliegue-dokploy)).

## Modelo de ramas

| Rama / ref | Rol | Qué corre |
| --- | --- | --- |
| `dev` | Integración. Aquí se juntan los cambios. | `push` → `tests.yml` |
| `main` | **Producción, exclusivamente.** Solo recibe merges desde `dev` ya limpios. | `push` → `docker.yml` (tests + imagen) |
| `v<major>.<minor>.<patch>` | Release. | `docker.yml` (tests + imagen, sin `latest`) |
| Ramas de trabajo | Salen de `dev`. | PR a `dev` → `tests.yml` |

Reglas asociadas:

- Nunca se trabaja ni se commitea directamente en `main`.
- Un PR a `main` corre `tests.yml`; el merge a `main` vuelve a correr los tests dentro de `docker.yml`
  antes de publicar. No hay doble ejecución en el push a `main` porque `tests.yml` **no** se dispara
  solo en `main`: se invoca vía `workflow_call`.
- La protección de rama y los *required status checks* en GitHub son **recomendados** (bloquear
  `main`, exigir `Backend (lint + tests)` y `Frontend (lint + build)`), pero no son verificables desde
  el repositorio: se configuran en *Settings → Branches*.

## `tests.yml`

Reutilizable mediante `workflow_call`, por lo que `docker.yml` lo invoca antes de publicar nada.

```yaml
on:
  push:
    branches: [dev]
  pull_request:
    branches: [dev, main]
  workflow_call:
```

### Permisos y concurrencia

- `permissions: contents: read` — el workflow solo lee el repositorio. No publica artefactos ni
  imágenes, así que no necesita más.
- `concurrency.group: tests-${{ github.workflow }}-${{ github.ref }}` con `cancel-in-progress: true`:
  un push nuevo a la misma rama cancela la ejecución anterior en lugar de encolarse.

  El grupo incluye `github.workflow` a propósito. Cuando el workflow se invoca desde `docker.yml`,
  `github.workflow` es el del **caller** (`Docker`), así que el grupo resultante
  (`tests-Docker-refs/heads/main`) no colisiona con una corrida directa de `Tests` sobre el mismo ref.

### Job `backend`

Directorio de trabajo `backend/`, con `DEBUG: "True"`.

`DEBUG=True` es necesario porque [`project/env.py`](../../backend/project/env.py) exige `SECRET_KEY` de
más de 64 caracteres y todas las variables `DB_*` cuando `DEBUG=False`. Con `DEBUG=True` se usa SQLite
y no hace falta ningún secreto en CI.

| # | Paso | Comando | Bloqueante |
| --- | --- | --- | --- |
| 1 | Instalar dependencias | `uv sync --locked` | Sí |
| 2 | Lint | `uv run ruff check .` | **No** (`continue-on-error`) |
| 3 | Formato | `uv run ruff format --check .` | **No** (`continue-on-error`) |
| 4 | Checks de Django | `uv run python manage.py check` | Sí |
| 5 | Deriva de migraciones | `uv run python manage.py makemigrations --check --dry-run` | Sí |
| 6 | Tests | `uv run pytest` | Sí |

Notas:

- **Ruff no bloquea a propósito** mientras el proyecto es joven: reporta en el log sin romper el
  pipeline. No lo hagas bloqueante ni "arregles" sus warnings sin acordarlo antes.
- El paso de migraciones falla si un modelo cambió y falta el archivo de migración. Es bloqueante para
  que `main` nunca reciba código con el esquema desincronizado.
- `uv sync --locked` instala también el grupo `dev`, de donde salen `ruff` y `pytest`. Mover esas
  herramientas fuera de `dev` en [`backend/pyproject.toml`](../../backend/pyproject.toml) rompe el CI.
- `--locked` falla si `uv.lock` no coincide con `pyproject.toml`: **hay que commitear el lockfile**
  junto con cualquier cambio de dependencias.
- `astral-sh/setup-uv` usa `cache-dependency-glob: backend/uv.lock`. Esa ruta se resuelve desde la
  **raíz del repositorio**, no desde `working-directory`, porque `defaults.run.working-directory` solo
  afecta a los pasos `run`, no a los `uses`. Si se cambia, la caché de uv deja de invalidarse cuando
  cambian las dependencias.

### Job `frontend`

Directorio de trabajo `frontend/`.

| # | Paso | Comando | Bloqueante |
| --- | --- | --- | --- |
| 1 | Instalar dependencias | `pnpm install --frozen-lockfile` | Sí |
| 2 | Lint | `pnpm lint` (`oxlint`) | Sí |
| 3 | Typecheck + build | `pnpm build` (`tsc -b && vite build`) | Sí |

Notas:

- El orden `pnpm/action-setup` → `actions/setup-node` es obligatorio: `cache: pnpm` necesita que pnpm
  ya esté instalado.
- `cache-dependency-path: frontend/pnpm-lock.yaml` también se resuelve desde la raíz del repositorio.
- `--frozen-lockfile` hace fallar el job si `pnpm-lock.yaml` no coincide con `package.json`, así que
  **hay que commitear el lockfile**.
- La versión de pnpm está fijada en `version: 12` dentro del workflow. Si en el futuro se añade el
  campo `packageManager` a [`frontend/package.json`](../../frontend/package.json), su valor debe
  coincidir con ese `version`; `pnpm/action-setup` aborta con un error de versiones múltiples si no lo
  hace.
- Todavía no hay paso de tests de frontend (ver [Pendientes](#pendientes)).

### Reutilización

`workflow_call` no declara `inputs` ni `secrets`: el workflow no necesita configuración externa. Un
workflow llamado solo puede **reducir** permisos, nunca elevarlos, así que `contents: read` es seguro
para cualquier caller.

## `docker.yml`

### Flujo

```mermaid
flowchart LR
    A["push a main / tag v*.*.* / manual"] --> B["job tests"]
    B -->|workflow_call| C["tests.yml"]
    C -->|ok| D["job build"]
    C -->|falla| E["no se publica nada"]
    D --> F["buildx + login Docker Hub"]
    F --> G["push hyromy/noname-backend"]
```

El job `build` declara `needs: tests`, así que **una imagen nunca se publica si los tests fallan**.

### Permisos y concurrencia

- `permissions: contents: read` — el push va a Docker Hub con secrets, no a GHCR, así que no hace falta
  `packages: write`.
- `concurrency.group: docker-${{ github.ref }}` con `cancel-in-progress: true`.

  Trade-off conocido: si llega un push nuevo mientras un build está publicando, la corrida anterior se
  cancela y pueden quedar tags parcialmente publicados (por ejemplo `sha-*` sin `latest`). Si eso llega
  a ser un problema, la corrección es `cancel-in-progress: false` en este workflow.

### Resolución de versión

| Evento | Versión | Origen |
| --- | --- | --- |
| Tag `v1.2.3` | `1.2.3` | `github.ref_name` sin la `v` |
| `push` a `main` | `0.1.0` | campo `version` de [`backend/pyproject.toml`](../../backend/pyproject.toml) |
| `workflow_dispatch` sobre `main` | `0.1.0` | igual que push a `main` |
| `workflow_dispatch` sobre otra rama | `0.1.0` | igual que push a `main` |
| `workflow_dispatch` sobre un tag | `1.2.3` | igual que un push de tag |

La versión se lee con `tomllib` (Python 3.11+), disponible en el runner `ubuntu-latest`. El checkout usa
la profundidad por defecto (`fetch-depth: 1`), que es suficiente porque la versión no se deriva del
historial de git.

### Tags publicados

| Evento | Tags resultantes |
| --- | --- |
| Push a `main` (versión `0.1.0`) | `0.1.0`, `sha-abc1234`, `latest` |
| Tag `v1.2.3` | `1.2.3`, `sha-abc1234` |
| `workflow_dispatch` sobre `main` | `0.1.0`, `sha-abc1234`, `latest` |
| `workflow_dispatch` sobre otra rama | `0.1.0`, `sha-abc1234` |
| `workflow_dispatch` sobre un tag | `1.2.3`, `sha-abc1234` |

`latest` **solo** se publica desde `main`, para que un tag antiguo o una corrida manual sobre una rama
de trabajo no sobrescriba la imagen de producción.

### Build

- `context: ./backend` — el contexto es el directorio del backend, así que aplica
  [`backend/.dockerignore`](../../backend/.dockerignore).
- `platforms: linux/amd64` — el VPS es amd64. Al no ser multi-arquitectura no se necesita QEMU y el
  build es más rápido.
- Labels OCI: `source`, `revision` y `version`, para trazabilidad de la imagen.
- Caché de GitHub Actions (`cache-from`/`cache-to: type=gha,mode=max`) para reutilizar capas entre
  ejecuciones. La primera ejecución tras un cambio en `uv.lock` será más lenta.

### Secrets requeridos

Configurar en *Settings → Secrets and variables → Actions*:

| Secret | Contenido |
| --- | --- |
| `DOCKERHUB_USERNAME` | Usuario de Docker Hub |
| `DOCKERHUB_TOKEN` | Access Token de Docker Hub (**no** la contraseña) |

Sin ambos secrets el job `build` falla en el login. `docker.yml` no se dispara en PRs, así que un PR
nunca necesita estos secrets: solo `tests.yml` corre ahí.

## Imagen del backend

[`backend/Dockerfile`](../../backend/Dockerfile) es multi-stage y está pensado para producción: sin
herramientas de desarrollo, sin cachés y sin archivos innecesarios.

| Stage | Base | Qué hace |
| --- | --- | --- |
| `builder` | `python:3.14-slim` | Instala `uv` y resuelve el entorno con `uv sync --locked --no-dev --no-install-project` |
| runtime | `python:3.14-slim` | Copia el `.venv`, copia el código, genera estáticos y corre Gunicorn como usuario no-root |

Detalles que no deben cambiarse a la ligera:

- **`python:3.14-slim`** coincide con `requires-python = ">=3.14"`. Si se sube el mínimo en
  `pyproject.toml`, hay que subir también la imagen base. El `uv` del builder se toma de
  `ghcr.io/astral-sh/uv:latest`, así que la versión de `uv` no está fijada en la imagen.
- **`--no-dev`** deja fuera `pytest` y `ruff`: son herramientas de CI, no de runtime.
- **`--no-install-project`** porque el proyecto no es un paquete instalable (no hay `build-system`); el
  código se copia tal cual.
- **`UV_COMPILE_BYTECODE=1`** precompila en build (arranque más rápido, sin escritura en runtime).
- **`UV_LINK_MODE=copy`** evita depender de hardlinks entre capas.
- **`UV_PYTHON_DOWNLOADS=never`** obliga a usar el Python de la imagen base.
- **Usuario `appuser` (uid 1000)** y `USER appuser`: el contenedor no corre como root.
- **`collectstatic` en build con `DEBUG=True`**: evita necesitar secretos de producción durante el
  build. Los estáticos quedan horneados en la imagen y los sirve WhiteNoise. `DEBUG=True` aquí solo
  afecta a la generación de estáticos; el runtime usa el `DEBUG` real del entorno.
- **Gunicorn**: `0.0.0.0:4000`, 2 workers × 2 threads (`gthread`), `--worker-tmp-dir /dev/shm`,
  `--timeout 30`, `--max-requests 1000` con jitter. El reciclado de workers acota el consumo de memoria
  en el VPS.
- **`EXPOSE 4000`** y `HEALTHCHECK` por socket TCP contra `127.0.0.1:4000`.
- **Migraciones en el arranque**: [`backend/docker-entrypoint.sh`](../../backend/docker-entrypoint.sh)
  es el `ENTRYPOINT` y ejecuta `python manage.py migrate --noinput` antes de lanzar el `CMD`. Así el
  esquema se mantiene al día tanto en `docker run` manual como en Dokploy (que solo hace `pull` + `run`
  de la imagen, sin build ni hooks). `migrate` es idempotente. `RUN_MIGRATIONS=false` lo desactiva
  (útil para abrir un shell o si se delega a un *pre-deploy command*). Con más de una réplica hay que
  desactivarlo y migrar en un único punto para evitar carreras.
- [`backend/.dockerignore`](../../backend/.dockerignore) excluye `.env`, `db.sqlite3`, `staticfiles/`,
  `.venv`, `Dockerfile` y `.dockerignore`. Nunca debe copiarse un `.env` a la imagen.

## Despliegue (Dokploy)

Dokploy corre en el mismo VPS y despliega **cada proyecto como su propia imagen de contenedor**.

- **Backend**: se despliega desde `hyromy/noname-backend`.
- **Frontend**: `frontend/Dockerfile` construye la SPA y la sirve con `serve` en el puerto `3000`; la
  publicación de su imagen en `docker.yml` sigue pendiente.
- **El CD no está definido todavía.** No existe workflow de deploy y no se va a añadir por ahora; el
  despliegue lo gobierna Dokploy.
- **Carrera conocida**: si Dokploy redespliega al instante del push, puede tomar la imagen **anterior**
  a que `docker.yml` termine. La mitigación prevista es disparar el webhook de Dokploy al final del job
  `build` (requiere un secret con la URL del webhook). Se hará cuando se defina el CD.
- [`compose.yaml`](../../compose.yaml) es solo para **pre-producción / pruebas locales**, no para el
  despliegue real. Levanta `db` (PostgreSQL), `backend` (puerto `4000`) y `frontend` (puerto `3000`).
  El backend migra solo al arrancar, así que no hay servicio `migrate` aparte. El frontend recibe
  `VITE_API_URL` como build arg (por defecto `http://localhost:4000`), porque Vite lo hornea en el
  bundle en tiempo de build.

## Decisiones de diseño

Estas decisiones son intencionales. Cambiarlas requiere acordarlo explícitamente, porque cada una
protege algo concreto.

| # | Decisión | Motivo | Qué rompe si se cambia sin cuidado |
| --- | --- | --- | --- |
| 1 | Ruff **no** bloqueante en CI | El proyecto es joven y aún hay warnings de plantilla | Un pipeline rojo permanente que se ignora y deja de ser señal |
| 2 | Deriva de migraciones **bloqueante** | Evita que `main` reciba esquema desincronizado | Producción con migraciones faltantes |
| 3 | `latest` solo desde `main` | Un tag viejo no debe pisar producción | Rollback silencioso a una imagen antigua |
| 4 | Versión desde `pyproject.toml`; tags `v<major>.<minor>.<patch>` | Una sola fuente de verdad para la versión | Imágenes con versión distinta a la declarada |
| 5 | Actions fijadas por major (`@v7`, `@v4`, …) | Recibir parches de seguridad sin ruido | Quedar clavado en versiones vulnerables |
| 6 | Excepción: `setup-uv` fijado por patch (`@v10.4.2`) | Esa action cambia comportamiento entre minors | Builds no reproducibles |
| 7 | Solo `linux/amd64` | El VPS es amd64; multi-arch exige QEMU | Builds mucho más lentos sin beneficio |
| 8 | Sin workflow de deploy | Dokploy es dueño del CD | Dos sistemas compitiendo por desplegar |
| 9 | Cada proyecto con su `Dockerfile` e imagen propia | Backend y frontend escalan y despliegan por separado | Un monolito de despliegue difícil de revertir |
| 10 | `compose.yaml` no es producción | Es entorno local/pre-producción | Configuración de juguete llegando a producción |
| 11 | Lockfiles commiteados; `--locked` / `--frozen-lockfile` | Builds reproducibles | Dependencias distintas a las probadas |
| 12 | `DEBUG=True` en el job de backend | Evita secretos en CI y usa SQLite | CI pidiendo credenciales de PostgreSQL |
| 13 | Migraciones excluidas de Ruff (`extend-exclude`) | Son archivos generados | Ruido de lint sobre código no escrito a mano |
| 14 | Dependabot: uv y pnpm semanal, actions mensual | Dependencias de app cambian más que las actions | PRs de actions ahogando las de dependencias |
| 15 | `uv` del `Dockerfile` sin fijar (`:latest`) | Se actualiza solo; el lockfile fija las dependencias | Un cambio de `uv` puede alterar el entorno resuelto |

## Reproducir el CI en local

Los comandos son **idénticos** a los del CI. `DEBUG=True` es necesario porque
[`project/env.py`](../../backend/project/env.py) exige `SECRET_KEY` de más de 64 caracteres y todas las
variables `DB_*` cuando `DEBUG=False`.

```bash
# Backend
cd backend
uv sync --locked
uv run ruff check .
uv run ruff format --check .
DEBUG=True uv run python manage.py check
DEBUG=True uv run python manage.py makemigrations --check --dry-run
DEBUG=True uv run pytest

# Frontend
cd frontend
pnpm install --frozen-lockfile
pnpm lint
pnpm build
```

Si `uv sync --locked` falla, el lockfile está desactualizado: ejecuta `uv lock` y commitea el resultado.
Si `pnpm install --frozen-lockfile` falla, ejecuta `pnpm install` y commitea `pnpm-lock.yaml`.

## Mantenimiento

- **Al publicar una versión**: subir `version` en [`backend/pyproject.toml`](../../backend/pyproject.toml),
  mergear `dev` → `main` y crear el tag `v<major>.<minor>.<patch>`. El tag produce la imagen sin
  `latest`; el push a `main` produce `latest`.
- **Dependabot** ([`.github/dependabot.yml`](../../.github/dependabot.yml)): `uv` y `pnpm` semanal con
  PRs agrupados; `github-actions` mensual. Los PRs de dependencias deben pasar `tests.yml` antes de
  mergear.
- **Al añadir o modificar un workflow**, revisar:
  1. `permissions` mínimos.
  2. `concurrency` para no encolar corridas obsoletas.
  3. Si es reusable, `workflow_call` sin secretos obligatorios.
  4. Actualizar este documento en el mismo PR.
- **Al añadir una action**, fijarla por major (`@vN`) salvo que cambie comportamiento entre minors.

## Pendientes

| Pendiente | Notas |
| --- | --- |
| `Dockerfile` e imagen del frontend | El frontend sigue siendo la plantilla de Vite; su imagen se desplegará en Dokploy como el backend |
| Job de build/publicación del frontend en `docker.yml` | Se añadirá junto con su `Dockerfile` |
| Definición del CD | Incluye el webhook de Dokploy al final del job `build` |
| Runner de tests del frontend | El backend ya corre `pytest` en CI; el frontend todavía no tiene runner |
| `packageManager` en `frontend/package.json` | Fijaría la versión de pnpm; su valor debe coincidir con `version: 12` del workflow |
| Protección de rama en GitHub | Recomendada: bloquear `main` y exigir los dos jobs de `tests.yml` |
