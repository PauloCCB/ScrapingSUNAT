# Guía: Scraping Automático de Tipo de Cambio en Railway con FastAPI

## ¿Qué vamos a hacer?

Configurar tu backend de FastAPI en Railway para que ejecute automáticamente el scraping de tipo de cambio de SUNAT todos los días a las 5:00 AM y guarde los datos en tu base de datos.

---

## Ventajas de esta solución

✅ **Simple:** Todo en tu backend actual, sin servicios externos
✅ **Gratis/Barato:** ~$5/mes en Railway (vs $0 si ya tienes el backend)
✅ **Fácil debugging:** Logs directos en Railway
✅ **Control total:** Código en tu repositorio
✅ **Playwright funciona:** Railway soporta Playwright sin configuración especial

---

## PASO 1: Preparar dependencias

### 1.1 Actualizar `requirements.txt`

Agrega estas dependencias a tu archivo `requirements.txt`:

```txt
fastapi
uvicorn[standard]
playwright
apscheduler
sqlalchemy
psycopg2-binary  # o pymysql si usas MySQL
python-dotenv
pytz  # para manejar zonas horarias
```

### 1.2 Instalar localmente (para probar)

```bash
pip install -r requirements.txt
playwright install chromium
```

---

## PASO 2: Crear el módulo de scraping

### 2.1 Crear archivo `scraper.py`

```python
# scraper.py
from playwright.sync_api import sync_playwright
from datetime import datetime

URL_SUNAT = "https://e-consulta.sunat.gob.pe/cl-at-ittipcam/tcS01Alias"

def obtener_tipo_cambio_sunat():
    """
    Obtiene el tipo de cambio del día actual desde SUNAT usando Playwright

    Returns:
        dict: {'fecha': '2025-10-03T05:00:00.000Z', 'dia': '3', 'compra': '3.479', 'venta': '3.485'}
        None: Si hay algún error
    """
    try:
        print(f"🔍 Iniciando scraping de SUNAT - {datetime.now()}")

        with sync_playwright() as p:
            # Lanzar navegador
            browser = p.chromium.launch(
                headless=True,
                args=['--no-sandbox', '--disable-dev-shm-usage']
            )

            page = browser.new_page()
            page.goto(URL_SUNAT, timeout=30000)

            # Esperar a que cargue la página
            page.wait_for_load_state('networkidle')
            page.wait_for_selector('td.today', timeout=10000)

            # Localizar elemento del día actual
            today_element = page.locator('td.today')
            today_element.wait_for()

            # Extraer datos
            dia = today_element.locator('div.date').inner_text()

            compra_text = today_element.locator('div.normal-all-day').inner_text()
            compra_valor = compra_text.replace('Compra', '').strip()

            venta_text = today_element.locator('div.pap-all-day').inner_text()
            venta_valor = venta_text.replace('Venta', '').strip()

            fecha = today_element.get_attribute('data-date')

            browser.close()

            datos = {
                'fecha': fecha,
                'dia': dia,
                'compra': compra_valor,
                'venta': venta_valor
            }

            print(f"✅ Datos obtenidos exitosamente: {datos}")
            return datos

    except Exception as e:
        print(f"❌ Error al obtener tipo de cambio: {e}")
        import traceback
        traceback.print_exc()
        return None
```

---

## PASO 3: Crear el módulo de base de datos

### 3.1 Crear archivo `database.py`

```python
# database.py
from sqlalchemy import create_engine, Column, Integer, String, DECIMAL, TIMESTAMP, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

# Obtener URL de la base de datos desde variable de entorno
DATABASE_URL = os.getenv("DATABASE_URL")

# Crear engine
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Modelo de la tabla
class TipoCambio(Base):
    __tablename__ = "tipo_cambio"

    id = Column(Integer, primary_key=True, index=True)
    fecha = Column(TIMESTAMP, unique=True, nullable=False)
    dia = Column(String(10))
    compra = Column(DECIMAL(10, 3))
    venta = Column(DECIMAL(10, 3))
    created_at = Column(TIMESTAMP, default=datetime.utcnow)

# Crear tabla si no existe
def crear_tabla():
    """Crea la tabla en la base de datos si no existe"""
    Base.metadata.create_all(bind=engine)
    print("✅ Tabla 'tipo_cambio' verificada/creada")

# Función para guardar datos
def guardar_tipo_cambio(datos: dict):
    """
    Guarda el tipo de cambio en la base de datos

    Args:
        datos: {'fecha': '...', 'dia': '...', 'compra': '...', 'venta': '...'}

    Returns:
        bool: True si se guardó correctamente, False si hubo error
    """
    try:
        db = SessionLocal()

        # Usar UPSERT (INSERT ... ON CONFLICT)
        query = text("""
            INSERT INTO tipo_cambio (fecha, dia, compra, venta)
            VALUES (:fecha, :dia, :compra, :venta)
            ON CONFLICT (fecha) DO UPDATE
            SET compra = EXCLUDED.compra,
                venta = EXCLUDED.venta,
                dia = EXCLUDED.dia
        """)

        db.execute(query, datos)
        db.commit()
        db.close()

        print(f"💾 Tipo de cambio guardado en BD: {datos}")
        return True

    except Exception as e:
        print(f"❌ Error al guardar en BD: {e}")
        import traceback
        traceback.print_exc()
        return False

# Función para obtener el último tipo de cambio
def obtener_ultimo_tipo_cambio():
    """Obtiene el último tipo de cambio guardado"""
    try:
        db = SessionLocal()
        resultado = db.query(TipoCambio).order_by(TipoCambio.created_at.desc()).first()
        db.close()
        return resultado
    except Exception as e:
        print(f"❌ Error al obtener último tipo de cambio: {e}")
        return None
```

---

## PASO 4: Crear el scheduler

### 4.1 Crear archivo `scheduler.py`

```python
# scheduler.py
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from pytz import timezone
from scraper import obtener_tipo_cambio_sunat
from database import guardar_tipo_cambio

# Zona horaria de Perú
PERU_TZ = timezone('America/Lima')

def tarea_tipo_cambio():
    """
    Tarea que se ejecuta diariamente para obtener y guardar el tipo de cambio
    """
    print("🚀 Ejecutando tarea programada: obtener tipo de cambio")

    # Obtener datos de SUNAT
    datos = obtener_tipo_cambio_sunat()

    if datos:
        # Guardar en base de datos
        guardado = guardar_tipo_cambio(datos)

        if guardado:
            print("✅ Tarea completada exitosamente")
        else:
            print("⚠️ Datos obtenidos pero no se pudieron guardar")
    else:
        print("⚠️ No se pudieron obtener los datos de SUNAT")

# Crear scheduler
scheduler = BackgroundScheduler(timezone=PERU_TZ)

def iniciar_scheduler():
    """Inicia el scheduler con la tarea programada"""

    # Programar tarea para las 5:00 AM todos los días (hora Perú)
    scheduler.add_job(
        tarea_tipo_cambio,
        trigger=CronTrigger(hour=5, minute=0, timezone=PERU_TZ),
        id='tipo_cambio_diario',
        name='Obtener tipo de cambio SUNAT a las 5 AM',
        replace_existing=True
    )

    scheduler.start()
    print("⏰ Scheduler iniciado - Tarea programada para las 5:00 AM (Perú)")

    # Mostrar próximas ejecuciones
    jobs = scheduler.get_jobs()
    for job in jobs:
        print(f"   📅 Próxima ejecución: {job.next_run_time}")

def detener_scheduler():
    """Detiene el scheduler"""
    scheduler.shutdown()
    print("⏰ Scheduler detenido")
```

---

## PASO 5: Integrar con FastAPI

### 5.1 Actualizar tu `main.py`

```python
# main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from datetime import datetime

# Importar módulos creados
from database import crear_tabla, guardar_tipo_cambio, obtener_ultimo_tipo_cambio, SessionLocal, TipoCambio
from scraper import obtener_tipo_cambio_sunat
from scheduler import iniciar_scheduler, detener_scheduler

# Lifecycle events con lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀 Iniciando aplicación...")
    crear_tabla()  # Crear tabla si no existe
    iniciar_scheduler()  # Iniciar scheduler
    yield
    # Shutdown
    print("🛑 Deteniendo aplicación...")
    detener_scheduler()

# Crear app FastAPI
app = FastAPI(
    title="API Tipo de Cambio SUNAT",
    description="API para obtener y consultar tipos de cambio de SUNAT",
    version="1.0.0",
    lifespan=lifespan
)

# CORS (ajusta según tus necesidades)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== ENDPOINTS ====================

@app.get("/")
def root():
    """Endpoint raíz"""
    return {
        "message": "API de Tipo de Cambio SUNAT",
        "version": "1.0.0",
        "endpoints": {
            "manual": "/tipo-cambio/manual",
            "ultimo": "/tipo-cambio/ultimo",
            "historial": "/tipo-cambio/historial"
        }
    }

@app.post("/tipo-cambio/manual")
def ejecutar_scraping_manual():
    """
    Ejecuta el scraping manualmente (sin esperar la hora programada)
    Útil para testing o ejecuciones bajo demanda
    """
    print("📍 Ejecución manual solicitada")

    # Obtener datos
    datos = obtener_tipo_cambio_sunat()

    if not datos:
        raise HTTPException(
            status_code=500,
            detail="No se pudo obtener el tipo de cambio de SUNAT"
        )

    # Guardar en BD
    guardado = guardar_tipo_cambio(datos)

    if not guardado:
        raise HTTPException(
            status_code=500,
            detail="No se pudo guardar el tipo de cambio en la base de datos"
        )

    return {
        "success": True,
        "message": "Tipo de cambio obtenido y guardado exitosamente",
        "data": datos
    }

@app.get("/tipo-cambio/ultimo")
def obtener_ultimo():
    """Obtiene el último tipo de cambio guardado en la base de datos"""
    resultado = obtener_ultimo_tipo_cambio()

    if not resultado:
        raise HTTPException(
            status_code=404,
            detail="No hay datos de tipo de cambio en la base de datos"
        )

    return {
        "fecha": resultado.fecha.isoformat() if resultado.fecha else None,
        "dia": resultado.dia,
        "compra": float(resultado.compra),
        "venta": float(resultado.venta),
        "created_at": resultado.created_at.isoformat() if resultado.created_at else None
    }

@app.get("/tipo-cambio/historial")
def obtener_historial(limit: int = 30):
    """
    Obtiene el historial de tipos de cambio

    Args:
        limit: Cantidad de registros a retornar (default: 30)
    """
    if limit > 100:
        limit = 100  # Máximo 100 registros

    db = SessionLocal()
    resultados = db.query(TipoCambio).order_by(
        TipoCambio.fecha.desc()
    ).limit(limit).all()
    db.close()

    return [
        {
            "fecha": r.fecha.isoformat() if r.fecha else None,
            "dia": r.dia,
            "compra": float(r.compra),
            "venta": float(r.venta),
            "created_at": r.created_at.isoformat() if r.created_at else None
        }
        for r in resultados
    ]

@app.get("/tipo-cambio/fecha/{fecha}")
def obtener_por_fecha(fecha: str):
    """
    Obtiene el tipo de cambio de una fecha específica

    Args:
        fecha: Fecha en formato YYYY-MM-DD (ejemplo: 2025-10-03)
    """
    try:
        fecha_obj = datetime.fromisoformat(fecha)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Formato de fecha inválido. Use YYYY-MM-DD"
        )

    db = SessionLocal()
    resultado = db.query(TipoCambio).filter(
        TipoCambio.fecha.cast(Date) == fecha_obj.date()
    ).first()
    db.close()

    if not resultado:
        raise HTTPException(
            status_code=404,
            detail=f"No hay tipo de cambio para la fecha {fecha}"
        )

    return {
        "fecha": resultado.fecha.isoformat(),
        "dia": resultado.dia,
        "compra": float(resultado.compra),
        "venta": float(resultado.venta)
    }

@app.get("/health")
def health_check():
    """Health check para monitoreo"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }
```

---

## PASO 6: Configurar Railway para Playwright

### 6.1 Crear archivo `railway.json` (opcional pero recomendado)

```json
{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "NIXPACKS"
  },
  "deploy": {
    "startCommand": "bash start.sh",
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 10
  }
}
```

### 6.2 Crear archivo `start.sh`

```bash
#!/bin/bash

# Instalar Playwright y Chromium
echo "📦 Instalando Playwright Chromium..."
playwright install chromium
playwright install-deps chromium

# Iniciar FastAPI
echo "🚀 Iniciando servidor FastAPI..."
uvicorn main:app --host 0.0.0.0 --port $PORT
```

### 6.3 Dar permisos de ejecución (en tu máquina local)

```bash
chmod +x start.sh
```

---

## PASO 7: Variables de entorno en Railway

En tu proyecto de Railway, configura estas variables:

| Variable | Valor | Descripción |
|----------|-------|-------------|
| `DATABASE_URL` | `postgresql://user:pass@host:5432/dbname` | URL de tu base de datos |
| `TZ` | `America/Lima` | Zona horaria de Perú |
| `PYTHONUNBUFFERED` | `1` | Para ver logs en tiempo real |

### Cómo configurar en Railway:

1. Ve a tu proyecto en Railway
2. Click en **"Variables"**
3. Agrega cada variable
4. Click en **"Deploy"** para aplicar cambios

---

## PASO 8: Estructura final del proyecto

Tu proyecto debería tener esta estructura:

```
tu-backend/
├── main.py              # FastAPI app principal
├── scraper.py           # Lógica de scraping
├── database.py          # Modelos y funciones de BD
├── scheduler.py         # Configuración del scheduler
├── requirements.txt     # Dependencias
├── start.sh            # Script de inicio
├── railway.json        # Configuración de Railway (opcional)
├── .env                # Variables locales (no subir a git)
└── .gitignore          # Ignorar .env
```

---

## PASO 9: Deploy a Railway

### 9.1 Commit y push

```bash
git add .
git commit -m "feat: agregar scraping automático de tipo de cambio SUNAT"
git push origin main
```

### 9.2 Railway desplegará automáticamente

Verás en los logs:

```
📦 Instalando Playwright Chromium...
✅ Tabla 'tipo_cambio' verificada/creada
⏰ Scheduler iniciado - Tarea programada para las 5:00 AM (Perú)
   📅 Próxima ejecución: 2025-10-04 05:00:00-05:00
🚀 Iniciando servidor FastAPI...
INFO:     Application startup complete.
```

---

## PASO 10: Probar la implementación

### 10.1 Probar ejecución manual

```bash
curl -X POST https://tu-app.railway.app/tipo-cambio/manual
```

Respuesta esperada:
```json
{
  "success": true,
  "message": "Tipo de cambio obtenido y guardado exitosamente",
  "data": {
    "fecha": "2025-10-03T05:00:00.000Z",
    "dia": "3",
    "compra": "3.479",
    "venta": "3.485"
  }
}
```

### 10.2 Consultar último tipo de cambio

```bash
curl https://tu-app.railway.app/tipo-cambio/ultimo
```

### 10.3 Ver historial

```bash
curl https://tu-app.railway.app/tipo-cambio/historial?limit=10
```

---

## PASO 11: Monitoreo y logs

### Ver logs en Railway:

1. Ve a tu proyecto en Railway
2. Click en **"Deployments"**
3. Selecciona el deployment activo
4. Click en **"View Logs"**

### Logs que verás cada día a las 5:00 AM:

```
🚀 Ejecutando tarea programada: obtener tipo de cambio
🔍 Iniciando scraping de SUNAT - 2025-10-03 05:00:00
✅ Datos obtenidos exitosamente: {'fecha': '2025-10-03T05:00:00.000Z', ...}
💾 Tipo de cambio guardado en BD: {'fecha': '2025-10-03T05:00:00.000Z', ...}
✅ Tarea completada exitosamente
```

---

## Troubleshooting

### Error: "playwright: command not found"
**Solución:** Asegúrate de que `start.sh` tiene permisos de ejecución y está siendo ejecutado

### Error: "Timeout waiting for selector"
**Solución:** La página de SUNAT puede estar lenta, aumenta el timeout:
```python
page.wait_for_selector('td.today', timeout=20000)  # 20 segundos
```

### Error: "Database connection failed"
**Solución:** Verifica que `DATABASE_URL` esté correctamente configurada en Railway

### El scheduler no ejecuta la tarea
**Solución:**
- Verifica que `TZ=America/Lima` esté configurado
- Chequea los logs para ver si el scheduler se inició correctamente
- Usa `POST /tipo-cambio/manual` para probar sin esperar

### Railway se queda sin memoria
**Solución:** Playwright consume ~500MB de RAM, asegúrate de tener al menos 1GB en Railway

---

## Costos Estimados

- **Railway:**
  - Plan Hobby: $5/mes (500 horas de ejecución)
  - Plan Pro: $20/mes (ilimitado)
  - Si tu backend ya está en Railway: **$0 adicional**

- **Base de datos:**
  - Si usas Railway Postgres: $5/mes
  - Si usas Supabase: Gratis
  - Si usas tu propia BD: $0

**Total: $0-10/mes** (vs $0.35/mes de Lambda pero mucho más simple)

---

## Mejoras opcionales

### 1. Agregar notificaciones por email/Slack cuando falla

```python
def tarea_tipo_cambio():
    datos = obtener_tipo_cambio_sunat()
    if not datos:
        # Enviar notificación de error
        enviar_alerta_error()
```

### 2. Agregar retry automático

```python
from tenacity import retry, stop_after_attempt, wait_fixed

@retry(stop=stop_after_attempt(3), wait=wait_fixed(10))
def obtener_tipo_cambio_sunat():
    # ... código de scraping
```

### 3. Agregar endpoint para ver estado del scheduler

```python
@app.get("/scheduler/status")
def scheduler_status():
    jobs = scheduler.get_jobs()
    return [{
        "id": job.id,
        "name": job.name,
        "next_run": job.next_run_time.isoformat() if job.next_run_time else None
    } for job in jobs]
```

---

## Resumen

✅ Scraping automático todos los días a las 5:00 AM
✅ Datos guardados automáticamente en tu BD
✅ API para consultar datos históricos
✅ Ejecución manual disponible para testing
✅ Todo en tu backend actual (Railway)
✅ Sin necesidad de AWS Lambda ni Docker
✅ Fácil de mantener y debuggear

**¿Necesitas ayuda implementando esto en tu proyecto? ¡Pregúntame!**
