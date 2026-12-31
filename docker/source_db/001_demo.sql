CREATE TABLE customers (
    id integer PRIMARY KEY,
    email text NOT NULL UNIQUE,
    segment text NOT NULL,
    created_at timestamptz NOT NULL
);
CREATE TABLE orders (
    id integer PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES customers(id),
    amount numeric(10, 2) NOT NULL,
    status text NOT NULL,
    created_at timestamptz NOT NULL
);
INSERT INTO customers (id, email, segment, created_at)
SELECT i, 'customer' || i || '@example.test',
       (ARRAY['consumer', 'business', 'enterprise'])[1 + (i % 3)],
       now() - (i || ' hours')::interval
FROM generate_series(1, 200) AS i;
INSERT INTO orders (id, customer_id, amount, status, created_at)
SELECT i, 1 + (i % 200), (25 + (i % 450))::numeric(10, 2),
       (ARRAY['paid', 'shipped', 'pending', 'refunded'])[1 + (i % 4)],
       now() - (i || ' minutes')::interval
FROM generate_series(1, 1200) AS i;
CREATE TABLE demo_quality_probe (
    id integer PRIMARY KEY,
    email text NOT NULL UNIQUE,
    amount numeric(10, 2) NOT NULL,
    created_at timestamptz NOT NULL
);
INSERT INTO demo_quality_probe (id, email, amount, created_at)
SELECT i, 'probe' || i || '@example.test', (10 + i)::numeric(10, 2),
       now() - (i || ' minutes')::interval
FROM generate_series(1, 300) AS i;
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'demo_ro') THEN
        ALTER ROLE demo_ro WITH LOGIN PASSWORD 'demo-readonly';
    ELSE
        CREATE ROLE demo_ro LOGIN PASSWORD 'demo-readonly';
    END IF;
END
$$;
GRANT CONNECT ON DATABASE shop TO demo_ro;
GRANT USAGE ON SCHEMA public TO demo_ro;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO demo_ro;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO demo_ro;
