package repository

import (
	"context"
	"errors"
	"fmt"

	"github.com/celio001/tripbox/booking-orchestrator/internal/boolking"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
)

const (
	uniqueViolationCode = "23505"

	createBoolking = `
		INSERT INTO boolking (id, user_id, failure_reason, created_at, updated_at)
		VALUES ($1, $2, $3, $4, $5)
	`
)

type BoolkingRepo struct {
	pool *pgxpool.Pool
}

type boolkingRepo interface {
	Create(ctx context.Context, booking boolking.Boolking) error
}

func NewBoolkingRepo(pool *pgxpool.Pool) *BoolkingRepo {
	return &BoolkingRepo{
		pool: pool,
	}
}

func (r *BoolkingRepo) Create(ctx context.Context, booking boolking.Boolking) error {

	err := withTx(ctx, r.pool, func(tx pgx.Tx) error {
		_, err := tx.Exec(ctx, createBoolking, booking.ID, booking.UserID, booking.FailureReason, booking.CreatedAt, booking.UpdatedAt)
		return err
	})

	var pgErr *pgconn.PgError
	if errors.As(err, &pgErr) && pgErr.Code == uniqueViolationCode {
		return fmt.Errorf("%w: %w", boolking.ErrDuplicateKey, err)
	}

	return err
}
