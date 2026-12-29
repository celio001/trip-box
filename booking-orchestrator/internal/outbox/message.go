package outbox

import (
	"context"
	"encoding/json"
	"time"
	"uuid"

	"github.com/celio001/tripbox/booking-orchestrator/internal/platform/database"
)

type Message struct {
	ID          uuid.UUID
	AggregateID uuid.UUID
	EventType   string
	Topic       string
	MessageKey  string
	Payload     json.RawMessage
	Headers     json.RawMessage
	CreatedAt   time.Time
}

type Repository interface {
	Create(ctx context.Context, message Message) error
	WithTx(tx database.Tx) Repository
}

// NewMessage keys the message by aggregate, so its messages stay in one partition.
func NewMessage(aggregateID uuid.UUID, eventType, topic string, payload json.RawMessage) Message {
	return Message{
		ID:          uuid.New(),
		AggregateID: aggregateID,
		EventType:   eventType,
		Topic:       topic,
		MessageKey:  aggregateID.String(),
		Payload:     payload,
		Headers:     json.RawMessage(`{}`),
		CreatedAt:   time.Now(),
	}
}
