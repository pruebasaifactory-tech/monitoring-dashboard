# Sistema Digital de Turnos y Notificaciones

## 🚀 Inicio Rápido
1. Ejecuta `./run.sh` en Linux/Mac o `run.bat` en Windows.
2. Prerrequisito único: [Docker Desktop](https://www.docker.com/products/docker-desktop/).
3. Tiempo estimado del primer arranque: ~3-4 minutos (incluye construcción de imágenes y despliegue de Postgres).
4. Servicios expuestos: API `http://localhost:8000`, Dashboard React `http://localhost:3000`, Panel Vue `http://localhost:8080`, Postgres `localhost:5432`.
5. Resultado esperado: contenedores saludables (`docker compose ps`), API FastAPI con Swagger disponible y base de datos inicial lista.

## 1. Visión General
Este proyecto implementa una plataforma moderna para la gestión de turnos físicos con notificaciones automatizadas vía Telegram. La solución sincroniza el sistema legado de tickets con canales digitales, aplica reglas de negocio RN-01 a RN-05 y mantiene trazabilidad completa mediante auditorías en PostgreSQL. El objetivo del MVP es ofrecer visibilidad en tiempo real, canales de comunicación confiables y controles administrativos claros.

## 2. Arquitectura de Referencia
- **Capa de Presentación:** Dashboard React para monitoreo y panel Vue para administración.
- **Capa de Negocio:** API FastAPI que orquesta tickets, clientes y notificaciones.
- **Capa de Datos:** PostgreSQL (base principal) y esquema adicional para auditoría.
- **Integraciones:** Bot de Telegram y sistema físico de turnos como fuente de eventos.
- **Infraestructura:** Docker + Docker Compose para despliegue reproducible; scripts `run.sh` / `run.bat` para un click.

## 3. Entidades Principales
1. **TICKET:** Estado del turno, relación con sucursal y servicio.
2. **CLIENTE:** Datos del ciudadano, teléfono opcional y chat de Telegram.
3. **NOTIFICACION:** Tipos (confirmación, proximidad, turno actual), control de intentos y mensajería.
4. **AUDITORIA_LOG:** Historial estructurado de cambios, previo/posterior con usuario responsable.
5. **SUCURSAL:** Catálogo de oficinas físicas habilitadas.
6. **SERVICIO:** Catálogo de trámites con tiempo promedio.
Estas entidades se implementan en SQLAlchemy respetando claves foráneas y restricciones temporales.

## 4. Tecnologías
- Python 3.11 + FastAPI + SQLAlchemy + Pydantic.
- PostgreSQL 15 para datos operativos y de auditoría.
- React 18 con Vite para el dashboard en tiempo real.
- Vue 3 + Element Plus para la consola administrativa.
- Docker y Docker Compose para ejecución consistente en cualquier entorno.

## 5. Estructura del Proyecto
```
/README.md
/backend
  /app
    database.py
    models.py
    __init__.py
  requirements.txt
/frontend
  package.json
/admin
  package.json
/docker-compose.yml
/Dockerfile
/run.sh
/run.bat
```
Cada carpeta evolucionará con más módulos (APIs, servicios, componentes) en iteraciones posteriores.

## 6. Configuración y Variables
Crea un archivo `.env` basado en los valores de ejemplo:
```
POSTGRES_USER=tickets
POSTGRES_PASSWORD=tickets123
POSTGRES_DB=tickets
POSTGRES_HOST=db
POSTGRES_PORT=5432
PRIMARY_DATABASE_URL=postgresql+psycopg2://tickets:tickets123@db:5432/tickets
AUDIT_DATABASE_URL=postgresql+psycopg2://tickets:tickets123@db:5432/tickets
TELEGRAM_BOT_TOKEN=REEMPLAZAR
```
> Nota: Para el MVP ambos esquemas comparten la misma instancia; posteriormente se podrá separar físicamente.

## 7. Pasos de Instalación Manual (opcional)
1. Instala Python 3.11 y Node.js 20 si deseas ejecutar servicios fuera de Docker.
2. `python3 -m venv .venv && source .venv/bin/activate`.
3. `pip install -r backend/requirements.txt`.
4. `cd frontend && npm install`.
5. `cd ../admin && npm install`.
6. Ejecuta Postgres local (`docker run ...`) o usa la instancia de docker-compose.

## 8. Uso Operativo
- `docker compose up db` levanta solo la base de datos para desarrollos backend.
- `docker compose up --build` inicia todos los servicios definidos (se irán adicionando en siguientes iteraciones).
- Visita `http://localhost:8000/docs` para explorar la API (cuando se implemente el main FastAPI en la siguiente fase).
- React y Vue contarán con servidores dev (`npm run dev`) y builds productivos (`npm run build`).

## 9. Reglas de Negocio (RN)
- **RN-01:** Teléfono opcional; si se proporciona, debe poder recibir notificaciones.
- **RN-02:** Solo números nacionales de 9 dígitos.
- **RN-03:** Hasta 3 intentos de envío por notificación.
- **RN-04:** Fallback a ticket físico cuando fallan las notificaciones.
- **RN-05:** Un mensaje por tipo/ticket para evitar spam.
Estas reglas guían los servicios que se implementarán en los siguientes ítems del plan iterativo.

## 10. Roadmap de Implementación
1. **Item 1 (Actual):** Estructura base, dependencias, modelos y Postgres.
2. **Item 2:** Endpoints para tickets y clientes + validaciones.
3. **Item 3:** Servicio de notificaciones con Telegram y control de reintentos.
4. **Item 4:** Auditoría transversal y fallback físico.
5. **Item 5:** Dashboard React con métricas y colas.
6. **Item 6:** Panel Vue para configuración.
7. **Item 7:** Autenticación/Autorización JWT.
8. **Item 8:** Dockerización completa multi-servicio y despliegue.

## 11. Guía de Contribución
- Usa ramas feature/* para cambios significativos.
- Ejecuta `docker compose ps` tras `run.sh` para verificar estado.
- Documenta nuevas variables en `.env.example` (se añadirá en el item correspondiente).

## 12. Resolución de Problemas
- **Docker no inicia:** verifica que Docker Desktop esté encendido y reinicia `run.sh`.
- **Puerto en uso:** ajusta los puertos expuestos en `docker-compose.yml` si hay colisiones.
- **Dependencias Python:** eliminar `.venv` y reinstalar requirements.
- **Migraciones:** se integrará Alembic en iteraciones posteriores; por ahora los modelos definen el esquema.

## 13. Licencia y Contacto
Proyecto interno para modernización de turnos. Compartir dudas con el equipo de arquitectura o abrir issues en el repositorio corporativo.
