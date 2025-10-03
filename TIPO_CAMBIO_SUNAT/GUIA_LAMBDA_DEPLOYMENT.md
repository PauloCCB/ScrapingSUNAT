# Guía: Ejecutar Script de Tipo de Cambio en AWS Lambda

## ¿Qué vamos a hacer?

Vamos a configurar una función en AWS Lambda que se ejecute automáticamente todos los días a las 5:00 AM (hora Perú) para obtener el tipo de cambio de SUNAT y guardarlo en una base de datos.

---

## Problema con Playwright en Lambda

**IMPORTANTE:** Playwright NO funciona directamente en AWS Lambda porque necesita un navegador completo (Chromium), lo cual consume muchos recursos.

### Soluciones disponibles:

#### Opción 1: Usar una API de Web Scraping (RECOMENDADO para estudiantes)
- Servicios como ScrapingBee, Browserless, o Bright Data
- Más fácil de configurar
- Tiene costo mensual (planes desde $49/mes)

#### Opción 2: Usar requests + BeautifulSoup (MEJOR OPCIÓN GRATUITA)
- Cambiar el código para usar requests en lugar de Playwright
- No requiere navegador
- Funciona perfecto en Lambda
- **Esta es la opción que vamos a usar**

#### Opción 3: Usar AWS Lambda con contenedor Docker (AVANZADO)
- Más complejo de configurar
- Requiere conocimientos de Docker
- Funciona pero es más lento y costoso

---

## Pasos para Implementar (Opción 2 - Recomendada)

### PASO 1: Modificar el código para que funcione en Lambda

Necesitamos cambiar de Playwright a requests + BeautifulSoup:

```python
# lambda_function.py
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import psycopg2  # Para PostgreSQL (o pymysql para MySQL)
import os

URL = "https://e-consulta.sunat.gob.pe/cl-at-ittipcam/tcS01Alias"

def obtener_tipo_cambio_sunat():
    try:
        # Hacer request HTTP
        response = requests.get(URL, timeout=10)
        response.raise_for_status()

        # Parsear HTML
        soup = BeautifulSoup(response.content, 'html.parser')

        # Buscar el elemento con clase 'today'
        today_element = soup.find('td', class_='today')

        if not today_element:
            return None

        # Extraer datos
        dia = today_element.find('div', class_='date').text.strip()
        fecha = today_element.get('data-date')

        # Extraer compra
        compra_div = today_element.find('div', class_='normal-all-day')
        compra_valor = compra_div.text.replace('Compra', '').strip()

        # Extraer venta
        venta_div = today_element.find('div', class_='pap-all-day')
        venta_valor = venta_div.text.replace('Venta', '').strip()

        return {
            'fecha': fecha,
            'dia': dia,
            'compra': compra_valor,
            'venta': venta_valor
        }
    except Exception as e:
        print(f"Error al obtener tipo de cambio: {e}")
        return None

def guardar_en_base_datos(datos):
    """
    Guarda los datos en la base de datos
    """
    try:
        # Obtener credenciales desde variables de entorno
        conn = psycopg2.connect(
            host=os.environ['DB_HOST'],
            database=os.environ['DB_NAME'],
            user=os.environ['DB_USER'],
            password=os.environ['DB_PASSWORD'],
            port=os.environ.get('DB_PORT', '5432')
        )

        cursor = conn.cursor()

        # Insertar datos
        query = """
        INSERT INTO tipo_cambio (fecha, dia, compra, venta)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (fecha) DO UPDATE
        SET compra = EXCLUDED.compra, venta = EXCLUDED.venta
        """

        cursor.execute(query, (
            datos['fecha'],
            datos['dia'],
            datos['compra'],
            datos['venta']
        ))

        conn.commit()
        cursor.close()
        conn.close()

        return True
    except Exception as e:
        print(f"Error al guardar en base de datos: {e}")
        return False

def lambda_handler(event, context):
    """
    Función principal que Lambda ejecutará
    """
    print("Iniciando obtención de tipo de cambio...")

    # Obtener tipo de cambio
    datos = obtener_tipo_cambio_sunat()

    if not datos:
        return {
            'statusCode': 500,
            'body': 'Error al obtener tipo de cambio'
        }

    print(f"Datos obtenidos: {datos}")

    # Guardar en base de datos
    guardado = guardar_en_base_datos(datos)

    if guardado:
        return {
            'statusCode': 200,
            'body': f'Tipo de cambio guardado exitosamente: {datos}'
        }
    else:
        return {
            'statusCode': 500,
            'body': 'Error al guardar en base de datos'
        }
```

---

### PASO 2: Crear la tabla en tu base de datos

Ejecuta este SQL en tu base de datos:

**Para PostgreSQL:**
```sql
CREATE TABLE tipo_cambio (
    id SERIAL PRIMARY KEY,
    fecha TIMESTAMP NOT NULL UNIQUE,
    dia VARCHAR(10),
    compra DECIMAL(10, 3),
    venta DECIMAL(10, 3),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_fecha ON tipo_cambio(fecha);
```

**Para MySQL:**
```sql
CREATE TABLE tipo_cambio (
    id INT AUTO_INCREMENT PRIMARY KEY,
    fecha DATETIME NOT NULL UNIQUE,
    dia VARCHAR(10),
    compra DECIMAL(10, 3),
    venta DECIMAL(10, 3),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_fecha ON tipo_cambio(fecha);
```

---

### PASO 3: Preparar el paquete de despliegue

#### 3.1 Crear un directorio para el proyecto
```bash
mkdir lambda-tipo-cambio
cd lambda-tipo-cambio
```

#### 3.2 Crear un archivo `requirements.txt`
```txt
requests
beautifulsoup4
psycopg2-binary
```

**Nota:** Si usas MySQL, reemplaza `psycopg2-binary` por `pymysql`

#### 3.3 Instalar las dependencias en un directorio
```bash
pip install -r requirements.txt -t .
```

#### 3.4 Copiar tu código
Copia el archivo `lambda_function.py` (del PASO 1) a este directorio.

#### 3.5 Crear el archivo ZIP
**En Windows (PowerShell):**
```powershell
Compress-Archive -Path * -DestinationPath lambda-deployment.zip
```

**En Linux/Mac:**
```bash
zip -r lambda-deployment.zip .
```

---

### PASO 4: Configurar AWS Lambda

#### 4.1 Crear la función Lambda

1. Ve a **AWS Console** → **Lambda**
2. Click en **"Crear función"**
3. Selecciona **"Crear desde cero"**
4. Configuración:
   - **Nombre:** `tipo-cambio-sunat`
   - **Runtime:** Python 3.11 (o la última versión)
   - **Arquitectura:** x86_64
5. Click en **"Crear función"**

#### 4.2 Subir el código

1. En la función creada, ve a la sección **"Código"**
2. Click en **"Cargar desde"** → **".zip file"**
3. Selecciona el archivo `lambda-deployment.zip`
4. Click en **"Guardar"**

#### 4.3 Configurar variables de entorno

1. Ve a **"Configuración"** → **"Variables de entorno"**
2. Click en **"Editar"**
3. Agrega las siguientes variables:
   - `DB_HOST`: tu-host-de-base-de-datos.com
   - `DB_NAME`: nombre_de_tu_base_de_datos
   - `DB_USER`: tu_usuario
   - `DB_PASSWORD`: tu_contraseña
   - `DB_PORT`: 5432 (o 3306 para MySQL)
4. Click en **"Guardar"**

#### 4.4 Ajustar configuración de tiempo y memoria

1. Ve a **"Configuración"** → **"Configuración general"**
2. Click en **"Editar"**
3. Configurar:
   - **Memoria:** 256 MB
   - **Timeout:** 30 segundos
4. Click en **"Guardar"**

#### 4.5 Configurar permisos de red (SI tu BD está en VPC)

1. Ve a **"Configuración"** → **"VPC"**
2. Click en **"Editar"**
3. Selecciona la VPC, subnets y security groups de tu base de datos
4. Click en **"Guardar"**

**IMPORTANTE:** Si tu base de datos está en RDS dentro de una VPC, necesitas configurar esto.

---

### PASO 5: Programar ejecución automática con EventBridge

#### 5.1 Crear regla de EventBridge

1. Ve a **AWS Console** → **EventBridge**
2. Click en **"Reglas"** → **"Crear regla"**
3. Configuración:
   - **Nombre:** `ejecutar-tipo-cambio-5am-peru`
   - **Tipo:** Programación

#### 5.2 Configurar el horario

1. Selecciona **"Programación basada en cron"**
2. Ingresa la expresión cron:
   ```
   cron(0 10 * * ? *)
   ```

   **Explicación:**
   - `0` = minuto 0
   - `10` = hora 10 UTC (5 AM Perú = 10 AM UTC, ya que Perú está en UTC-5)
   - `*` = todos los días
   - `*` = todos los meses
   - `?` = cualquier día de la semana
   - `*` = todos los años

3. Click en **"Siguiente"**

#### 5.3 Configurar el destino

1. **Tipo de destino:** Servicio de AWS
2. **Seleccionar destino:** Lambda function
3. **Función:** `tipo-cambio-sunat`
4. Click en **"Siguiente"**
5. Click en **"Crear regla"**

---

### PASO 6: Probar la función

#### 6.1 Prueba manual

1. Ve a tu función Lambda
2. Click en **"Probar"**
3. Crea un evento de prueba (puede estar vacío `{}`)
4. Click en **"Invocar"**
5. Verifica que:
   - No hay errores
   - Los logs muestran los datos obtenidos
   - Los datos se guardaron en la base de datos

#### 6.2 Verificar en la base de datos

Ejecuta este query:
```sql
SELECT * FROM tipo_cambio ORDER BY created_at DESC LIMIT 5;
```

---

## Costos Estimados

- **Lambda:**
  - 1 ejecución diaria x 30 días = 30 ejecuciones/mes
  - Tiempo de ejecución: ~2 segundos
  - **Costo: GRATIS** (dentro del free tier)

- **EventBridge:**
  - **Costo: GRATIS** (dentro del free tier)

- **Base de datos:**
  - Depende de si usas RDS, Aurora, o base de datos externa
  - RDS pequeño: ~$15-20/mes
  - Alternativa gratuita: Supabase, PlanetScale (tienen planes free)

---

## Troubleshooting (Solución de Problemas)

### Error: "Unable to import module 'lambda_function'"
**Solución:** Asegúrate de que el archivo se llame exactamente `lambda_function.py` y que el handler esté configurado como `lambda_function.lambda_handler`

### Error: "Task timed out after 3.00 seconds"
**Solución:** Aumenta el timeout en Configuración → Configuración general → Timeout

### Error: "Could not connect to database"
**Solución:**
- Verifica que las variables de entorno estén correctas
- Si usas RDS en VPC, configura la función Lambda en la misma VPC
- Verifica que el Security Group permita conexiones desde Lambda

### Error: "Module not found: requests"
**Solución:** Asegúrate de haber instalado las dependencias en el mismo directorio y de incluirlas en el ZIP

---

## Alternativa: Usar Supabase (Base de datos gratuita)

Si no quieres pagar por RDS:

1. Crea cuenta en [Supabase](https://supabase.com)
2. Crea un nuevo proyecto
3. Crea la tabla desde el SQL Editor de Supabase
4. Usa las credenciales de Supabase en las variables de entorno de Lambda
5. Supabase permite 500 MB gratis + 2 GB de transferencia

---

## Resumen de lo que hicimos

1. ✅ Modificamos el código para que funcione sin navegador (requests + BeautifulSoup)
2. ✅ Creamos la tabla en la base de datos
3. ✅ Preparamos el paquete ZIP con todas las dependencias
4. ✅ Subimos el código a AWS Lambda
5. ✅ Configuramos las variables de entorno (credenciales DB)
6. ✅ Programamos la ejecución automática a las 5 AM (hora Perú)
7. ✅ Probamos que funcione correctamente

---

## Próximos pasos sugeridos

- [ ] Agregar notificaciones por email si falla (usando SNS)
- [ ] Crear un endpoint API con API Gateway para consultar los datos
- [ ] Agregar logs más detallados con CloudWatch
- [ ] Implementar retry logic si la página de SUNAT no responde
- [ ] Crear un dashboard simple para visualizar los datos

---

**¿Necesitas ayuda con algún paso específico? ¡Pregúntame!**
