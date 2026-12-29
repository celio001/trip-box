package response

import (
	"encoding/json"
	"net/http"
)

// ErrorBody is the format of every error response.
type ErrorBody struct {
	Error ErrorDetail `json:"error"`
}

// ErrorDetail carries the code the front translates.
type ErrorDetail struct {
	Code string `json:"code"`
}

// JSON writes the value as JSON with the given status.
func JSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}

// NoContent answers 204 with no body.
func NoContent(w http.ResponseWriter) {
	w.WriteHeader(http.StatusNoContent)
}

// Error writes {"error":{"code":"..."}} with the given status; the internal message never reaches the client.
func Error(w http.ResponseWriter, status int, code string) {
	JSON(w, status, ErrorBody{Error: ErrorDetail{Code: code}})
}