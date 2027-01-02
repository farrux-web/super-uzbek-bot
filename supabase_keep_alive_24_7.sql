-- 24/7 keep-alive for super-uzbek-bot via Supabase pg_cron + pg_net (free on Supabase).
-- Render Free sleeps after 15 minutes of inactivity; pinging every 10 minutes keeps it awake 24/7.
-- Note: Render Free shares 750 free hours/month across all web services on the account.
-- Running one service 24/7 uses ~720-744 hours/month, leaving minimal quota for other services.

CREATE EXTENSION IF NOT EXISTS pg_cron;
CREATE EXTENSION IF NOT EXISTS pg_net;
CREATE SCHEMA IF NOT EXISTS bot_private;

CREATE OR REPLACE FUNCTION bot_private.keep_alive_render()
RETURNS BIGINT LANGUAGE sql AS $$
    SELECT net.http_get(
        url := 'https://super-uzbek-bot.onrender.com/',
        timeout_milliseconds := 10000
    );
$$;

-- Re-running this named schedule updates it instead of adding duplicates.
SELECT cron.schedule(
    'super-uzbek-keep-alive-24-7',
    '*/10 * * * *',
    'SELECT bot_private.keep_alive_render();'
);

-- To verify active cron jobs:
-- SELECT jobid, jobname, schedule, active FROM cron.job;
--
-- To disable 24/7 keep-alive later:
-- SELECT cron.unschedule('super-uzbek-keep-alive-24-7');
