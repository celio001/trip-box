-- +goose Up
CREATE TABLE bookings (
    id             UUID PRIMARY KEY,
    user_id        UUID NOT NULL,
    status         TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'CONFIRMED', 'COMPENSATING', 'CANCELLED', 'FAILED')),
    failure_reason TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- +goose Down
DROP TABLE bookings;
