package boolking

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"uuid"

	"github.com/celio001/tripbox/booking-orchestrator/internal/outbox"
	"github.com/celio001/tripbox/booking-orchestrator/internal/platform/database"
	"github.com/celio001/tripbox/booking-orchestrator/internal/platform/kafka"
	"github.com/celio001/tripbox/booking-orchestrator/pkg/logger"
)

type Repository interface {
	Create(ctx context.Context, booking Boolking) error
	CreateStep(ctx context.Context, step BoolkingStep) error
	BeginTx(ctx context.Context) (database.Tx, error)
	WithTx(tx database.Tx) Repository
}

// outboxSaver saves a message inside the caller's transaction.
type outboxRepo interface {
	Save(ctx context.Context, tx database.Tx, message outbox.Message) error
}

type CreateInput struct {
	UserID   uuid.UUID
	FlightID uuid.UUID
	HotelID  uuid.UUID
	CarID    *uuid.UUID
	Seats    int
}

const eventReserveFlight = "ReserveFlight"

// reserveFlightCommand is the payload flight-service expects.
type reserveFlightCommand struct {
	BookingID uuid.UUID `json:"booking_id"`
	FlightID  uuid.UUID `json:"flight_id"`
	Seats     int       `json:"seats"`
}

type BoolkingSvc struct {
	repo   Repository
	outbox outboxRepo
}

type boolkingSvc interface {
	Create(ctx context.Context, input CreateInput) error
}

func NewBoolkingSvc(repo Repository, outboxRepo outboxRepo) *BoolkingSvc {
	return &BoolkingSvc{
		repo:   repo,
		outbox: outboxRepo,
	}
}

func (s *BoolkingSvc) Create(ctx context.Context, input CreateInput) error {
	b := NewBoolking(input.UserID)

	log := logger.WithEvent("booking.create", "").
		With("booking.id", b.ID.String()).
		With("user.id", input.UserID.String())

	command := reserveFlightCommand{
		BookingID: b.ID,
		FlightID:  input.FlightID,
		Seats:     input.Seats,
	}

	payload, err := json.Marshal(command)
	if err != nil {
		log.WithError(err, "infrastructure", "").Error("failed to encode flight command")
		return fmt.Errorf("encode flight command: %w", err)
	}

	message := outbox.NewMessage(b.ID, eventReserveFlight, kafka.TopicFlightCommand, payload)

	steps := newBoolkingSteps(b.ID, input)

	tx, err := s.repo.BeginTx(ctx)
	if err != nil {
		log.WithError(err, "infrastructure", "").Error("failed to begin transaction")
		return fmt.Errorf("begin transaction: %w", err)
	}

	committed := false
	defer func() {
		if committed {
			return
		}

		rbErr := tx.Rollback(ctx)
		if rbErr != nil {
			log.WithError(rbErr, "infrastructure", "").Error("failed to rollback transaction")
		}
	}()

	repoTx := s.repo.WithTx(tx)

	err = repoTx.Create(ctx, b)
	if errors.Is(err, ErrDuplicateKey) {
		log.WithError(err, "business", "duplicate_key").Warn("booking already exists")
		return err
	}
	if err != nil {
		log.WithError(err, "infrastructure", "").Error("failed to create booking")
		return fmt.Errorf("create booking: %w", err)
	}

	for _, step := range steps {
		err = repoTx.CreateStep(ctx, step)
		if err != nil {
			log.WithError(err, "infrastructure", "").Error("failed to create booking step")
			return fmt.Errorf("create %s step: %w", step.Step, err)
		}
	}

	err = s.outbox.Save(ctx, tx, message)
	if err != nil {
		log.WithError(err, "infrastructure", "").Error("failed to save outbox message")
		return fmt.Errorf("create outbox message: %w", err)
	}

	err = tx.Commit(ctx)
	if err != nil {
		log.WithError(err, "infrastructure", "").Error("failed to commit transaction")
		return fmt.Errorf("commit transaction: %w", err)
	}
	committed = true

	log.Info("booking created")
	return nil
}

// newBoolkingSteps returns the saga steps; only flight starts as requested.
func newBoolkingSteps(boolkingID uuid.UUID, input CreateInput) []BoolkingStep {
	flight := NewBoolkingStep(boolkingID, StepFlight, &input.FlightID)
	flight.Status = BoolkingStepStatusRequested

	hotel := NewBoolkingStep(boolkingID, StepHotel, &input.HotelID)
	steps := []BoolkingStep{flight, hotel}

	if input.CarID != nil {
		car := NewBoolkingStep(boolkingID, StepCar, input.CarID)
		steps = append(steps, car)
	}

	payment := NewBoolkingStep(boolkingID, StepPayment, nil)
	steps = append(steps, payment)

	return steps
}
