-- Chat history table (the backend has always written to it, but no migration created it)
-- and tighter row level security.
--
-- After this migration the backend must connect with the service role key
-- (SUPABASE_KEY). The service role bypasses row level security; the anon key
-- gets no access to chat history and read-only access to the rule embeddings.

CREATE TABLE IF NOT EXISTS chat_history (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  session_id TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
  content TEXT NOT NULL,
  "timestamp" TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_chat_history_session_time
  ON chat_history (session_id, "timestamp");

-- No policies on purpose: with RLS on and no policy, only the service role can
-- read or write conversations.
ALTER TABLE chat_history ENABLE ROW LEVEL SECURITY;

-- Migration 001 created this policy without a role, so it let every role,
-- including anon, insert, update and delete rule embeddings.
DROP POLICY IF EXISTS "Service role full access for rule_embeddings" ON rule_embeddings;

-- Optional retention, run on a schedule if you do not want to keep questions:
--   DELETE FROM chat_history WHERE "timestamp" < NOW() - INTERVAL '30 days';
