# LYRA - Materialized View Pattern Demo

Demo funcional del patrón **Materialized View** aplicado al sistema de perfiles emocionales de LYRA.

## Objetivo

Demostrar cómo el patrón Materialized View mejora el rendimiento de consultas complejas de **8-15 segundos a <100ms** para generar perfiles emocionales de usuarios.

## Arquitectura

- **Backend**: Flask (Python) + PostgreSQL/SQLite
- **Frontend**: HTML5 + JavaScript + Chart.js
- **Base de Datos**: PostgreSQL 
- **Patrón**: Materialized View para pre-computar perfiles emocionales complejos

## Inicio Rápido

### Opción Fácil: SQLite (Recomendada para testing)

Si quieres probar el demo rápidamente sin instalar PostgreSQL:

```bash
# 1. Crear entorno virtual
python -m venv venv
.\venv\Scripts\Activate.ps1   # Windows
# source venv/bin/activate    # Linux/Mac

# 2. Instalar dependencias básicas
pip install flask flask-cors python-dotenv

# 3. Ejecutar versión SQLite
python app_sqlite.py
```

✅ **¡Listo!** Abre http://localhost:5000 y `demo.html` en tu navegador.

### Instalación Completa: PostgreSQL

Para la instalación completa con todas las funcionalidades:

### Paso 1: Instalar PostgreSQL

**En Windows:**
1. Descargar PostgreSQL desde: https://www.postgresql.org/download/windows/
2. Ejecutar el instalador (recomendado: PostgreSQL 15 o 16)
3. Durante la instalación:
   - **Puerto**: 5432 (por defecto)
   - **Contraseña de superusuario (postgres)**: Anota la contraseña que pongas
4. Instalar pgAdmin 4 (incluido en el instalador)

**Verificar instalación:**
```bash
# Debería mostrar la versión
psql --version
```

### Paso 2: Instalar dependencias Python

```bash
# Crear entorno virtual
python -m venv venv
.\venv\Scripts\Activate.ps1   # Windows

# Instalar dependencias
pip install -r requirements.txt
```

**Problema común:** Si `psycopg2-binary==2.9.7` falla, usar:
```bash
pip install flask flask-cors python-dotenv psycopg2-binary
```

### Paso 3: Configurar base de datos

1. **Crear archivo `.env`** (copiar y renombrar el archivo `env` a `.env`):
```bash
# Windows PowerShell
Copy-Item env .env
```

**IMPORTANTE:** Editar `.env` con tu contraseña real de PostgreSQL:
```env
DB_PASSWORD=tu_contraseña_real_aquí
```

2. **Editar `.env`** con tu contraseña de PostgreSQL:
```env
DB_HOST=localhost
DB_NAME=lyra_demo
DB_USER=postgres
DB_PASSWORD=tu_contraseña_real_aqui
DB_PORT=5432
```

3. **Crear base de datos:**
```bash
# Opción A: Desde línea de comandos
psql -U postgres -c "CREATE DATABASE lyra_demo;"

# Opción B: Desde pgAdmin 4 (interfaz gráfica)
# Abrir pgAdmin → Crear nueva base de datos → Nombre: lyra_demo
```

4. **Ejecutar script de datos:**
```bash
psql -U postgres -d lyra_demo -f setup_database.sql
```

### Paso 4: Ejecutar aplicación

**IMPORTANTE:** Usar el Python del entorno virtual:
```bash
# Windows
.\venv\Scripts\python.exe app.py

# Linux/Mac  
./venv/bin/python app.py
```

El servidor se iniciará en: http://localhost:5000

**Verificar que funciona:**
- ✅ Debería mostrar: `Starting LYRA Materialized View Demo API...`
- ✅ Sin errores de conexión a base de datos

### Paso 5: Abrir el demo

Abrir `demo.html` en tu navegador o visitar http://localhost:5000

## Funcionalidades del Demo

### 1. **Consulta Compleja (Lenta)**
- Simula análisis en tiempo real de patrones emocionales
- Incluye joins múltiples y agregaciones pesadas
- Tiempo: ~2-8 segundos

### 2. **Vista Materializada (Rápida)**
- Consulta directa a resultados pre-computados
- Tiempo: <100ms
- Mejora de performance: **20-80x más rápido**

### 3. **Comparación Lado a Lado**
- Ejecuta ambos métodos para el mismo usuario
- Muestra mejora de performance en tiempo real
- Gráficos interactivos de comparación

### 4. **Actualización de Vista**
- Refresh manual de la vista materializada
- Simula estrategias de actualización programada
- Estadísticas de tiempo de reconstrucción

## Datos de Prueba

La base de datos incluye:
- **1,000 usuarios** (25% premium, 75% free)
- **50,000 playlists** con 7 emociones diferentes
- **100,000 interacciones** sociales (shares, likes, skips)
- **Patrones realistas** de uso por día de semana y hora

## Métricas del Demo

- **Performance**: 2-8s → <100ms (mejora 20-80x)
- **Volumen**: 50K+ registros procesados
- **Complejidad**: 5+ joins, agregaciones ML, predicciones
- **Escalabilidad**: Soporta consultas concurrentes sin degradación

## 🔧 Configuración Avanzada

### Actualización Automática de Vista

Para producción, configura actualizaciones programadas:

```sql
-- Crear job para actualizar cada hora
-- (requiere pg_cron extension)
SELECT cron.schedule('refresh-emotional-profiles', '0 * * * *', 
    'REFRESH MATERIALIZED VIEW user_emotional_intelligence_profile;');
```

### Monitoreo de Performance

```sql
-- Ver estadísticas de la vista materializada
SELECT 
    schemaname,
    matviewname,
    matviewowner,
    tablespace,
    hasindexes,
    ispopulated,
    definition
FROM pg_matviews 
WHERE matviewname = 'user_emotional_intelligence_profile';
```

## Casos de Uso en LYRA

1. **Dashboard de Usuario**: Estadísticas emocionales instantáneas
2. **Recomendaciones Proactivas**: "Detectamos que típicamente te pones nostálgico los viernes"
3. **Business Intelligence**: Predicción de churn, oportunidades de upsell
4. **Wellness Features**: Detección automática de patrones que requieren intervención

## 🔧 Solución de Problemas Comunes

### Error: "Failed to fetch"
**Causa:** El servidor Flask no está ejecutándose.
**Solución:**
```bash
.\venv\Scripts\python.exe app.py
```

### Error: "psycopg2-binary installation failed" 
**Causa:** Versión específica no compatible con Python 3.13+
**Solución:**
```bash
pip install flask flask-cors python-dotenv psycopg2-binary
```

### Error: "Database connection failed"
**Causa:** Contraseña incorrecta en archivo `.env`
**Solución:** Verificar que `DB_PASSWORD` en `.env` coincida con tu contraseña de PostgreSQL.

### Error: "función get_user_emotional_profile_slow no existe"
**Causa:** La función no se creó correctamente durante setup.
**Solución:** Re-ejecutar el setup:
```bash
psql -U postgres -d lyra_demo -f setup_database.sql
```

### Error: "psql no se reconoce como comando"
**Causa:** PostgreSQL no está en el PATH de Windows.
**Solución:** Usar ruta completa:
```bash
& "C:\Program Files\PostgreSQL\16\bin\psql" -U postgres -d lyra_demo -f setup_database.sql
```

## Próximos Pasos

1. **Event-Driven Updates**: Actualizar vista cuando se crea nueva playlist
2. **Incremental Refresh**: Solo recalcular usuarios afectados
3. **Caching Layer**: Redis para consultas más frecuentes
4. **A/B Testing**: Comparar engagement con/sin features predictivas

--