package harpyhpm

import (
	"bytes"
	"context"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"sync"
	"testing"
)

func TestFetchVerifiedTargetRequiresTrustedRootAndRejectsTampering(t *testing.T) {
	payload := []byte("HARPY HPM target fetched only after TUF metadata verification")
	repository, err := BuildRepository(payload)
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}

	metadataFiles := map[string][]byte{
		"/metadata/root.json":      repository.RootBytes,
		"/metadata/timestamp.json": repository.TimestampBytes,
		"/metadata/snapshot.json":  repository.SnapshotBytes,
		"/metadata/targets.json":   repository.TargetsBytes,
	}
	var payloadMu sync.RWMutex
	servedPayload := append([]byte(nil), payload...)

	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method != http.MethodGet {
			http.Error(w, "method not allowed", http.StatusMethodNotAllowed)
			return
		}
		if r.URL.Path == "/metadata/2.root.json" {
			http.NotFound(w, r)
			return
		}
		if data, ok := metadataFiles[r.URL.Path]; ok {
			w.Header().Set("Content-Type", "application/json")
			w.Header().Set("Content-Length", fmt.Sprintf("%d", len(data)))
			_, _ = w.Write(data)
			return
		}
		if r.URL.Path == "/targets/payload.bin" {
			payloadMu.RLock()
			data := append([]byte(nil), servedPayload...)
			payloadMu.RUnlock()
			w.Header().Set("Content-Type", "application/octet-stream")
			w.Header().Set("Content-Length", fmt.Sprintf("%d", len(data)))
			_, _ = w.Write(data)
			return
		}
		http.NotFound(w, r)
	}))
	defer server.Close()

	stateDir := t.TempDir()
	options := ClientOptions{
		MetadataURL:               server.URL + "/metadata",
		TargetsURL:                server.URL + "/targets",
		TrustedRoot:               repository.RootBytes,
		LocalMetadataDir:          filepath.Join(stateDir, "metadata"),
		LocalTargetsDir:           filepath.Join(stateDir, "targets-good"),
		AllowInsecureLoopbackHTTP: true,
	}

	verified, err := FetchVerifiedTarget(context.Background(), options, "payload.bin")
	if err != nil {
		t.Fatalf("FetchVerifiedTarget() error = %v", err)
	}
	if verified == nil || verified.Info == nil {
		t.Fatal("FetchVerifiedTarget() returned no authenticated target result")
	}
	if verified.Info.Path != "payload.bin" {
		t.Fatalf("verified target path = %q, want payload.bin", verified.Info.Path)
	}
	if !bytes.Equal(verified.Data, payload) {
		t.Fatalf("verified bytes = %q, want %q", verified.Data, payload)
	}
	onDisk, err := os.ReadFile(verified.Path)
	if err != nil {
		t.Fatalf("read verified target from cache: %v", err)
	}
	if !bytes.Equal(onDisk, payload) {
		t.Fatal("target cache contains bytes different from the verified payload")
	}

	payloadMu.Lock()
	servedPayload = append([]byte(nil), payload...)
	servedPayload[0] ^= 0x01
	payloadMu.Unlock()

	tamperedOptions := options
	tamperedOptions.LocalTargetsDir = filepath.Join(stateDir, "targets-tampered")
	if _, err := FetchVerifiedTarget(context.Background(), tamperedOptions, "payload.bin"); err == nil {
		t.Fatal("FetchVerifiedTarget() accepted target bytes with incorrect signed hashes")
	}
	tamperedPath := filepath.Join(tamperedOptions.LocalTargetsDir, "payload.bin")
	if _, err := os.Stat(tamperedPath); !os.IsNotExist(err) {
		t.Fatalf("tampered target must not be written to cache; stat error = %v", err)
	}
}

func TestFetchVerifiedTargetRejectsRemotePlainHTTPAndTraversal(t *testing.T) {
	for _, raw := range []string{
		"http://203.0.113.10/metadata",
		"http://localhost/metadata",
		"http://127.0.0.1/metadata",
	} {
		if _, err := validateRepositoryURL(raw, false); err == nil {
			t.Fatalf("validateRepositoryURL(%q, false) unexpectedly accepted plain HTTP", raw)
		}
	}
	if _, err := validateRepositoryURL("http://203.0.113.10/metadata", true); err == nil {
		t.Fatal("loopback-development mode accepted a non-loopback HTTP endpoint")
	}
	if _, err := validateRepositoryURL("https://user:password@example.com/metadata", false); err == nil {
		t.Fatal("repository URL with embedded credentials was accepted")
	}
	if _, err := validateRepositoryURL("https://example.com/metadata/../evil", false); err == nil {
		t.Fatal("repository URL with path traversal was accepted")
	}

	for _, target := range []string{
		"",
		"/etc/passwd",
		"../payload.bin",
		"nested/../../payload.bin",
		"nested//payload.bin",
		"nested\\payload.bin",
		".",
		"..",
	} {
		if err := validateTargetPath(target); err == nil {
			t.Fatalf("validateTargetPath(%q) unexpectedly succeeded", target)
		}
	}
	if err := validateTargetPath("releases/harpy-os-amd64.deb"); err != nil {
		t.Fatalf("valid relative TUF target path rejected: %v", err)
	}
}

func TestFetchVerifiedTargetRejectsSymlinkedCacheDirectory(t *testing.T) {
	repository, err := BuildRepository([]byte("trusted root cache symlink test"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}
	base := t.TempDir()
	realDir := filepath.Join(base, "real")
	if err := os.Mkdir(realDir, 0o700); err != nil {
		t.Fatalf("Mkdir(realDir) error = %v", err)
	}
	link := filepath.Join(base, "cache-link")
	if err := os.Symlink(realDir, link); err != nil {
		t.Skipf("symlink is unavailable in this environment: %v", err)
	}

	_, err = FetchVerifiedTarget(context.Background(), ClientOptions{
		MetadataURL:               "https://example.invalid/metadata",
		TargetsURL:                "https://example.invalid/targets",
		TrustedRoot:               repository.RootBytes,
		LocalMetadataDir:          link,
		LocalTargetsDir:           filepath.Join(base, "targets"),
	}, "payload.bin")
	if err == nil {
		t.Fatal("FetchVerifiedTarget() accepted a symlinked metadata cache directory")
	}
}
