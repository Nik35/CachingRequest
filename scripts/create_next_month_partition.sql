-- Script: Create next month's partition for requests table (run monthly)
DO $$
DECLARE
    next_month date := date_trunc('month', now()) + interval '1 month';
    next_month_str text := to_char(next_month, 'YYYY_MM');
    start_date text := to_char(next_month, 'YYYY-MM-01');
    end_date text := to_char(next_month + interval '1 month', 'YYYY-MM-01');
    partition_name text := 'requests_' || next_month_str;
BEGIN
    EXECUTE format('
        CREATE TABLE IF NOT EXISTS %I PARTITION OF requests
        FOR VALUES FROM (%L) TO (%L);',
        partition_name, start_date, end_date
    );
    -- Add indexes for the new partition
    EXECUTE format('CREATE INDEX IF NOT EXISTS ix_requests_status_%s ON %I (status);', next_month_str, partition_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS ix_requests_created_at_%s ON %I (created_at);', next_month_str, partition_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS ix_requests_requested_by_%s ON %I (requested_by);', next_month_str, partition_name);
    EXECUTE format('CREATE INDEX IF NOT EXISTS ix_requests_request_type_%s ON %I (request_type);', next_month_str, partition_name);
END $$;

-- Schedule this script to run at the start of each month (via cron, pgAgent, or manually)
