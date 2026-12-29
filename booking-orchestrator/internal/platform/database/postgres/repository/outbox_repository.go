package repository

import (
	"context"
	"fmt"

	"github.com/celio001/tripbox/booking-orchestrator/internal/outbox"
	"github.com/celio001/tripbox/booking-orchestrator/internal/platform/database"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

const createOutboxMessage = `
	INSERT INTO outbox_messages (id, aggregate_id, event_type, topic, message_key, payload, headers, created_at)
	VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
`

type OutboxRepo struct {
	db querier
}

var _ outbox.Repository = (*OutboxRepo)(nil)

func NewOutboxRepo(pool *pgxpool.Pool) *OutboxRepo {
	return &OutboxRepo{
		db: pool,
	}
}

// WithTx expects a tx returned by BoolkingRepo.BeginTx and panics otherwise.
func (r *OutboxRepo) WithTx(tx database.Tx) outbox.Repository {
	pgxTx := tx.(pgx.Tx)

	return &OutboxRepo{db: pgxTx}
}

func (r *OutboxRepo) Create(ctx context.Context, message outbox.Message) error {
	_, err := r.db.Exec(ctx, createOutboxMessage, message.ID, message.AggregateID, message.EventType,
		message.Topic, message.MessageKey, message.Payload, message.Headers, message.CreatedAt)
	if err != nil {
		return fmt.Errorf("insert outbox message: %w", err)
	}

	return nil
}
