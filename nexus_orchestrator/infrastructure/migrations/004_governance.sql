-- 1. Budgets Table
CREATE TABLE IF NOT EXISTS public.project_budgets (
    project_id text PRIMARY KEY, -- e.g. 'marketing', 'engineering', 'general'
    daily_limit_usd float DEFAULT 1.0, -- Hard stop after $1.00/day
    alert_threshold_usd float DEFAULT 0.8,
    created_at timestamptz DEFAULT now()
);

-- 2. Function: Check Spend (Fast Aggregation)
CREATE OR REPLACE FUNCTION check_daily_spend(target_project text)
RETURNS float
LANGUAGE plpgsql
AS $$
DECLARE
    total_spend float;
BEGIN
    SELECT COALESCE(SUM(cost_usd), 0)
    INTO total_spend
    FROM agent_logs
    WHERE (metadata->>'project_id')::text = target_project
    AND created_at > (now() - INTERVAL '24 hours');
    
    RETURN total_spend;
END;
$$;

-- Seed default budgets
INSERT INTO public.project_budgets (project_id, daily_limit_usd)
VALUES ('general', 2.0), ('engineering', 5.0)
ON CONFLICT DO NOTHING;