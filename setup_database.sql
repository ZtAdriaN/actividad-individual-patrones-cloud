-- LYRA Materialized View Demo - Database Setup
-- Ejecutar en PostgreSQL

-- Crear base de datos (ejecutar desde psql como superusuario)
-- CREATE DATABASE lyra_demo;
-- \c lyra_demo;

-- Limpiar si existe
DROP MATERIALIZED VIEW IF EXISTS user_emotional_intelligence_profile CASCADE;
DROP TABLE IF EXISTS playlist_interactions CASCADE;
DROP TABLE IF EXISTS user_sessions CASCADE;
DROP TABLE IF EXISTS playlists CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP FUNCTION IF EXISTS get_user_emotional_profile_slow(INTEGER);

-- Crear tablas principales
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    subscription_tier VARCHAR(20) DEFAULT 'free', -- 'free', 'premium'
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE playlists (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    emotion VARCHAR(30) NOT NULL, -- 'alegre', 'triste', 'energético', 'calmo', 'enojado', 'nostálgico', 'romántico'
    genre VARCHAR(50) NOT NULL,   -- 'pop', 'rock', 'jazz', 'clásica', 'electrónica', 'hip-hop', 'indie'
    duration_minutes INTEGER DEFAULT 30,
    created_at TIMESTAMP DEFAULT NOW(),
    shared_count INTEGER DEFAULT 0,
    day_of_week INTEGER, -- 1=Monday, 7=Sunday
    hour_of_day INTEGER  -- 0-23
);

CREATE TABLE playlist_interactions (
    id SERIAL PRIMARY KEY,
    playlist_id INTEGER REFERENCES playlists(id) ON DELETE CASCADE,
    interaction_type VARCHAR(20) NOT NULL, -- 'share', 'like', 'skip'
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE user_sessions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    session_date DATE DEFAULT CURRENT_DATE,
    total_playlists INTEGER DEFAULT 0,
    dominant_emotion VARCHAR(30),
    mood_transitions TEXT -- JSON: ['sad','happy','calm']
);

-- Índices para performance
CREATE INDEX idx_playlists_user_id ON playlists(user_id);
CREATE INDEX idx_playlists_emotion ON playlists(emotion);
CREATE INDEX idx_playlists_created_at ON playlists(created_at);
CREATE INDEX idx_interactions_playlist_id ON playlist_interactions(playlist_id);
CREATE INDEX idx_interactions_user_id ON playlist_interactions(user_id);

-- Datos de prueba masivos
INSERT INTO users (username, email, subscription_tier) 
SELECT 
    'user_' || generate_series,
    'user' || generate_series || '@lyra.com',
    CASE WHEN generate_series % 4 = 0 THEN 'premium' ELSE 'free' END
FROM generate_series(1, 1000);

-- 50,000 playlists con patrones emocionales realistas
INSERT INTO playlists (user_id, emotion, genre, duration_minutes, created_at, shared_count, day_of_week, hour_of_day)
SELECT 
    (random() * 999 + 1)::INTEGER,
    (ARRAY['alegre','triste','energético','calmo','enojado','nostálgico','romántico'])[floor(random()*7)+1],
    (ARRAY['pop','rock','jazz','clásica','electrónica','hip-hop','indie'])[floor(random()*7)+1],
    (random() * 120 + 15)::INTEGER, -- 15-135 minutes
    NOW() - (random() * interval '180 days'), -- últimos 6 meses
    (random() * 50)::INTEGER,
    (random() * 6 + 1)::INTEGER, -- 1-7 (lun-dom)
    (random() * 23)::INTEGER -- 0-23 horas
FROM generate_series(1, 50000);

-- 100,000 interacciones
INSERT INTO playlist_interactions (playlist_id, interaction_type, user_id, created_at)
SELECT 
    (random() * 49999 + 1)::INTEGER,
    (ARRAY['share','like','skip'])[floor(random()*3)+1],
    (random() * 999 + 1)::INTEGER,
    NOW() - (random() * interval '180 days')
FROM generate_series(1, 100000);

-- Función LENTA para simular consulta compleja
CREATE OR REPLACE FUNCTION get_user_emotional_profile_slow(p_user_id INTEGER)
RETURNS TABLE(
    user_id INTEGER,
    emotional_consistency_score NUMERIC,
    weekly_variance NUMERIC,
    social_influence_score NUMERIC,
    churn_risk_score NUMERIC,
    next_week_prediction VARCHAR(30)
) AS $$
BEGIN
    -- Simular procesamiento pesado
    PERFORM pg_sleep(2); -- Simula 2 segundos de procesamiento
    
    RETURN QUERY
    WITH emotion_patterns AS (
        SELECT 
            p.user_id,
            p.emotion,
            COUNT(*) as emotion_count,
            AVG(p.duration_minutes) as avg_duration,
            EXTRACT(DOW FROM p.created_at) as day_pattern,
            EXTRACT(HOUR FROM p.created_at) as hour_pattern
        FROM playlists p 
        WHERE p.user_id = p_user_id 
            AND p.created_at >= NOW() - INTERVAL '6 months'
        GROUP BY p.user_id, p.emotion, 
                EXTRACT(DOW FROM p.created_at), 
                EXTRACT(HOUR FROM p.created_at)
    ),
    social_metrics AS (
        SELECT 
            p.user_id,
            COUNT(DISTINCT pi.user_id) as unique_interactions,
            SUM(CASE WHEN pi.interaction_type = 'share' THEN 1 ELSE 0 END) as total_shares,
            AVG(p.shared_count) as avg_viral_score
        FROM playlists p
        LEFT JOIN playlist_interactions pi ON p.id = pi.playlist_id
        WHERE p.user_id = p_user_id
        GROUP BY p.user_id
    ),
    temporal_analysis AS (
        SELECT 
            emotion_patterns.user_id,
            COALESCE(STDDEV(emotion_count::NUMERIC), 0) as emotional_variance,
            COUNT(DISTINCT emotion) as emotion_diversity,
            COALESCE(MODE() WITHIN GROUP (ORDER BY emotion), 'calm') as dominant_emotion
        FROM emotion_patterns 
        GROUP BY emotion_patterns.user_id
    )
    SELECT 
        p_user_id::INTEGER,
        -- Emotional Consistency (0-100): menor varianza = más consistente
        GREATEST(0, 100 - (ta.emotional_variance * 10))::NUMERIC as emotional_consistency_score,
        
        -- Weekly Variance (0-100)
        LEAST(100, ta.emotional_variance * 15)::NUMERIC as weekly_variance,
        
        -- Social Influence (0-100)
        LEAST(100, COALESCE(sm.total_shares * 2 + sm.unique_interactions, 0))::NUMERIC as social_influence_score,
        
        -- Churn Risk (0-100)
        (CASE 
            WHEN ta.emotional_variance > 3 THEN 75
            WHEN COALESCE(sm.total_shares, 0) = 0 THEN 45
            ELSE 25
        END)::NUMERIC as churn_risk_score,
        
        -- Predicción simple
        COALESCE(ta.dominant_emotion, 'calm')::VARCHAR(30) as next_week_prediction
        
    FROM temporal_analysis ta
    LEFT JOIN social_metrics sm ON ta.user_id = sm.user_id;
END;
$$ LANGUAGE plpgsql;

-- MATERIALIZED VIEW - Resultados pre-calculados
CREATE MATERIALIZED VIEW user_emotional_intelligence_profile AS
WITH emotion_patterns AS (
    SELECT 
        p.user_id,
        p.emotion,
        COUNT(*) as emotion_count,
        AVG(p.duration_minutes) as avg_duration,
        EXTRACT(DOW FROM p.created_at) as day_pattern,
        STDDEV(EXTRACT(HOUR FROM p.created_at)::NUMERIC) as hour_variance
    FROM playlists p 
    WHERE p.created_at >= NOW() - INTERVAL '6 months'
    GROUP BY p.user_id, p.emotion, EXTRACT(DOW FROM p.created_at)
),
social_metrics AS (
    SELECT 
        p.user_id,
        COUNT(DISTINCT pi.user_id) as unique_interactions,
        SUM(CASE WHEN pi.interaction_type = 'share' THEN 1 ELSE 0 END) as total_shares,
        AVG(p.shared_count) as avg_viral_score
    FROM playlists p
    LEFT JOIN playlist_interactions pi ON p.id = pi.playlist_id
    WHERE p.created_at >= NOW() - INTERVAL '6 months'
    GROUP BY p.user_id
),
user_aggregates AS (
    SELECT 
        u.id as user_id,
        u.subscription_tier,
        COALESCE(AVG(ep.emotion_count), 0) as avg_weekly_playlists,
        COALESCE(STDDEV(ep.emotion_count), 0) as emotional_variance,
        COUNT(DISTINCT ep.emotion) as emotion_diversity,
        COALESCE(sm.total_shares, 0) as social_shares,
        COALESCE(sm.unique_interactions, 0) as social_reach,
        GREATEST(0, 100 - (COALESCE(STDDEV(ep.emotion_count), 0) * 10)) as consistency_score,
        LEAST(100, COALESCE(sm.total_shares * 2 + sm.unique_interactions, 0)) as influence_score
    FROM users u
    LEFT JOIN emotion_patterns ep ON u.id = ep.user_id
    LEFT JOIN social_metrics sm ON u.id = sm.user_id
    GROUP BY u.id, u.subscription_tier, sm.total_shares, sm.unique_interactions
)
SELECT 
    user_id,
    subscription_tier,
    
    -- Métricas Emocionales
    consistency_score as emotional_consistency_score,
    emotional_variance as weekly_emotional_variance,
    emotion_diversity,
    
    -- Métricas Sociales  
    influence_score as emotional_influence_score,
    social_shares as viral_playlist_count,
    social_reach as follower_emotional_impact,
    
    -- Business Intelligence
    CASE 
        WHEN emotional_variance > 5 AND avg_weekly_playlists < 3 THEN 75
        WHEN emotional_variance > 3 THEN 45  
        WHEN subscription_tier = 'free' AND social_shares = 0 THEN 35
        ELSE 15
    END as churn_risk_score,
    
    CASE 
        WHEN subscription_tier = 'free' AND influence_score > 20 THEN 85
        WHEN subscription_tier = 'free' AND consistency_score > 70 THEN 60
        ELSE 25  
    END as upsell_opportunity_score,
    
    CASE 
        WHEN emotional_variance > 4 AND emotion_diversity < 3 THEN true
        ELSE false 
    END as wellness_intervention_needed,
    
    -- Metadata
    NOW() as last_updated,
    CASE 
        WHEN avg_weekly_playlists > 5 THEN 95
        WHEN avg_weekly_playlists > 2 THEN 75
        ELSE 50
    END as computation_confidence_level
    
FROM user_aggregates;

-- Índices para la vista materializada
CREATE INDEX idx_emotional_profile_user_id ON user_emotional_intelligence_profile(user_id);
CREATE INDEX idx_emotional_profile_churn ON user_emotional_intelligence_profile(churn_risk_score DESC);
CREATE INDEX idx_emotional_profile_upsell ON user_emotional_intelligence_profile(upsell_opportunity_score DESC);

-- Mensaje de confirmación
SELECT 'Database setup completed successfully!' as status;
SELECT COUNT(*) as total_users FROM users;
SELECT COUNT(*) as total_playlists FROM playlists;
SELECT COUNT(*) as total_interactions FROM playlist_interactions;
SELECT COUNT(*) as materialized_view_records FROM user_emotional_intelligence_profile;