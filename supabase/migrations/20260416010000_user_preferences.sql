-- User preferences table for personalized scheduling
CREATE TABLE IF NOT EXISTS user_preferences (
    user_id UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    wake_hour INTEGER NOT NULL DEFAULT 8,
    sleep_hour INTEGER NOT NULL DEFAULT 23,
    study_duration INTEGER NOT NULL DEFAULT 90,
    exercise_duration INTEGER NOT NULL DEFAULT 60,
    break_duration INTEGER NOT NULL DEFAULT 20,
    break_frequency INTEGER NOT NULL DEFAULT 90,
    peak_energy TEXT NOT NULL DEFAULT 'morning',
    onboarding_done BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Enable RLS
ALTER TABLE user_preferences ENABLE ROW LEVEL SECURITY;

-- Allow all operations for now (matches existing pattern)
CREATE POLICY "Allow all on user_preferences" ON user_preferences
    FOR ALL USING (true) WITH CHECK (true);
