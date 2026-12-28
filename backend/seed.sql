SELECT pg_advisory_xact_lock(hashtext('deployment-incident-console:seed'));

CREATE TABLE IF NOT EXISTS deployment_events (
    id text PRIMARY KEY,
    service text NOT NULL,
    version text NOT NULL,
    deployed_at timestamptz NOT NULL
);

CREATE TABLE IF NOT EXISTS latency_metrics (
    id text PRIMARY KEY,
    service text NOT NULL,
    endpoint text NOT NULL,
    version text NOT NULL,
    window_start timestamptz NOT NULL,
    window_end timestamptz NOT NULL CHECK (window_end > window_start),
    p95_ms integer NOT NULL CHECK (p95_ms >= 0)
);

CREATE TABLE IF NOT EXISTS request_logs (
    id text PRIMARY KEY,
    service text NOT NULL,
    endpoint text NOT NULL,
    version text NOT NULL,
    occurred_at timestamptz NOT NULL,
    duration_ms integer NOT NULL CHECK (duration_ms >= 0),
    message text NOT NULL
);

INSERT INTO deployment_events (id, service, version, deployed_at) VALUES
    ('demo-checkout-deploy-v2', 'checkout-api', 'v2', '2026-01-15 12:00:00+00')
ON CONFLICT (id) DO UPDATE SET
    (service, version, deployed_at) =
    (EXCLUDED.service, EXCLUDED.version, EXCLUDED.deployed_at);

INSERT INTO latency_metrics (id, service, endpoint, version, window_start, window_end, p95_ms) VALUES
    ('demo-checkout-v1-p95', 'checkout-api', '/checkout', 'v1',
     '2026-01-15 11:50:00+00', '2026-01-15 12:00:00+00', 110),
    ('demo-checkout-v2-p95', 'checkout-api', '/checkout', 'v2',
     '2026-01-15 12:00:00+00', '2026-01-15 12:10:00+00', 820),
    ('demo-cart-v1-p95', 'checkout-api', '/cart', 'v1',
     '2026-01-15 11:50:00+00', '2026-01-15 12:00:00+00', 90),
    ('demo-cart-v2-p95', 'checkout-api', '/cart', 'v2',
     '2026-01-15 12:00:00+00', '2026-01-15 12:10:00+00', 90)
ON CONFLICT (id) DO UPDATE SET
    (service, endpoint, version, window_start, window_end, p95_ms) =
    (EXCLUDED.service, EXCLUDED.endpoint, EXCLUDED.version,
     EXCLUDED.window_start, EXCLUDED.window_end, EXCLUDED.p95_ms);

INSERT INTO request_logs (id, service, endpoint, version, occurred_at, duration_ms, message) VALUES
    ('demo-checkout-log-v1', 'checkout-api', '/checkout', 'v1', '2026-01-15 11:55:00+00',
     102, 'Request completed'),
    ('demo-checkout-log-v2-a', 'checkout-api', '/checkout', 'v2', '2026-01-15 12:03:00+00',
     812, 'Slow database query fetching cart items took 702 ms'),
    ('demo-checkout-log-v2-b', 'checkout-api', '/checkout', 'v2', '2026-01-15 12:06:00+00',
     854, 'Slow database query fetching cart items took 740 ms'),
    ('demo-cart-log-v1', 'checkout-api', '/cart', 'v1', '2026-01-15 11:56:00+00',
     76, 'Request completed'),
    ('demo-cart-log-v2', 'checkout-api', '/cart', 'v2', '2026-01-15 12:04:00+00',
     79, 'Request completed')
ON CONFLICT (id) DO UPDATE SET
    (service, endpoint, version, occurred_at, duration_ms, message) =
    (EXCLUDED.service, EXCLUDED.endpoint, EXCLUDED.version,
     EXCLUDED.occurred_at, EXCLUDED.duration_ms, EXCLUDED.message);
