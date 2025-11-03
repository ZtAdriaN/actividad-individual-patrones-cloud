from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3
import time
import json
import random
from datetime import datetime, timedelta
import os

app = Flask(__name__)
CORS(app)

# Nombre de la base de datos SQLite
DB_NAME = 'lyra_demo.db'

def init_database():
    """Inicializar base de datos SQLite con datos de prueba"""
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    
    # Limpiar tablas si existen
    cur.executescript('''
        DROP TABLE IF EXISTS user_emotional_intelligence_profile;
        DROP TABLE IF EXISTS playlist_interactions;
        DROP TABLE IF EXISTS playlists;
        DROP TABLE IF EXISTS users;
    ''')
    
    # Crear tablas
    cur.executescript('''
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            subscription_tier TEXT DEFAULT 'free',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE playlists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER REFERENCES users(id),
            emotion TEXT NOT NULL,
            genre TEXT NOT NULL,
            duration_minutes INTEGER DEFAULT 30,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            shared_count INTEGER DEFAULT 0,
            day_of_week INTEGER,
            hour_of_day INTEGER
        );
        
        CREATE TABLE playlist_interactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            playlist_id INTEGER REFERENCES playlists(id),
            interaction_type TEXT NOT NULL,
            user_id INTEGER REFERENCES users(id),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    ''')
    
    print("📊 Generando datos de prueba...")
    
    # Insertar usuarios
    emotions = ['happy', 'sad', 'energetic', 'calm', 'angry', 'nostalgic', 'romantic']
    genres = ['pop', 'rock', 'jazz', 'classical', 'electronic', 'hip-hop', 'indie']
    interactions = ['share', 'like', 'skip']
    
    users_data = []
    for i in range(1, 1001):
        users_data.append((
            f'user_{i}',
            f'user{i}@lyra.com',
            'premium' if i % 4 == 0 else 'free'
        ))
    
    cur.executemany("INSERT INTO users (username, email, subscription_tier) VALUES (?, ?, ?)", users_data)
    
    # Insertar playlists
    playlists_data = []
    for i in range(50000):
        user_id = random.randint(1, 1000)
        emotion = random.choice(emotions)
        genre = random.choice(genres)
        duration = random.randint(15, 135)
        
        # Fecha aleatoria en los últimos 6 meses
        base_date = datetime.now() - timedelta(days=180)
        random_days = random.randint(0, 180)
        created_at = base_date + timedelta(days=random_days)
        
        shared_count = random.randint(0, 50)
        day_of_week = created_at.weekday() + 1  # 1-7
        hour_of_day = random.randint(0, 23)
        
        playlists_data.append((
            user_id, emotion, genre, duration, created_at.isoformat(),
            shared_count, day_of_week, hour_of_day
        ))
    
    cur.executemany('''
        INSERT INTO playlists (user_id, emotion, genre, duration_minutes, created_at, shared_count, day_of_week, hour_of_day) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', playlists_data)
    
    # Insertar interacciones
    interactions_data = []
    for i in range(100000):
        playlist_id = random.randint(1, 50000)
        interaction_type = random.choice(interactions)
        user_id = random.randint(1, 1000)
        
        base_date = datetime.now() - timedelta(days=180)
        random_days = random.randint(0, 180)
        created_at = base_date + timedelta(days=random_days)
        
        interactions_data.append((
            playlist_id, interaction_type, user_id, created_at.isoformat()
        ))
    
    cur.executemany('''
        INSERT INTO playlist_interactions (playlist_id, interaction_type, user_id, created_at) 
        VALUES (?, ?, ?, ?)
    ''', interactions_data)
    
    # Crear vista materializada (como tabla en SQLite)
    print("Creando vista materializada...")
    cur.execute('''
        CREATE TABLE user_emotional_intelligence_profile AS
        WITH user_stats AS (
            SELECT 
                u.id as user_id,
                u.subscription_tier,
                COUNT(p.id) as total_playlists,
                COUNT(DISTINCT p.emotion) as emotion_diversity,
                AVG(p.duration_minutes) as avg_duration,
                COUNT(DISTINCT p.genre) as genre_diversity,
                SUM(p.shared_count) as total_shares,
                AVG(CASE WHEN p.emotion IN ('sad', 'angry') THEN 1.0 ELSE 0.0 END) as negative_emotion_ratio,
                COUNT(DISTINCT pi.user_id) as social_reach
            FROM users u
            LEFT JOIN playlists p ON u.id = p.user_id
            LEFT JOIN playlist_interactions pi ON p.id = pi.playlist_id AND pi.interaction_type = 'share'
            GROUP BY u.id, u.subscription_tier
        )
        SELECT 
            user_id,
            subscription_tier,
            
            -- Métricas Emocionales
            CASE 
                WHEN emotion_diversity >= 5 THEN 90 - (negative_emotion_ratio * 30)
                WHEN emotion_diversity >= 3 THEN 70 - (negative_emotion_ratio * 20)
                ELSE 50 - (negative_emotion_ratio * 15)
            END as emotional_consistency_score,
            
            negative_emotion_ratio * 100 as weekly_emotional_variance,
            emotion_diversity,
            
            -- Métricas Sociales
            CASE 
                WHEN total_shares > 20 THEN 95
                WHEN total_shares > 10 THEN 75
                WHEN total_shares > 5 THEN 50
                ELSE total_shares * 5
            END as emotional_influence_score,
            
            total_shares as viral_playlist_count,
            COALESCE(social_reach, 0) as follower_emotional_impact,
            
            -- Business Intelligence
            CASE 
                WHEN negative_emotion_ratio > 0.6 AND total_playlists < 10 THEN 85
                WHEN negative_emotion_ratio > 0.4 THEN 60
                WHEN subscription_tier = 'free' AND total_shares = 0 THEN 40
                ELSE 20
            END as churn_risk_score,
            
            CASE 
                WHEN subscription_tier = 'free' AND total_shares > 10 THEN 90
                WHEN subscription_tier = 'free' AND emotion_diversity > 4 THEN 70
                WHEN subscription_tier = 'free' AND total_playlists > 20 THEN 60
                ELSE 25
            END as upsell_opportunity_score,
            
            CASE 
                WHEN negative_emotion_ratio > 0.5 AND emotion_diversity < 3 THEN 1
                ELSE 0
            END as wellness_intervention_needed,
            
            -- Metadata
            datetime('now') as last_updated,
            CASE 
                WHEN total_playlists > 20 THEN 95
                WHEN total_playlists > 10 THEN 80
                WHEN total_playlists > 5 THEN 65
                ELSE 45
            END as computation_confidence_level
            
        FROM user_stats
    ''')
    
    # Crear índices
    cur.execute('CREATE INDEX idx_profile_user_id ON user_emotional_intelligence_profile(user_id)')
    cur.execute('CREATE INDEX idx_profile_churn ON user_emotional_intelligence_profile(churn_risk_score DESC)')
    
    conn.commit()
    
    # Estadísticas
    cur.execute("SELECT COUNT(*) FROM users")
    users_count = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM playlists")
    playlists_count = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM playlist_interactions")
    interactions_count = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM user_emotional_intelligence_profile")
    profile_count = cur.fetchone()[0]
    
    conn.close()
    
    print(f"Base de datos creada exitosamente!")
    print(f"Usuarios: {users_count:,}")
    print(f"Playlists: {playlists_count:,}")
    print(f"Interacciones: {interactions_count:,}")
    print(f"Perfiles: {profile_count:,}")
    
    return True

def get_db_connection():
    """Crear conexión a SQLite"""
    return sqlite3.connect(DB_NAME)

def simulate_slow_query(user_id):
    """Simular consulta lenta con sleep"""
    time.sleep(2)  # Simular procesamiento pesado
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Consulta compleja simulada
    cur.execute('''
        SELECT 
            ? as user_id,
            CASE 
                WHEN COUNT(DISTINCT p.emotion) >= 5 THEN 85
                WHEN COUNT(DISTINCT p.emotion) >= 3 THEN 65
                ELSE 45
            END as emotional_consistency_score,
            AVG(CASE WHEN p.emotion IN ('sad', 'angry') THEN 1.0 ELSE 0.0 END) * 100 as weekly_variance,
            COUNT(DISTINCT pi.user_id) as social_influence_score,
            CASE 
                WHEN AVG(CASE WHEN p.emotion IN ('sad', 'angry') THEN 1.0 ELSE 0.0 END) > 0.5 THEN 75
                ELSE 25
            END as churn_risk_score,
            CASE 
                WHEN COUNT(DISTINCT p.emotion) > 4 THEN 'energetic'
                WHEN AVG(CASE WHEN p.emotion = 'happy' THEN 1.0 ELSE 0.0 END) > 0.3 THEN 'happy'
                ELSE 'calm'
            END as next_week_prediction
        FROM users u
        LEFT JOIN playlists p ON u.id = p.user_id
        LEFT JOIN playlist_interactions pi ON p.id = pi.playlist_id
        WHERE u.id = ?
        GROUP BY u.id
    ''', (user_id, user_id))
    
    result = cur.fetchone()
    conn.close()
    return result

@app.route('/')
def index():
    return jsonify({
        "message": "🎵 LYRA - Materialized View Pattern Demo (SQLite)",
        "version": "1.0.0",
        "database": "SQLite (sin instalación requerida)",
        "endpoints": {
            "GET /api/profile/<user_id>/slow": "Perfil usando consulta compleja (lenta)",
            "GET /api/profile/<user_id>/fast": "Perfil usando vista materializada (rápida)",
            "POST /api/refresh": "Actualizar vista materializada",
            "GET /api/stats": "Estadísticas de la base de datos"
        }
    })

@app.route('/api/stats')
def get_stats():
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute("SELECT COUNT(*) FROM users")
    users = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM playlists")
    playlists = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM playlist_interactions")
    interactions = cur.fetchone()[0]
    
    cur.execute("SELECT COUNT(*) FROM user_emotional_intelligence_profile")
    profiles = cur.fetchone()[0]
    
    conn.close()
    
    return jsonify({
        "database_stats": {
            "total_users": users,
            "total_playlists": playlists,
            "total_interactions": interactions,
            "materialized_view_records": profiles
        },
        "demo_ready": users > 0 and playlists > 0
    })

@app.route('/api/profile/<int:user_id>/slow')
def get_profile_slow(user_id):
    start_time = time.time()
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Verificar usuario
    cur.execute("SELECT username, subscription_tier FROM users WHERE id = ?", (user_id,))
    user_data = cur.fetchone()
    
    if not user_data:
        conn.close()
        return jsonify({"error": f"Usuario {user_id} no encontrado"}), 404
    
    # Ejecutar consulta lenta
    result = simulate_slow_query(user_id)
    execution_time = time.time() - start_time
    
    conn.close()
    
    return jsonify({
        "method": "Consulta Compleja (Lenta)",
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
            "next_week_prediction": result[5] if result[5] else 'calm'
        },
        "performance": {
            "execution_time_seconds": round(execution_time, 3),
            "performance_level": "SLOW 🐌",
            "method": "Consulta compleja con agregaciones"
        }
    })

@app.route('/api/profile/<int:user_id>/fast')
def get_profile_fast(user_id):
    start_time = time.time()
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Verificar usuario
    cur.execute("SELECT username, subscription_tier FROM users WHERE id = ?", (user_id,))
    user_data = cur.fetchone()
    
    if not user_data:
        conn.close()
        return jsonify({"error": f"Usuario {user_id} no encontrado"}), 404
    
    # Consulta rápida a vista materializada
    cur.execute('''
        SELECT 
            user_id, emotional_consistency_score, weekly_emotional_variance,
            emotional_influence_score, churn_risk_score, upsell_opportunity_score,
            wellness_intervention_needed, computation_confidence_level, last_updated
        FROM user_emotional_intelligence_profile 
        WHERE user_id = ?
    ''', (user_id,))
    
    result = cur.fetchone()
    execution_time = time.time() - start_time
    
    conn.close()
    
    if not result:
        return jsonify({"error": f"No hay datos de perfil para usuario {user_id}"}), 404
    
    return jsonify({
        "method": "Vista Materializada (Rápida)",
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
            "wellness_intervention_needed": bool(result[6]),
            "confidence_level": float(result[7]) if result[7] else 0,
            "last_updated": result[8]
        },
        "performance": {
            "execution_time_seconds": round(execution_time, 3),
            "performance_level": "FAST ⚡",
            "method": "Vista materializada pre-computada"
        }
    })

@app.route('/api/refresh', methods=['POST'])
def refresh_view():
    start_time = time.time()
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Recrear vista materializada
    cur.execute("DROP TABLE IF EXISTS user_emotional_intelligence_profile")
    
    cur.execute('''
        CREATE TABLE user_emotional_intelligence_profile AS
        WITH user_stats AS (
            SELECT 
                u.id as user_id,
                u.subscription_tier,
                COUNT(p.id) as total_playlists,
                COUNT(DISTINCT p.emotion) as emotion_diversity,
                SUM(p.shared_count) as total_shares,
                AVG(CASE WHEN p.emotion IN ('sad', 'angry') THEN 1.0 ELSE 0.0 END) as negative_emotion_ratio,
                COUNT(DISTINCT pi.user_id) as social_reach
            FROM users u
            LEFT JOIN playlists p ON u.id = p.user_id
            LEFT JOIN playlist_interactions pi ON p.id = pi.playlist_id AND pi.interaction_type = 'share'
            GROUP BY u.id, u.subscription_tier
        )
        SELECT 
            user_id, subscription_tier,
            CASE WHEN emotion_diversity >= 5 THEN 90 - (negative_emotion_ratio * 30) ELSE 50 END as emotional_consistency_score,
            negative_emotion_ratio * 100 as weekly_emotional_variance,
            emotion_diversity,
            CASE WHEN total_shares > 10 THEN 75 ELSE total_shares * 5 END as emotional_influence_score,
            total_shares as viral_playlist_count,
            COALESCE(social_reach, 0) as follower_emotional_impact,
            CASE WHEN negative_emotion_ratio > 0.5 THEN 75 ELSE 25 END as churn_risk_score,
            CASE WHEN subscription_tier = 'free' AND total_shares > 10 THEN 80 ELSE 25 END as upsell_opportunity_score,
            CASE WHEN negative_emotion_ratio > 0.5 AND emotion_diversity < 3 THEN 1 ELSE 0 END as wellness_intervention_needed,
            datetime('now') as last_updated,
            CASE WHEN total_playlists > 10 THEN 85 ELSE 50 END as computation_confidence_level
        FROM user_stats
    ''')
    
    cur.execute('CREATE INDEX idx_profile_user_id ON user_emotional_intelligence_profile(user_id)')
    
    cur.execute("SELECT COUNT(*) FROM user_emotional_intelligence_profile")
    record_count = cur.fetchone()[0]
    
    conn.commit()
    conn.close()
    
    execution_time = time.time() - start_time
    
    return jsonify({
        "message": "Vista materializada actualizada exitosamente! ✅",
        "details": {
            "refresh_time_seconds": round(execution_time, 3),
            "records_updated": record_count,
            "timestamp": datetime.now().isoformat()
        }
    })

@app.route('/api/compare/<int:user_id>')
def compare_performance(user_id):
    # Método lento
    slow_start = time.time()
    try:
        simulate_slow_query(user_id)
        slow_time = time.time() - slow_start
        slow_success = True
    except:
        slow_time = 0
        slow_success = False
    
    # Método rápido
    fast_start = time.time()
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT user_id FROM user_emotional_intelligence_profile WHERE user_id = ?", (user_id,))
        result = cur.fetchone()
        conn.close()
        fast_time = time.time() - fast_start
        fast_success = result is not None
    except:
        fast_time = 0
        fast_success = False
    
    improvement = ""
    if slow_success and fast_success and fast_time > 0:
        improvement = f"{round(slow_time / fast_time, 1)}x más rápido"
    
    return jsonify({
        "user_id": user_id,
        "comparison": {
            "slow_method": {
                "time_seconds": round(slow_time, 3),
                "success": slow_success
            },
            "fast_method": {
                "time_seconds": round(fast_time, 3),
                "success": fast_success
            }
        },
        "performance_improvement": improvement
    })

if __name__ == '__main__':
    # Inicializar base de datos si no existe
    if not os.path.exists(DB_NAME):
        print("Inicializando base de datos por primera vez...")
        init_database()
    else:
        print("Usando base de datos existente")

    print("\nLYRA Materialized View Demo - LISTO!")
    print("API: http://localhost:5000")
    print("Demo: Abrir demo.html en tu navegador")
    print("Tip: Usa usuarios del 1 al 1000")
    
    app.run(debug=True, host='0.0.0.0', port=5000)