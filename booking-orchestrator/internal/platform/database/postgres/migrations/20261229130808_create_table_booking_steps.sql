-- +goose Up
CREATE TABLE booking_steps (
    booking_id     UUID NOT NULL REFERENCES bookings(id),
    step           TEXT NOT NULL,  -- FLIGHT, HOTEL, CAR, PAYMENT
    status         TEXT NOT NULL,
    item_id        UUID,           -- o que o usuário escolheu (voo, quarto, carro)
    reservation_id UUID,           -- o que o serviço devolveu
    failure_reason TEXT,
    updated_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (booking_id, step)
);

-- +goose Down
DROP TABLE booking_steps;
