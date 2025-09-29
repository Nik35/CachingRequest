-- Migration: Create partitioned requests table by created_at (monthly)

CREATE TABLE IF NOT EXISTS requests (
    id UUID PRIMARY KEY,
    request_type VARCHAR NOT NULL,
    requested_by VARCHAR NOT NULL,
    created_at TIMESTAMP NOT NULL,
    details JSON,
    status VARCHAR NOT NULL,
    pre_validation_checks JSON,
    post_validation_checks JSON
) PARTITION BY RANGE (created_at);
