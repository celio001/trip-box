package boolking

import (
	"time"
	"uuid"
)

type BoolkingStep struct {
	BoolkingID    uuid.UUID          `json:"booking_id"`
	Step          StepName           `json:"step"`
	Status        BoolkingStepStatus `json:"status"`
	ItemID        *uuid.UUID         `json:"item_id"`
	ReservationID *uuid.UUID         `json:"reservation_id"`
	FailureReason *string            `json:"failure_reason"`
	UpdatedAt     time.Time          `json:"updated_at"`
}

type StepName string

const (
	StepFlight  StepName = "FLIGHT"
	StepHotel   StepName = "HOTEL"
	StepCar     StepName = "CAR"
	StepPayment StepName = "PAYMENT"
)

type BoolkingStepStatus string

const (
	BoolkingStepStatusWaiting      BoolkingStepStatus = "WAITING"
	BoolkingStepStatusRequested    BoolkingStepStatus = "REQUESTED"
	BoolkingStepStatusDone         BoolkingStepStatus = "DONE"
	BoolkingStepStatusRejected     BoolkingStepStatus = "REJECTED"
	BoolkingStepStatusCompensating BoolkingStepStatus = "COMPENSATING"
	BoolkingStepStatusCompensated  BoolkingStepStatus = "COMPENSATED"
)

// NewBoolkingStep starts a step as waiting; itemID is nil for payment.
func NewBoolkingStep(boolkingID uuid.UUID, step StepName, itemID *uuid.UUID) BoolkingStep {
	return BoolkingStep{
		BoolkingID: boolkingID,
		Step:       step,
		Status:     BoolkingStepStatusWaiting,
		ItemID:     itemID,
		UpdatedAt:  time.Now(),
	}
}
