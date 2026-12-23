package harpyhpm

import (
	"net/http"
	"net/http/httptest"
	"sync/atomic"
	"testing"
)

func TestSecureTUFHTTPClientDoesNotFollowRedirects(t *testing.T) {
	var destinationHits atomic.Int32
	destination := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		destinationHits.Add(1)
		w.WriteHeader(http.StatusNoContent)
	}))
	defer destination.Close()

	origin := httptest.NewServer(http.RedirectHandler(destination.URL, http.StatusFound))
	defer origin.Close()

	request, err := http.NewRequest(http.MethodGet, origin.URL, nil)
	if err != nil {
		t.Fatalf("NewRequest() error = %v", err)
	}

	response, err := newSecureTUFHTTPClient().Do(request)
	if err != nil {
		t.Fatalf("HTTP request to redirecting repository endpoint failed: %v", err)
	}
	defer response.Body.Close()

	if response.StatusCode != http.StatusFound {
		t.Fatalf("response status = %d, want %d", response.StatusCode, http.StatusFound)
	}
	if response.Request == nil || response.Request.URL.String() != origin.URL {
		t.Fatalf("request followed redirect unexpectedly; final request = %#v", response.Request)
	}
	if got := destinationHits.Load(); got != 0 {
		t.Fatalf("redirect destination received %d requests, want 0", got)
	}
}
