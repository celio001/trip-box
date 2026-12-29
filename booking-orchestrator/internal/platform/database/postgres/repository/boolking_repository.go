package repository

import (
	"context"
	"errors"
	"fmt"

	"github.com/celio001/tripbox/booking-orchestrator/internal/boolking"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
)

const (
	uniqueViolationCode = "23505"

	createBoolking = `
		INSERT INTO bookings (id, user_id, failure_reason, created_at, updated_at)
		VALUES ($1, $2, $3, $4, $5)
	`

	createBoolkingStep = `
		INSERT INTO booking_steps (booking_id, step, status, item_id, reservation_id, failure_reason, updated_at)
		VALUES ($1, $2, $3, $4, $5, $6, $7)
	`
)

type BoolkingRepo struct {
	pool *pgxpool.Pool
	db   querier
}

var _ boolking.Repository = (*BoolkingRepo)(nil)

func NewBoolkingRepo(pool *pgxpool.Pool) *BoolkingRepo {
	return &BoolkingRepo{
		pool: pool,
		db:   pool,
	}
}

func (r *BoolkingRepo) Create(ctx context.Context, booking boolking.Boolking) error {
	_, err := r.db.Exec(ctx, createBoolking, booking.ID, booking.UserID, booking.FailureReason, booking.CreatedAt, booking.UpdatedAt)

	var pgErr *pgconn.PgError
	if errors.As(err, &pgErr) && pgErr.Code == uniqueViolationCode {
		return fmt.Errorf("%w: %w", boolking.ErrDuplicateKey, err)
	}
	if err != nil {
		return fmt.Errorf("insert booking: %w", err)
	}

	return nil
}

func (r *BoolkingRepo) CreateStep(ctx context.Context, step boolking.BoolkingStep) error {
	_, err := r.db.Exec(ctx, createBoolkingStep, step.BoolkingID, step.Step, step.Status,
		step.ItemID, step.ReservationID, step.FailureReason, step.UpdatedAt)

	var pgErr *pgconn.PgError
	if errors.As(err, &pgErr) && pgErr.Code == uniqueViolationCode {
		return fmt.Errorf("%w: %w", boolking.ErrDuplicateKey, err)
	}
	if err != nil {
		return fmt.Errorf("insert booking step: %w", err)
	}

	return nil
}
