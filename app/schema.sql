CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL CHECK (length(full_name) BETWEEN 1 AND 100),
    username TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(username) BETWEEN 3 AND 32),
    email TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(email) BETWEEN 3 AND 254),
    password_hash TEXT NOT NULL CHECK (length(password_hash) > 0),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
) STRICT;

CREATE TABLE attempts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    result_id TEXT NOT NULL CHECK (length(result_id) = 36),
    activity TEXT NOT NULL CHECK (activity IN ('lesson','practice','adaptive')),
    lesson_id INTEGER CHECK (lesson_id BETWEEN 1 AND 120),
    parent_result_id TEXT,
    mode TEXT CHECK (mode IN ('time','words','passage')),
    content_type TEXT CHECK (content_type IN ('words','sentences','paragraphs','stories')),
    difficulty TEXT CHECK (difficulty IN ('easy','medium','hard')),
    content_id TEXT,
    content_revision TEXT CHECK (length(content_revision)=64 AND content_revision NOT GLOB '*[^0-9a-f]*'),
    amount INTEGER,
    numbers INTEGER CHECK (numbers IN (0,1)),
    punctuation INTEGER CHECK (punctuation IN (0,1)),
    elapsed_ms INTEGER NOT NULL CHECK (elapsed_ms BETWEEN 1 AND 86400000),
    target_length INTEGER NOT NULL CHECK (target_length BETWEEN 1 AND 1000000),
    final_correct INTEGER NOT NULL CHECK (final_correct BETWEEN 0 AND correct_attempts),
    final_incorrect INTEGER NOT NULL CHECK (final_incorrect BETWEEN 0 AND incorrect_attempts),
    correct_attempts INTEGER NOT NULL,
    incorrect_attempts INTEGER NOT NULL,
    passed INTEGER CHECK (passed IN (0,1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE (user_id, result_id),
    FOREIGN KEY (user_id, parent_result_id)
        REFERENCES attempts(user_id, result_id) ON DELETE RESTRICT,
    CHECK (final_correct + final_incorrect = target_length),
    CHECK (correct_attempts + incorrect_attempts BETWEEN 1 AND 1000000),
    CHECK (
        (activity = 'lesson' AND lesson_id IS NOT NULL AND passed IS NOT NULL
         AND passed = (correct_attempts * 10 >= (correct_attempts + incorrect_attempts) * 9))
        OR (activity != 'lesson' AND lesson_id IS NULL AND passed IS NULL)
    ),
    CHECK (
        (activity != 'practice' AND mode IS NULL AND amount IS NULL)
        OR (activity = 'practice' AND mode IS NOT NULL AND (
            (mode = 'time' AND amount IS NOT NULL AND amount BETWEEN 5 AND 3600 AND elapsed_ms = amount * 1000)
            OR (mode = 'words' AND amount IS NOT NULL AND amount BETWEEN 1 AND 1000)
            OR (mode = 'passage' AND amount IS NULL)))
    ),
    CHECK (
        (content_type IS NULL AND difficulty IS NULL AND content_revision IS NULL)
        OR (activity = 'practice' AND content_type IS NOT NULL
            AND difficulty IS NOT NULL AND content_revision IS NOT NULL)
    ),
    CHECK (
        (activity != 'practice' AND numbers IS NULL AND punctuation IS NULL AND content_id IS NULL)
        OR (activity = 'practice' AND (
            ((content_type IS NULL OR content_type = 'words') AND mode IN ('time','words')
             AND content_id IS NULL AND numbers IS NOT NULL AND punctuation IS NOT NULL)
            OR (content_type IS NOT NULL AND content_type != 'words' AND mode IN ('time','words','passage')
                AND numbers IS NULL AND punctuation IS NULL AND content_id IS NOT NULL
                AND CASE content_type
                    WHEN 'stories' THEN content_id GLOB 'story-[0-9][0-9][0-9]'
                    WHEN 'paragraphs' THEN content_id GLOB 'paragraph-[0-9][0-9][0-9]'
                    ELSE content_id GLOB 'sentence-[0-9][0-9][0-9][0-9]' END)))
    ),
    CHECK ((activity = 'adaptive') = (parent_result_id IS NOT NULL)),
    CHECK (parent_result_id IS NULL OR parent_result_id != result_id)
) STRICT;

CREATE TABLE attempt_keys (
    attempt_id INTEGER NOT NULL REFERENCES attempts(id) ON DELETE RESTRICT,
    expected_key TEXT NOT NULL CHECK (length(expected_key) = 1),
    correct INTEGER NOT NULL CHECK (correct >= 0),
    incorrect INTEGER NOT NULL CHECK (incorrect >= 0),
    PRIMARY KEY (attempt_id, expected_key),
    CHECK (correct + incorrect BETWEEN 1 AND 1000000)
) STRICT;

CREATE INDEX history ON attempts(user_id, created_at DESC, id DESC);
CREATE INDEX progress ON attempts(user_id, lesson_id, passed);
CREATE INDEX parents ON attempts(user_id, parent_result_id);
CREATE INDEX categories ON attempts(activity, mode, amount, numbers, punctuation,
    content_type, difficulty, content_id, content_revision, user_id);
