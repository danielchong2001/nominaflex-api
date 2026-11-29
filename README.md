# NominaFlex · API (nominaflex-api)

Esta es la API REST de NominaFlex, hecha con FastAPI, SQLAlchemy y PostgreSQL. Guarda los empleados, las marcaciones, las vacaciones y las planillas en `api-db`.

La API no maneja contraseñas: la WebApp valida al usuario y luego le pide a la API un token para hacer las demás peticiones. El despliegue de todo el sistema está en el repositorio `nominaflex-Script`.

## Cómo funciona el acceso

1. La WebApp valida la contraseña del usuario y llama a `POST /auth/token`.
2. La API devuelve un token que dura 30 minutos y lleva el usuario y su nivel (operador o administrador).
3. Las demás peticiones envían ese token.

Si el token falta o venció, la API responde 401. Si el nivel no alcanza, responde 403.

## Endpoints

| Endpoint | Nivel | Caso de uso |
|---|---|---|
| `POST /auth/token` | — | CU-01 Iniciar sesión |
| `POST /employees` | Operador | CU-04 Registrar empleado |
| `PUT /employees/{id}` | Administrador | CU-05 Editar empleado |
| `GET /employees`, `GET /employees/{id}` | Operador | CU-06 Consultar expedientes |
| `POST /attendance/check-in`, `POST /attendance/check-out` | Operador | CU-07 Registrar entrada / salida |
| `GET /attendance` | Operador | CU-08 Consultar marcaciones |
| `GET /employees/{id}/vacations` | Operador | CU-09 Consultar saldo de vacaciones |
| `POST /employees/{id}/vacations` | Administrador | CU-10 Registrar vacaciones tomadas |
| `POST /payroll` | Administrador | CU-11 Generar planilla |
| `GET /payroll`, `GET /payroll/{id}` | Administrador | CU-12 Consultar detalle de planilla |

## Reglas de cálculo

- **Vacaciones:** se gana un día por cada 11 días de servicio contados desde la fecha de ingreso. No se pueden registrar más días de los disponibles ni periodos que se crucen con otros ya registrados.
- **Planilla:** es mensual (periodo AAAA-MM) y solo se puede generar una vez por periodo. Incluye a los empleados activos. A cada salario bruto le descontamos Seguro Social (9.75 %) y Seguro Educativo (1.25 %) para obtener el neto.

## Pruebas

```bash
pip install -r requirements-dev.txt
pytest
```

Las pruebas usan SQLite en memoria, así que no hace falta tener PostgreSQL.