-- Maintenance Function
CREATE OR REPLACE FUNCTION prune_system_logs()
RETURNS void
LANGUAGE plpgsql
AS $$
BEGIN
    -- Delete logs older than 90 days
    DELETE FROM agent_logs WHERE created_at < NOW() - INTERVAL '90 days';
    
    -- Delete router cache older than 30 days (Concepts change)
    DELETE FROM router_cache WHERE created_at < NOW() - INTERVAL '30 days';
END;
$$;