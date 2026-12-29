package repository

import (
	"context"
	"fmt"

	"github.com/celio001/tripbox/booking-orchestrator/internal/boolking"
	"github.com/celio001/tripbox/booking-orchestrator/internal/platform/database"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

// querier is satisfied by both the pool and a transaction.
type querier interface {
	Exec(ctx context.Context, sql string, args ...any) (pgconn.CommandTag, error)
}

func (r *BoolkingRepo) BeginTx(ctx context.Context) (database.Tx, error) {
	tx, err := r.pool.Begin(ctx)
	if err != nil {
		return nil, fmt.Errorf("begin: %w", err)
	}

	return tx, nil
}

// WithTx expects a tx returned by BeginTx and panics otherwise.
func (r *BoolkingRepo) WithTx(tx database.Tx) boolking.Repository {
	pgxTx := tx.(pgx.Tx)

	return &BoolkingRepo{pool: r.pool, db: pgxTx}
}
