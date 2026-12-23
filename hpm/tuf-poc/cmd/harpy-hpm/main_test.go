package main

import (
	"bytes"
	"os"
	"path/filepath"
	"testing"
)

func TestReadTrustedRootRequiresRegularBoundedFile(t *testing.T) {
	dir := t.TempDir()
	rootPath := filepath.Join(dir, "root.json")
	expected := []byte("{\"signed\":{\"_type\":\"root\"}}")
	if err := os.WriteFile(rootPath, expected, 0o600); err != nil {
		t.Fatalf("WriteFile(root) error = %v", err)
	}

	got, err := readTrustedRoot(rootPath)
	if err != nil {
		t.Fatalf("readTrustedRoot() error = %v", err)
	}
	if !bytes.Equal(got, expected) {
		t.Fatalf("readTrustedRoot() = %q, want %q", got, expected)
	}

	linkPath := filepath.Join(dir, "root-link.json")
	if err := os.Symlink(rootPath, linkPath); err == nil {
		if _, err := readTrustedRoot(linkPath); err == nil {
			t.Fatal("readTrustedRoot() accepted a symlink")
		}
	} else {
		t.Logf("symlink test skipped: %v", err)
	}

	largePath := filepath.Join(dir, "large-root.json")
	large := make([]byte, maxRootBytes+1)
	if err := os.WriteFile(largePath, large, 0o600); err != nil {
		t.Fatalf("WriteFile(large root) error = %v", err)
	}
	if _, err := readTrustedRoot(largePath); err == nil {
		t.Fatal("readTrustedRoot() accepted a file larger than the root metadata limit")
	}
}

func TestRunRequiresPinnedTrustAndRepositoryArguments(t *testing.T) {
	var stdout, stderr bytes.Buffer
	if err := run(nil, &stdout, &stderr); err == nil {
		t.Fatal("run() succeeded without a trusted root and repository URLs")
	}
}
