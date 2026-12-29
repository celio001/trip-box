package boolking

import (
	"context"
	"errors"
	"fmt"
	"uuid"

	"github.com/celio001/tripbox/booking-orchestrator/pkg/logger"
)

type Repository interface {
	Create(ctx context.Context, booking Boolking) error
}

type BoolkingSvc struct {
	repo Repository
}

type boolkingSvc interface {
	Create(ctx context.Context, userID uuid.UUID) error
}

func NewBoolkingSvc(repo Repository) *BoolkingSvc {
	return &BoolkingSvc{
		repo: repo,
	}
}

func (s *BoolkingSvc) Create(ctx context.Context, userID uuid.UUID) error {
	
	b := NewBoolking(userID)

	log := logger.WithEvent("booking.create", "").
		With("booking.id", b.ID.String()).
		With("user.id", userID.String())

	if err := s.repo.Create(ctx, b); err != nil {
		if errors.Is(err, ErrDuplicateKey) {
			log.WithError(err, "business", "duplicate_key").Warn("booking already exists")
			return err
		}
		log.WithError(err, "infrastructure", "").Error("failed to create booking")
		return fmt.Errorf("create booking: %w", err)
	}

	log.Info("booking created")
	return nil
}
