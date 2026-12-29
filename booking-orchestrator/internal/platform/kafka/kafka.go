package kafka

import (
	"time"

	kafkago "github.com/segmentio/kafka-go"
)

const (
	TopicFlightCommand = "flight.command"
	TopicFlightReplies = "flight.replies"

	TopicHotelCommand = "hotel.command"
	TopicHotelReplies = "hotel.replies"

	TopicCarCommand = "car.command"
	TopicCarReplies = "car.replies"

	TopicPaymentCommand = "payment.command"
	TopicPaymentReplies = "payment.replies"
)


func NewWriter(brokers []string, topic string) *kafkago.Writer {
	return &kafkago.Writer{
		Addr:         kafkago.TCP(brokers...),
		Topic:        topic,
		Balancer:     &kafkago.Hash{},
		BatchTimeout: 10 * time.Millisecond,
		RequiredAcks: kafkago.RequireAll,
	}
}

func NewReader(brokers []string, topic, groupID string) *kafkago.Reader {
	return kafkago.NewReader(kafkago.ReaderConfig{
		Brokers:  brokers,
		Topic:    topic,
		GroupID:  groupID,
		MinBytes: 1,
		MaxBytes: 10 << 20,
	})
}
