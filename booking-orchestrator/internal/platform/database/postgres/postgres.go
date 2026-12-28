package postgres

import (
	"cmp"
	"context"
	"fmt"
	"time"

	"github.com/celio001/tripbox/booking-orchestrator/config"
	"github.com/jackc/pgx/v5/pgxpool"
)

const (
	defaultMaxConns          = 10
	defaultMinConns          = 2
	defaultMaxConnLifetime   = time.Hour
	defaultMaxConnIdleTime   = 30 * time.Minute
	defaultHealthCheckPeriod = time.Minute
	defaultConnectTimeout    = 5 * time.Second
)

func NewPool(ctx context.Context, cfg config.PostgresConfig) (*pgxpool.Pool, error) {
	pgConfig, err := pgxpool.ParseConfig(cfg.Dsn)
	if err != nil {
		return nil, fmt.Errorf("parse postgres config: %w", err)
	}

	pgConfig.MaxConns = cmp.Or(cfg.MaxConns, defaultMaxConns)
	pgConfig.MinConns = cmp.Or(cfg.MinConns, defaultMinConns)
	pgConfig.MaxConnLifetime = cmp.Or(cfg.MaxConnLifetime, defaultMaxConnLifetime)
	pgConfig.MaxConnIdleTime = cmp.Or(cfg.MaxConnIdleTime, defaultMaxConnIdleTime)
	pgConfig.HealthCheckPeriod = cmp.Or(cfg.HealthCheckPeriod, defaultHealthCheckPeriod)
	pgConfig.ConnConfig.ConnectTimeout = cmp.Or(cfg.ConnectTimeout, defaultConnectTimeout)
	if pgConfig.MinConns > pgConfig.MaxConns {
		return nil, fmt.Errorf("postgres pool: min connections (%d) above max connections (%d)", pgConfig.MinConns, pgConfig.MaxConns)
	}

	pool, err := pgxpool.NewWithConfig(ctx, pgConfig)
	if err != nil {
		return nil, err
	}

	if err := pool.Ping(ctx); err != nil {
		pool.Close()
		return nil, err
	}

	return pool, nil
}
