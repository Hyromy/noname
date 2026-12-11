# Base de datos

Referencia del esquema de datos de **Noname**: qué modela cada app, qué tablas existen, qué
restricciones están impuestas a nivel de base de datos y qué reglas de negocio viven en
`Model.clean()` / `save()` / señales.

- **Fuente de verdad:** [`backend/apps/*/models.py`](../../backend/apps/) y las migraciones en
  [`backend/apps/*/migrations/`](../../backend/apps/).
- **Diagrama:** [`diagram.drawio`](diagram.drawio) — vista general de entidades y
  relaciones.

Si hay conflicto entre este documento y `models.py`, **manda `models.py`**. Este documento se actualiza
en el mismo PR que cambie el esquema.

## Convenciones del esquema

### Modelo de usuario

`AUTH_USER_MODEL` es el `auth.User` de Django ([`project/settings.py`](../../backend/project/settings.py)),
sin modelo de usuario propio. Las apps referencian al usuario con `settings.AUTH_USER_MODEL` y
`related_name` explícito cuando hay más de una relación.

### Nombres de tabla

Django usa `<app>_<modelo>` en minúsculas. La app real es `apps.<app>`, pero el nombre de tabla no
incluye el prefijo `apps_`. Tablas verificadas por introspección:

| Modelo | Tabla |
| --- | --- |
| `account.ContactType` | `account_contacttype` |
| `account.UserContact` | `account_usercontact` |
| `currency.Currency` | `currency_currency` |
| `core.ProjectStatus` | `core_projectstatus` |
| `core.ProjectCategory` | `core_projectcategory` |
| `core.Project` | `core_project` |
| `core.ProjectResource` | `core_projectresource` |
| `core.WorkRoleType` | `core_workroletype` |
| `core.CollaboratorWork` | `core_collaboratorwork` |
| `kanban.Board` | `kanban_board` |
| `kanban.Sprint` | `kanban_sprint` |
| `kanban.Col` | `kanban_col` |
| `kanban.ActivityType` | `kanban_activitytype` |
| `kanban.Activity` | `kanban_activity` |
| `kanban.ActivityHistory` | `kanban_activityhistory` |
| `kanban.ActivityResponse` | `kanban_activityresponse` |
| `balance.PaymentMethod` | `balance_paymentmethod` |
| `balance.CollaboratorPayment` | `balance_collaboratorpayment` |
| `balance.Ticket` | `balance_ticket` |
| `balance.TicketPayment` | `balance_ticketpayment` |
| `balance.ConceptType` | `balance_concepttype` |
| `balance.RecurringCharge` | `balance_recurringcharge` |
| `balance.TicketConcept` | `balance_ticketconcept` |

Tablas intermedias de los `ManyToManyField`:

| Relación | Tabla |
| --- | --- |
| `Project.clients` | `core_project_clients` |
| `Project.categories` | `core_project_categories` |
| `Sprint.collaborators` | `kanban_sprint_collaborators` |

Cada tabla intermedia tiene un `id` `BigAutoField` propio como PK **y** un `unique_together` sobre el
par de FKs (Django lo genera automáticamente para los `ManyToManyField`). Es decir, no se puede
repetir la misma pareja `(project, user)`, `(project, category)` o `(sprint, collaboratorwork)`.

Cada tabla intermedia tiene un `id` `BigAutoField` propio como PK y, además, Django genera
automáticamente un `unique_together` sobre el par de FKs (por ejemplo
`(sprint, collaboratorwork)` en `kanban_sprint_collaborators`). Es decir: la unicidad del par ya está
garantizada a nivel de base de datos, sin necesidad de una PK compuesta.

### Borrado referencial

**Todos los `ForeignKey` del dominio usan `on_delete=PROTECT`**, con una única excepción:

| Relación | `on_delete` | Motivo |
| --- | --- | --- |
| `UserContact.user` | `CASCADE` | Un contacto no es un registro histórico ni financiero: no tiene sentido conservarlo si el usuario desaparece |

Los registros financieros y operativos (tickets, pagos, acuerdos, actividades, historial) nunca se
borran en cascada: `PROTECT` impide borrar un padre mientras existan hijos, de modo que los saldos
históricos no se corrompan en silencio.

### Dinero

No hay campos `float` para dinero. Todos los montos usan el helper `money()` de
[`apps/currency/models.py`](../../backend/apps/currency/models.py), que devuelve un
`DecimalField(max_digits=10, decimal_places=2)`. `money(null=True)` produce el mismo tipo con
`null=True, blank=True`.

Los montos deben ser **estrictamente positivos** (`> 0`) en pagos y cargos recurrentes, y **no
negativos** (`>= 0`) en subtotales y presupuestos. La diferencia es intencional: un pago de `0` no es
un pago, pero un subtotal de `0` puede ser una línea bonificada.

## Mapa de apps

| App | Responsabilidad | Modelos |
| --- | --- | --- |
| [`account`](../../backend/apps/account/models.py) | Datos de contacto de los usuarios | `ContactType`, `UserContact` |
| [`currency`](../../backend/apps/currency/models.py) | Definición de monedas y precisión monetaria | `Currency` |
| [`core`](../../backend/apps/core/models.py) | Proyectos, clientes, categorías, recursos y acuerdos de colaboración | `ProjectStatus`, `ProjectCategory`, `Project`, `ProjectResource`, `WorkRoleType`, `CollaboratorWork` |
| [`kanban`](../../backend/apps/kanban/models.py) | Tableros, sprints, columnas, actividades e historial | `Board`, `Sprint`, `Col`, `ActivityType`, `Activity`, `ActivityHistory`, `ActivityResponse` |
| [`balance`](../../backend/apps/balance/models.py) | Cobros puntuales, cargos recurrentes, tickets y pagos | `PaymentMethod`, `CollaboratorPayment`, `Ticket`, `TicketPayment`, `ConceptType`, `RecurringCharge`, `TicketConcept` |

`core` es el registro de proyectos y clientes; `kanban` cuelga de `core.Project`; `balance` cobra a
clientes y paga a colaboradores.

## `account`

### `ContactType`

Catálogo de tipos de contacto. Los valores iniciales los siembra una migración de datos; se listan aparte para no confundirlos con un `choices` fijo (ver [Catálogos iniciales](#catálogos-iniciales)).

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `name` | `CharField(50)` | único |

### `UserContact`

Un valor de contacto concreto de un usuario.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `user` | FK → `auth.User` | **`CASCADE`** (única excepción del dominio); `related_name="contacts"` |
| `contact_type` | FK → `ContactType` | `PROTECT`; `related_name="user_contacts"` |
| `value` | `CharField(255)` | — |

| Constraint | Definición |
| --- | --- |
| `unique_user_contact` | único `(user, contact_type, value)` |

Un usuario puede tener varios correos, pero no el mismo valor repetido para el mismo tipo.

## `currency`

### `Currency`

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `keycode` | `CharField(3)` | único (ISO 4217: `MXN`, `USD`) |
| `symbol` | `CharField(1)` | **un solo carácter** (`$`) |

`symbol` es de un carácter a propósito: no se modela el símbolo localizado (`US$`, `MX$`). Si se
necesita desambiguar monedas con el mismo símbolo, se usa `keycode`.

### Helper `money()`

No es un modelo. Es una función que construye `DecimalField`s homogéneos:

```python
money()                 # DecimalField(max_digits=10, decimal_places=2)
money(null=True)        # igual, pero null=True, blank=True
```

## `core`

### `ProjectStatus`

Catálogo de estados del proyecto. Sembrado por migración (ver [Catálogos iniciales](#catálogos-iniciales)).

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `name` | `CharField(20)` | único |
| `description` | `CharField(255)` | — |

### `ProjectCategory`

Catálogo libre de categorías de proyecto.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `name` | `CharField(20)` | único |
| `description` | `CharField(255)` | — |

### `Project`

Entidad central. Un proyecto puede tener **uno o varios tableros** (`kanban.Board`), varios clientes y
varias categorías.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `status` | FK → `ProjectStatus` | `PROTECT`, obligatorio |
| `currency` | FK → `Currency` | `PROTECT`, nullable |
| `clients` | M2M → `auth.User` | `related_name="client_projects"` |
| `categories` | M2M → `ProjectCategory` | `related_name="projects"` |
| `name` | `CharField(50)` | — |
| `description` | `CharField(255)` | — |
| `budget` | `money(null=True)` | `Decimal(10,2)` nullable |
| `created_at` | `DateTimeField` | `auto_now_add`, no editable |

| Constraint | Definición |
| --- | --- |
| `project_currency_and_budget_together` | `(currency IS NULL AND budget IS NULL) OR (currency IS NOT NULL AND budget >= 0)` |

Presupuesto y moneda van juntos: un proyecto sin presupuesto no tiene moneda, y un presupuesto no puede
ser negativo. No se puede cambiar la moneda de un proyecto con presupuesto a `NULL` sin anular también el
presupuesto.

### `ProjectResource`

Recursos asociados a un proyecto: imágenes, documentos o enlaces (p. ej. credenciales de hosting,
repositorios, diseños).

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `project` | FK → `Project` | `PROTECT`; `related_name="resources"` |
| `type` | `CharField(3)` | choices `img` / `doc` / `lnk` |
| `name` | `CharField(50)` | — |
| `url` | `URLField(255)` | `blank=True`, default `""` |
| `provider` | `CharField(50)` | `blank=True`, default `""` |
| `expires_at` | `DateField` | nullable |
| `notes` | `CharField(255)` | `blank=True`, default `""` |

### `WorkRoleType`

Catálogo de roles de trabajo. Sembrado por migración (ver [Catálogos iniciales](#catálogos-iniciales)).

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `name` | `CharField(20)` | único |
| `description` | `CharField(255)` | — |

### `CollaboratorWork`

**Acuerdo de colaboración**: liga un usuario a un proyecto con un rol y un pago acordado. Es la pieza
que permite que el trabajo de un colaborador sea **de una única vez** (acuerdo puntual, usado en un solo
sprint) o **simultáneo** (acuerdo de proyecto, reutilizado en varios sprints).

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `project` | FK → `Project` | `PROTECT`; `related_name="collaborators"` |
| `user` | FK → `auth.User` | `PROTECT`; `related_name="collaborations"` |
| `currency` | FK → `Currency` | `PROTECT`, nullable |
| `work_role_type` | FK → `WorkRoleType` | `PROTECT` |
| `agreed_payment` | `money(null=True)` | `Decimal(10,2)` nullable |

| Constraint | Definición |
| --- | --- |
| `unique_project_collaborator_role` | único `(project, user, work_role_type)` |
| `collaborator_currency_and_payment_together` | `(currency IS NULL AND agreed_payment IS NULL) OR (currency IS NOT NULL AND agreed_payment >= 0)` |

Reglas en `clean()`:

- La `currency` es **inmutable** si el acuerdo ya tiene pagos (`payments.exists()`); cambiarla
  descuadraría el histórico de `CollaboratorPayment`.
- El mismo usuario puede tener varios acuerdos en el mismo proyecto con **roles distintos**; lo que no
  puede repetirse es el trío `(project, user, work_role_type)`.

`Sprint.collaborators` apunta a este modelo, no a `User`: un colaborador solo puede participar en un
sprint si tiene un acuerdo vigente en el proyecto del tablero (ver `kanban`).

## `kanban`

### `Board`

Tablero de un proyecto. Un proyecto puede tener **uno o varios**.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `project` | FK → `Project` | `PROTECT`; `related_name="boards"` |
| `title` | `CharField(50)` | — |
| `description` | `CharField(255)` | — |
| `keycode` | `CharField(5)` | **único**, regex `^[A-Z]{2,5}$` |
| `last_number` | `PositiveIntegerField` | default `0`, `editable=False` |

`keycode` es el prefijo legible de las actividades (`KEYCODE-N`). `last_number` es el contador
**monótono** del tablero: se incrementa de forma atómica al crear una actividad y **no se edita a
mano**. Es un contador, no un `MAX(number)`: por eso los números de un tablero pueden tener huecos
(por ejemplo `PJK-003` seguido de `PJK-007`) cuando se borran actividades. Ese hueco es intencional:
los identificadores son estables y no se reutilizan.

### `Sprint`

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `board` | FK → `Board` | `PROTECT`; `related_name="sprints"` |
| `collaborators` | M2M → `CollaboratorWork` | tabla `kanban_sprint_collaborators`; `related_name="sprints"` |
| `title` | `CharField(50)` | — |
| `description` | `CharField(500)` | `blank=True`, default `""` |
| `open_at` | `DateTimeField` | nullable |
| `close_at` | `DateTimeField` | nullable |
| `estimated_start_at` | `DateField` | obligatorio |
| `estimated_finish_at` | `DateField` | obligatorio |

| Constraint | Definición |
| --- | --- |
| `kanban_sprint_estimated_dates_order` | `estimated_finish_at >= estimated_start_at` |
| `kanban_sprint_actual_dates_order` | `open_at IS NULL OR close_at IS NULL OR close_at >= open_at` |

Regla en la señal `validate_sprint_collaborators` (`m2m_changed` sobre `Sprint.collaborators.through`):
solo se pueden añadir acuerdos cuyo `project` sea **el proyecto del tablero**. Si llega un `pk_set` con
acuerdos de otro proyecto, se lanza `ValidationError` y no se añade ninguno.

El acuerdo (`CollaboratorWork`) vive a nivel de **proyecto** (evita re-registrar al colaborador en cada
sprint); el sprint solo elige **cuáles** de esos acuerdos participan. Un colaborador puede participar en
**parte** de un proyecto (un solo sprint) sin estar asignado al proyecto entero, pero siempre necesita un
`CollaboratorWork` de ese proyecto. Lo que la regla impide es participar **sin acuerdo**.

### `Col`

Columna del tablero, dentro de un sprint.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `sprint` | FK → `Sprint` | `PROTECT`; `related_name="cols"` |
| `name` | `CharField(20)` | — |
| `activity_limit` | `PositiveSmallIntegerField` | nullable; `>= 1` si no es `NULL` |
| `color` | `CharField(6)` | regex `^[0-9A-F]{6}$`; default `808080` |
| `position` | `PositiveSmallIntegerField` | orden dentro del sprint |
| `type` | `CharField(4)` | choices `todo` / `prog` / `revi` / `done` / `cust`; default `cust` |

| Constraint | Definición |
| --- | --- |
| `unique_col_position_per_sprint` | único `(sprint, position)` |
| `unique_col_name_per_sprint` | único `(sprint, name)` |
| `kanban_col_activity_limit_positive` | `activity_limit IS NULL OR activity_limit >= 1` |

`activity_limit` es el tope de actividades simultáneas en la columna (WIP limit); `NULL` significa sin
límite. `type` permite tratar columnas especiales (`done`) de forma distinta sin depender del nombre.

### `ActivityType`

Catálogo de tipos de actividad. Sembrado por migración (ver [Catálogos iniciales](#catálogos-iniciales)).

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `name` | `CharField(20)` | único |
| `color` | `CharField(6)` | regex `^[0-9A-F]{6}$` |
| `icon` | `CharField(32)` | — |

### `Activity`

Unidad de trabajo.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `col` | FK → `Col` | `PROTECT`, **nullable**; `related_name="activities"` |
| `sprint` | FK → `Sprint` | `PROTECT`; `related_name="activities"` |
| `activity_type` | FK → `ActivityType` | `PROTECT`; `related_name="activities"` |
| `user_assignee` | FK → `auth.User` | `PROTECT`, nullable; `related_name="activities_assignee"` |
| `user_creator` | FK → `auth.User` | `PROTECT`; `related_name="activities_creator"` |
| `user_reviewer` | FK → `auth.User` | `PROTECT`, nullable; `related_name="activities_review"` |
| `title` | `CharField(50)` | — |
| `description` | `TextField` | — |
| `position` | `PositiveSmallIntegerField` | orden dentro de la columna |
| `created_at` | `DateTimeField` | `auto_now_add` |
| `updated_at` | `DateTimeField` | `auto_now` |
| `estimated_hours` | `Decimal(5,2)` | nullable |
| `real_hours` | `Decimal(5,2)` | nullable |
| `is_internal` | `BooleanField` | default `False` |
| `number` | `PositiveIntegerField` | `editable=False` |

| Constraint | Definición |
| --- | --- |
| `kanban_activity_estimated_hours_non_negative` | `estimated_hours IS NULL OR estimated_hours >= 0` |
| `kanban_activity_real_hours_non_negative` | `real_hours IS NULL OR real_hours >= 0` |

**Regla central — backlog:** si `col` es `NULL`, la actividad está en el **backlog** del sprint. Cuando
se mueve al tablero se le asigna una columna. El `sprint` es obligatorio siempre: el backlog pertenece a
un sprint, no es un limbo global.

`clean()`: si hay columna, `col.sprint_id` debe coincidir con `sprint_id`; una actividad no puede estar
en una columna de otro sprint.

`save()` — numeración atómica: al crear (`self._state.adding`) con `number` vacío, dentro de
`transaction.atomic()` incrementa `Board.last_number` con `F("last_number") + 1` y asigna el valor
resultante a `Activity.number`. El identificador visible es `f"{board.keycode}-{number}"`. Esto evita
colisiones de numeración con escrituras concurrentes. `number` es `NOT NULL` pero **no es único a nivel
de base de datos**: la unicidad práctica la da el contador del tablero.

`number` es único **por tablero** (el contador `Board.last_number` es compartido por todos los sprints
del tablero), no por sprint. No hay `UniqueConstraint` sobre `number` porque exigiría desnormalizar un
FK `board` en `Activity` (hoy `board` solo se alcanza vía `sprint`); el contador atómico ya garantiza la
unicidad en la práctica, y un `UPDATE` manual fuera de `save()` es el único camino para duplicar.

### `ActivityHistory`

Registro de movimiento de una actividad entre columnas.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `activity` | FK → `Activity` | `PROTECT`; `related_name="history"` |
| `col` | FK → `Col` | `PROTECT`, **nullable** (`NULL` = movimiento al backlog) |
| `user` | FK → `auth.User` | `PROTECT` |
| `moved_at` | `DateTimeField` | `auto_now_add` |

Se crea desde `ActivityAdmin.save_model` cuando la actividad es nueva o cuando cambia `col`. Es
append-only: el inline del admin no permite añadir ni borrar, solo leer.

`__str__` muestra `Backlog` cuando `col` es `NULL`.

### `ActivityResponse`

Comentario de una actividad.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `activity` | FK → `Activity` | `PROTECT`; `related_name="responses"` |
| `user` | FK → `auth.User` | `PROTECT` |
| `content` | `CharField(500)` | — |
| `created_at` | `DateTimeField` | `auto_now_add` |
| `updated_at` | `DateTimeField` | `auto_now` |

## `balance`

### `PaymentMethod`

Catálogo de medios de pago. Sembrado por migración (ver [Catálogos iniciales](#catálogos-iniciales)).

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `name` | `CharField(20)` | único |

### `_Payment` (abstracto)

Base común de `CollaboratorPayment` y `TicketPayment`. **No genera tabla propia.**

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `payment_method` | FK → `PaymentMethod` | `PROTECT` |
| `paid_at` | `DateTimeField` | default `timezone.now` |
| `reference` | `CharField(20)` | `blank=True`, default `""` |
| `amount` | `money()` | `Decimal(10,2)` |
| `concept` | `CharField(40)` | — |

| Constraint | Definición |
| --- | --- |
| `%(app_label)s_%(class)s_amount_positive` | `amount > 0` |

El nombre del constraint se interpola por subclase:
`balance_collaboratorpayment_amount_positive` y `balance_ticketpayment_amount_positive`.

### `CollaboratorPayment`

Pago a un colaborador contra su acuerdo. **No pasa por tickets**: es dinero que sale, no que entra.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `payment_method` | FK → `PaymentMethod` | `PROTECT` |
| `paid_at` | `DateTimeField` | default `timezone.now` |
| `reference` | `CharField(20)` | `blank=True`, default `""` |
| `amount` | `money()` | `Decimal(10,2)` |
| `concept` | `CharField(40)` | — |
| `collaborator_work` | FK → `CollaboratorWork` | `PROTECT`; `related_name="payments"` |

| Constraint | Definición |
| --- | --- |
| `balance_collaboratorpayment_amount_positive` | `amount > 0` |

Los cinco primeros campos vienen de `_Payment`; solo `collaborator_work` es propio.

`CollaboratorWork.clean()` consulta `payments.exists()` para bloquear cambios de moneda, así que este
`related_name` es parte del contrato.

### `Ticket`

Cobro al cliente. Puede ser **puntual** (conceptos sueltos) o **recurrente** (conceptos generados desde
`RecurringCharge`).

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `project` | FK → `Project` | `PROTECT`, **nullable**; `related_name="tickets"` |
| `client` | FK → `auth.User` | `PROTECT`; `related_name="tickets"` |
| `currency` | FK → `Currency` | `PROTECT` |
| `created_at` | `DateTimeField` | `auto_now_add` |
| `due_at` | `DateField` | nullable |

**Propiedades calculadas (no son columnas):**

| Propiedad | Cálculo |
| --- | --- |
| `total` | `SUM(concepts.subtotal)`, o `Decimal("0.00")` si no hay conceptos |
| `paid_amount` | `SUM(payments.amount)`, o `Decimal("0.00")` si no hay pagos |
| `pending_balance` | `total - paid_amount` |

Reglas en `clean()`:

- Si hay `project`, el `client` debe estar en `project.clients`; un cliente no puede recibir un ticket de
  un proyecto al que no está asignado.
- La `currency` es **inmutable** si el ticket ya tiene conceptos o pagos.
- Un ticket **sin proyecto** es válido (cobro suelto); en ese caso no se valida la pertenencia del
  cliente.

### `TicketPayment`

Pago recibido contra un ticket.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `payment_method` | FK → `PaymentMethod` | `PROTECT` |
| `paid_at` | `DateTimeField` | default `timezone.now` |
| `reference` | `CharField(20)` | `blank=True`, default `""` |
| `amount` | `money()` | `Decimal(10,2)` |
| `concept` | `CharField(40)` | — |
| `ticket` | FK → `Ticket` | `PROTECT`; `related_name="payments"` |

| Constraint | Definición |
| --- | --- |
| `balance_ticketpayment_amount_positive` | `amount > 0` |

Los cinco primeros campos vienen de `_Payment`; solo `ticket` es propio.

Regla en `clean()` — **no sobrepagar**: si el ticket tiene conceptos, calcula
`pending = total - already_paid` (excluyendo el propio pago en edición) y rechaza `amount > pending`.
Si el ticket aún no tiene conceptos, no se valida el tope (no hay base de cálculo todavía).

### `ConceptType`

Catálogo de tipos de concepto. Sembrado por migración (ver [Catálogos iniciales](#catálogos-iniciales)).

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `name` | `CharField(50)` | único |

### `RecurringCharge`

Plantilla de cargo recurrente (hosting, dominio, mantenimiento mensual…). Alimenta los
`TicketConcept` de los tickets.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `client` | FK → `auth.User` | `PROTECT`; `related_name="recurring_charges"` |
| `project` | FK → `Project` | `PROTECT`, nullable; `related_name="recurring_charges"` |
| `concept_type` | FK → `ConceptType` | `PROTECT` |
| `currency` | FK → `Currency` | `PROTECT` |
| `concept` | `CharField(50)` | — |
| `amount` | `money()` | `Decimal(10,2)` |
| `interval` | `PositiveSmallIntegerField` | choices `1` (mensual) / `6` (semestral) / `12` (anual) |
| `next_due_at` | `DateField` | columna **NOT NULL**; `blank=True` para el admin, y `save()` la rellena |
| `is_active` | `BooleanField` | default `True` |

| Constraint | Definición |
| --- | --- |
| `balance_recurringcharge_amount_positive` | `amount > 0` |

`save()`: al **crear** (`self._state.adding`), si `next_due_at` es `None` lo calcula como
`timezone.localdate() + relativedelta(months=interval)`. Al actualizar no se recalcula: cambiarlo
después es responsabilidad de quien edita. Como la columna es `NOT NULL`, poner `next_due_at = None`
sobre una instancia existente falla en la base de datos.

Reglas en `clean()`:

- Si hay `project`, el `client` debe estar en `project.clients` (misma regla que `Ticket`).
- La `currency` es **inmutable** si el cargo ya generó tickets (`concepts.exists()`).

`is_active=False` es la forma de **pausar** un cargo sin borrarlo, preservando el histórico.

### `TicketConcept`

Línea de detalle de un ticket.

| Campo | Tipo | Restricciones |
| --- | --- | --- |
| `id` | `BigAutoField` | PK |
| `ticket` | FK → `Ticket` | `PROTECT`; `related_name="concepts"` |
| `concept_type` | FK → `ConceptType` | `PROTECT` |
| `recurring_charge` | FK → `RecurringCharge` | `PROTECT`, nullable; `related_name="concepts"` |
| `subtotal` | `money()` | `Decimal(10,2)` |
| `concept` | `CharField(50)` | — |
| `period_start` | `DateField` | nullable |

| Constraint | Definición |
| --- | --- |
| `balance_ticketconcept_subtotal_non_negative` | `subtotal >= 0` |
| `unique_charge_period` | único `(recurring_charge, period_start)` |
| `charge_and_period_together` | `(recurring_charge IS NULL AND period_start IS NULL) OR (recurring_charge IS NOT NULL AND period_start IS NOT NULL)` |

`unique_charge_period` es la protección contra **doble cobro**: un mismo cargo recurrente no puede
facturarse dos veces para el mismo `period_start`. `charge_and_period_together` evita periodos huérfanos
o cargos sin periodo.

Reglas en `clean()` cuando hay `recurring_charge`: el cargo debe coincidir con el ticket en `client`,
`currency` y `project`. Si algo no coincide, se acumulan todos los errores bajo `recurring_charge` en vez
de fallar en el primero.

Un concepto **sin** `recurring_charge` es un cobro puntual (desarrollo, asesoramiento, mantenimiento
suelto).

## Catálogos iniciales

Los catálogos **no** usan `choices`: son tablas normales y editables desde el admin. Una migración de
datos siembra los valores iniciales con `get_or_create`, así que no son un contrato del esquema.

| Catálogo | Migración | Modelo del que depende |
| --- | --- | --- |
| Tipos de contacto | `account/0002_seed_contact_types.py` | `account.ContactType` |
| Monedas | `currency/0002_seed_currencies.py` | `currency.Currency` |
| Estados y roles | `core/0002_seed_catalogs.py` | `core.ProjectStatus`, `core.WorkRoleType` |
| Tipos de actividad | `kanban/0002_seed_activity_types.py` | `kanban.ActivityType` |
| Medios de pago y tipos de concepto | `balance/0002_seed_catalogs.py` | `balance.PaymentMethod`, `balance.ConceptType` |

Los valores concretos se consultan en la migración correspondiente; duplicarlos aquí los volvería una
fuente de verdad paralela que se desincroniza en cuanto alguien edite el catálogo desde el admin.

## Reglas de negocio transversales

| Regla | Dónde se aplica | Qué protege |
| --- | --- | --- |
| `col = NULL` ⇒ actividad en backlog | `Activity.col` nullable | Backlog explícito por sprint, sin columna fantasma |
| La columna debe ser del mismo sprint | `Activity.clean()` | Actividades en tableros incoherentes |
| Numeración `KEYCODE-N` atómica | `Activity.save()` + `Board.last_number` | Colisiones de numeración concurrentes |
| Un proyecto tiene uno o varios tableros | `Board.project` | Modelo multi-tablero |
| Colaborador de sprint debe tener acuerdo en el proyecto | señal `validate_sprint_collaborators` | Colaboradores sin acuerdo, pagos sin contrato |
| Cliente de ticket/cargo debe estar en `project.clients` | `Ticket.clean()`, `RecurringCharge.clean()` | Cobros a quien no es cliente del proyecto |
| Moneda inmutable con histórico | `CollaboratorWork.clean()`, `Ticket.clean()`, `RecurringCharge.clean()` | Descuadres contables |
| No sobrepagar un ticket | `TicketPayment.clean()` | Saldos negativos |
| No doble cobro del mismo periodo | constraint `unique_charge_period` | Facturación duplicada |
| Montos positivos en pagos/cargos, no negativos en subtotales/presupuestos | constraints `*_amount_positive`, `*_subtotal_non_negative`, `project_currency_and_budget_together` | Importes inválidos |
| Moneda y monto van juntos | `project_currency_and_budget_together`, `collaborator_currency_and_payment_together` | Presupuestos/acuerdos a medias |
| Historial append-only | `ActivityHistory` + inline del admin | Auditoría de movimientos |
| `PROTECT` en todo lo financiero/operativo | `on_delete` de todos los FK del dominio | Pérdida silenciosa de histórico |

## Referencias

- [`backend/apps/account/models.py`](../../backend/apps/account/models.py)
- [`backend/apps/currency/models.py`](../../backend/apps/currency/models.py)
- [`backend/apps/core/models.py`](../../backend/apps/core/models.py)
- [`backend/apps/kanban/models.py`](../../backend/apps/kanban/models.py)
- [`backend/apps/balance/models.py`](../../backend/apps/balance/models.py)
- [`backend/project/settings.py`](../../backend/project/settings.py)
- Diagrama: [`diagram.drawio`](diagram.drawio)
