from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2
import time
import json
from datetime import datetime
import os
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

app = Flask(__name__)
CORS(app)  # Permite requests desde el frontend

# Configuración de base de datos
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'database': os.getenv('DB_NAME', 'lyra_demo'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'postgres'),
    'port': os.getenv('DB_PORT', '5432')
}

def get_db_connection():
    """Crear conexión a PostgreSQL"""
    try:
        return psycopg2.connect(**DB_CONFIG)
    except psycopg2.Error as e:
        print(f"Error connecting to database: {e}")
        return None

@app.route('/')
def index():
    """Página principal con información del API"""
    return jsonify({
        "message": "LYRA - Materialized View Pattern Demo ",
        "version": "1.0.0",
        "endpoints": {
            "GET /api/profile/<user_id>/slow": "Get user profile using complex query (slow)",
            "GET /api/profile/<user_id>/fast": "Get user profile using materialized view (fast)",
            "POST /api/refresh-materialized-view": "Refresh the materialized view",
            "GET /api/stats": "Get database statistics",
            "GET /api/health": "Health check"
        }
    })

@app.route('/api/health')
def health_check():
    """Verificar estado del API y base de datos"""
    conn = get_db_connection()
    if conn:
        try:
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.close()
            conn.close()
            return jsonify({"status": "healthy", "database": "connected"})
        except Exception as e:
            return jsonify({"status": "unhealthy", "error": str(e)}), 500
    else:
        return jsonify({"status": "unhealthy", "database": "disconnected"}), 500

@app.route('/api/stats')
def get_stats():
    """Obtener estadísticas de la base de datos"""
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cur = conn.cursor()
        
        # Obtener estadísticas básicas
        cur.execute("SELECT COUNT(*) FROM users")
        total_users = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM playlists")
        total_playlists = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM playlist_interactions")
        total_interactions = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM user_emotional_intelligence_profile")
        mv_records = cur.fetchone()[0]
        
        cur.close()
        conn.close()
        
        return jsonify({
            "database_stats": {
                "total_users": total_users,
                "total_playlists": total_playlists,
                "total_interactions": total_interactions,
                "materialized_view_records": mv_records
            },
            "demo_ready": total_users > 0 and total_playlists > 0
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/profile/<int:user_id>/slow')
def get_profile_slow(user_id):
    """Consulta SIN Materialized View - LENTA"""
    start_time = time.time()
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cur = conn.cursor()
        
        # Verificar que el usuario existe
        cur.execute("SELECT username, subscription_tier FROM users WHERE id = %s", (user_id,))
        user_data = cur.fetchone()
        
        if not user_data:
            cur.close()
            conn.close()
            return jsonify({"error": f"User {user_id} not found"}), 404
        
        # Ejecutar función compleja
        cur.execute("SELECT * FROM get_user_emotional_profile_slow(%s)", (user_id,))
        result = cur.fetchone()
        
        execution_time = time.time() - start_time
        
        cur.close()
        conn.close()
        
        if result:
            return jsonify({
                "method": "Complex Query (Slow)",
                "user_info": {
                    "user_id": user_id,
                    "username": user_data[0],
                    "subscription_tier": user_data[1]
                },
                "emotional_profile": {
                    "emotional_consistency_score": float(result[1]) if result[1] else 0,
                    "weekly_variance": float(result[2]) if result[2] else 0,
                    "social_influence_score": float(result[3]) if result[3] else 0,
                    "churn_risk_score": float(result[4]) if result[4] else 0,
                    "next_week_prediction": result[5]
                },
                "performance": {
                    "execution_time_seconds": round(execution_time, 3),
                    "performance_level": "SLOW 🐌",
                    "method": "Complex aggregations + joins"
                },
                "timestamp": datetime.now().isoformat()
            })
        
        return jsonify({"error": "No profile data available"}), 404
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/profile/<int:user_id>/fast')  
def get_profile_fast(user_id):
    """Consulta CON Materialized View - RÁPIDA"""
    start_time = time.time()
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cur = conn.cursor()
        
        # Verificar que el usuario existe
        cur.execute("SELECT username, subscription_tier FROM users WHERE id = %s", (user_id,))
        user_data = cur.fetchone()
        
        if not user_data:
            cur.close()
            conn.close()
            return jsonify({"error": f"User {user_id} not found"}), 404
        
        # Consulta directa a la vista materializada
        cur.execute("""
            SELECT 
                user_id,
                emotional_consistency_score,
                weekly_emotional_variance,
                emotional_influence_score, 
                churn_risk_score,
                upsell_opportunity_score,
                wellness_intervention_needed,
                computation_confidence_level,
                last_updated
            FROM user_emotional_intelligence_profile 
            WHERE user_id = %s
        """, (user_id,))
        
        result = cur.fetchone()
        execution_time = time.time() - start_time
        
        cur.close()
        conn.close()
        
        if result:
            return jsonify({
                "method": "Materialized View (Fast)",
                "user_info": {
                    "user_id": user_id,
                    "username": user_data[0],
                    "subscription_tier": user_data[1]
                },
                "emotional_profile": {
                    "emotional_consistency_score": float(result[1]) if result[1] else 0,
                    "weekly_variance": float(result[2]) if result[2] else 0,
                    "social_influence_score": float(result[3]) if result[3] else 0,
                    "churn_risk_score": float(result[4]) if result[4] else 0,
                    "upsell_opportunity_score": float(result[5]) if result[5] else 0,
                    "wellness_intervention_needed": result[6],
                    "confidence_level": float(result[7]) if result[7] else 0,
                    "last_updated": result[8].isoformat() if result[8] else None
                },
                "performance": {
                    "execution_time_seconds": round(execution_time, 3),
                    "performance_level": "FAST ⚡",
                    "method": "Pre-computed materialized view"
                },
                "timestamp": datetime.now().isoformat()
            })
        
        return jsonify({"error": f"No materialized view data for user {user_id}"}), 404
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/refresh-materialized-view', methods=['POST'])
def refresh_view():
    """Endpoint para refrescar la vista materializada"""
    start_time = time.time()
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "Database connection failed"}), 500
    
    try:
        cur = conn.cursor()
        
        # Refrescar la vista materializada
        cur.execute("REFRESH MATERIALIZED VIEW user_emotional_intelligence_profile")
        conn.commit()
        
        # Obtener estadísticas después del refresh
        cur.execute("SELECT COUNT(*) FROM user_emotional_intelligence_profile")
        record_count = cur.fetchone()[0]
        
        execution_time = time.time() - start_time
        
        cur.close()
        conn.close()
        
        return jsonify({
            "message": "Materialized view refreshed successfully! ✅",
            "details": {
                "refresh_time_seconds": round(execution_time, 3),
                "records_updated": record_count,
                "timestamp": datetime.now().isoformat()
            }
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/compare/<int:user_id>')
def compare_performance(user_id):
    """Comparar ambos métodos para el mismo usuario"""
    results = {
        "user_id": user_id,
        "comparison": {}
    }
    
    # Test método lento
    try:
        slow_start = time.time()
        # Simulamos la llamada interna sin hacer HTTP request
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM get_user_emotional_profile_slow(%s)", (user_id,))
        slow_result = cur.fetchone()
        slow_time = time.time() - slow_start
        cur.close()
        conn.close()
        
        results["comparison"]["slow_method"] = {
            "time_seconds": round(slow_time, 3),
            "success": slow_result is not None
        }
    except Exception as e:
        results["comparison"]["slow_method"] = {
            "time_seconds": 0,
            "success": False,
            "error": str(e)
        }
    
    # Test método rápido
    try:
        fast_start = time.time()
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM user_emotional_intelligence_profile WHERE user_id = %s", (user_id,))
        fast_result = cur.fetchone()
        fast_time = time.time() - fast_start
        cur.close()
        conn.close()
        
        results["comparison"]["fast_method"] = {
            "time_seconds": round(fast_time, 3),
            "success": fast_result is not None
        }
    except Exception as e:
        results["comparison"]["fast_method"] = {
            "time_seconds": 0,
            "success": False,
            "error": str(e)
        }
    
    # Calcular mejora
    if (results["comparison"]["slow_method"]["success"] and 
        results["comparison"]["fast_method"]["success"]):
        slow_t = results["comparison"]["slow_method"]["time_seconds"]
        fast_t = results["comparison"]["fast_method"]["time_seconds"]
        if fast_t > 0:
            improvement = round(slow_t / fast_t, 1)
            results["performance_improvement"] = f"{improvement}x faster"
        
    return jsonify(results)

if __name__ == '__main__':
    print("Starting LYRA Materialized View Demo API...")
    print("Dashboard: http://localhost:5000")
    print("Health check: http://localhost:5000/api/health")
    print("Stats: http://localhost:5000/api/stats")
    app.run(debug=True, host='0.0.0.0', port=5000)