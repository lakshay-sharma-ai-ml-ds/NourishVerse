CREATE TABLE users (
    id uuid PRIMARY KEY, email text UNIQUE NOT NULL, name text NOT NULL,
    password_hash text NOT NULL, recovery_hash text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE user_roles (
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role text NOT NULL CHECK (role IN ('member')),
    PRIMARY KEY (user_id, role)
);
CREATE TABLE user_sessions (
    digest text PRIMARY KEY, user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL
);
CREATE INDEX sessions_expiry ON user_sessions(expires_at);
CREATE TABLE consents (
    user_id uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    version text NOT NULL, recorded_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE profiles (
    id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    stage text NOT NULL CHECK (stage IN ('materna', 'tinybites')),
    name text NOT NULL, diet text NOT NULL, budget numeric, minutes integer,
    preferences jsonb NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (owner_id, stage)
);
CREATE TABLE maternal_profiles (
    profile_id uuid PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
    trimester int NOT NULL CHECK (trimester BETWEEN 1 AND 3)
);
CREATE TABLE infant_profiles (
    profile_id uuid PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
    birth_date date NOT NULL, ready boolean NOT NULL,
    complementary boolean NOT NULL, feeding text NOT NULL
);
CREATE TABLE exclusions (
    profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    kind text NOT NULL CHECK(kind IN ('allergy','restriction','aversion')),
    term text NOT NULL, PRIMARY KEY(profile_id, kind, term)
);
CREATE TABLE caregiver_relationships (
    profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    caregiver_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    can_log boolean NOT NULL DEFAULT false, can_plan boolean NOT NULL DEFAULT false,
    accepted boolean NOT NULL DEFAULT false,
    PRIMARY KEY(profile_id, caregiver_id)
);
CREATE INDEX caregivers_account ON caregiver_relationships(caregiver_id, accepted);
CREATE TABLE recipe_records (
    id text PRIMARY KEY, title text NOT NULL, document jsonb NOT NULL,
    refreshed_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE saved_recipes (
    profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    recipe_id text NOT NULL REFERENCES recipe_records(id) ON DELETE CASCADE,
    PRIMARY KEY(profile_id, recipe_id)
);
CREATE TABLE meal_plan_items (
    id uuid PRIMARY KEY, profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    recipe_id text NOT NULL REFERENCES recipe_records(id),
    day date NOT NULL, meal text NOT NULL CHECK (meal IN ('Breakfast','Lunch','Dinner','Snack')),
    portions numeric NOT NULL CHECK (portions > 0),
    UNIQUE(profile_id, day, meal, recipe_id)
);
CREATE INDEX meal_plan_dates ON meal_plan_items(profile_id, day);
CREATE TABLE journal_entries (
    id uuid PRIMARY KEY, profile_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    author_id uuid REFERENCES users(id) ON DELETE SET NULL,
    kind text NOT NULL CHECK (kind IN ('wellbeing','acceptance','introduction','growth','intake','update')),
    day date NOT NULL, details jsonb NOT NULL
);
CREATE INDEX journal_profile_date ON journal_entries(profile_id, day DESC);
CREATE TABLE grocery_checks (
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    week date NOT NULL, item text NOT NULL, PRIMARY KEY(user_id, week, item)
);
CREATE TABLE audit_logs (
    id bigserial PRIMARY KEY, user_id uuid REFERENCES users(id) ON DELETE CASCADE,
    action text NOT NULL, recorded_at timestamptz NOT NULL DEFAULT now()
);
