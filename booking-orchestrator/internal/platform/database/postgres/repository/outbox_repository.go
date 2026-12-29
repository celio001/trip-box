package repository

import (
	"context"
	"fmt"

	"github.com/celio001/tripbox/booking-orchestrator/internal/outbox"
	"github.com/celio001/tripbox/booking-orchestrator/internal/platform/database"
	"github.com/jackc/pgx/v5"
)

const createOutboxMessage = `
	INSERT INTO outbox_messages (id, aggregate_id, event_type, topic, message_key, payload, headers, created_at)
	VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
`

type OutboxRepo struct{}

func NewOutboxRepo() *OutboxRepo {
	return &OutboxRepo{}
}

// Save inserts the message inside a tx returned by BoolkingRepo.BeginTx.
func (r *OutboxRepo) Save(ctx context.Context, tx database.Tx, message outbox.Message) error {
	pgxTx, ok := tx.(pgx.Tx)
	if !ok {
		return fmt.Errorf("save outbox message: unexpected tx type %T", tx)
	}

	_, err := pgxTx.Exec(ctx, createOutboxMessage, message.ID, message.AggregateID, message.EventType,
		message.Topic, message.MessageKey, message.Payload, message.Headers, message.CreatedAt)
	if err != nil {
		return fmt.Errorf("insert outbox message: %w", err)
	}

	return nil
}
