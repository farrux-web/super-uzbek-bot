-- Daytime keep-alive (07:00-23:05 Asia/Tashkent) for super-uzbek-bot via Supabase pg_cron + pg_net ($0).
-- Render Free sleeps after 15 minutes of inactivity; pinging every 10 minutes from 02:00 to 17:50 UTC
-- keeps @malumot22_bot awake ~16 hours/day (~498 hours/month in a 31-day month).
-- Combined with hourly avtoelon-wake (~186 hours/month), total usage stays ~684 hours/month (< 750h Free limit).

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

-- Active daytime schedule: 07:00-22:50 Asia/Tashkent (02:00-17:50 UTC) -> awake until 23:05 Tashkent.
-- Re-running this named schedule updates it instead of adding duplicates.
SELECT cron.schedule(
    'super-uzbek-keep-alive-daytime',
    '*/10 2-17 * * *',
    'SELECT bot_private.keep_alive_render();'
);

-- Keep avtoelon-wake hourly (~186 h/month) so both services stay inside Render Free's 750 h/month quota:
-- SELECT cron.alter_job(
--     job_id := (SELECT jobid FROM cron.job WHERE jobname = 'avtoelon-wake'),
--     schedule := '0 * * * *'
-- );
--
-- To verify active cron jobs:
-- SELECT jobid, jobname, schedule, command, active FROM cron.job ORDER BY jobid;
--
-- To disable daytime keep-alive later:
-- SELECT cron.unschedule('super-uzbek-keep-alive-daytime');
