package config

import (
	"os"
	"strconv"
	"time"
)

type Config struct {
	App      App            `mapstructure:"app"`
	Postgres PostgresConfig `mapstructure:"postgres"`
}

type App struct {
	Addr string
	Env  string
}

type PostgresConfig struct {
	Dsn               string        `mapstructure:"dsn"`
	MaxConns          int32         `mapstructure:"max_conns"`
	MinConns          int32         `mapstructure:"min_conns"`
	MaxConnLifetime   time.Duration `mapstructure:"max_conn_lifetime"`
	MaxConnIdleTime   time.Duration `mapstructure:"max_conn_idle_time"`
	HealthCheckPeriod time.Duration `mapstructure:"health_check_period"`
	ConnectTimeout    time.Duration `mapstructure:"connect_timeout"`
}

func LoadEnvs() *Config {
	return &Config{
		App: App{
			Addr: getEnv("APP_ADDR", ":8080"),
			Env:  getEnv("APP_ENV", "development"),
		},
		Postgres: PostgresConfig{
			Dsn:               getEnv("POSTGRES_DSN", "postgres://postgres:postgres@localhost:5432/postgres?sslmode=disable"),
			MaxConns:          getEnvInt32("POSTGRES_MAX_CONNS", 10),
			MinConns:          getEnvInt32("POSTGRES_MIN_CONNS", 2),
			MaxConnLifetime:   getEnvDuration("POSTGRES_MAX_CONN_LIFETIME", time.Hour),
			MaxConnIdleTime:   getEnvDuration("POSTGRES_MAX_CONN_IDLE_TIME", 30*time.Minute),
			HealthCheckPeriod: getEnvDuration("POSTGRES_HEALTH_CHECK_PERIOD", time.Minute),
			ConnectTimeout:    getEnvDuration("POSTGRES_CONNECT_TIMEOUT", 5*time.Second),
		},
	}
}

// getEnv returns the variable, or the fallback when it is unset or empty.
func getEnv(key, fallback string) string {
	if value := os.Getenv(key); value != "" {
		return value
	}
	return fallback
}

// getEnvInt32 returns the variable as a 32-bit integer, or the fallback when it is unset, empty or not a number.
func getEnvInt32(key string, fallback int32) int32 {
	if n, err := strconv.ParseInt(os.Getenv(key), 10, 32); err == nil {
		return int32(n)
	}
	return fallback
}

// getEnvUint64 returns the variable as an unsigned integer, or the fallback when it is unset, empty or not a number.
func getEnvUint64(key string, fallback uint64) uint64 {
	if n, err := strconv.ParseUint(os.Getenv(key), 10, 64); err == nil {
		return n
	}
	return fallback
}

// getEnvDuration returns the variable as a duration such as "30s" or "1h", or the fallback when it is unset, empty or invalid.
func getEnvDuration(key string, fallback time.Duration) time.Duration {
	if d, err := time.ParseDuration(os.Getenv(key)); err == nil {
		return d
	}
	return fallback
}
