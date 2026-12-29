package boolking

import (
	"errors"
	"time"
	"uuid"
)

var ErrDuplicateKey = errors.New("duplicate key")

type Boolking struct {
	ID            uuid.UUID `json:"id"`
	UserID        uuid.UUID `json:"user_id"`
	Status        string    `json:"status"`
	FailureReason string    `json:"failure_reason"`
	CreatedAt     time.Time `json:"created_at"`
	UpdatedAt     time.Time `json:"updated_at"`
}

type BoolkingStatus string

const (
	BoolkingStatusPending     BoolkingStatus = "PENDING"
	BoolkingStatusConfirmed   BoolkingStatus = "CONFIRMED"
	BoolkingStatusCompensated BoolkingStatus = "COMPENSATED"
	BoolkingStatusCancelled   BoolkingStatus = "CANCELLED"
	BoolkingStatusFailed      BoolkingStatus = "FAILED"
)

func NewBoolking(userID uuid.UUID) Boolking {
	return Boolking{
		ID:        uuid.New(),
		UserID:    userID,
		Status:    string(BoolkingStatusPending),
		CreatedAt: time.Now(),
		UpdatedAt: time.Now(),
	}
}
