package main

import (
	"flag"
	"fmt"
	"os"
	"path/filepath"

	"github.com/v1ctor0x7z/harpy-hpm-tuf-poc"
)

func main() {
	outputDirectory := flag.String("out", "tuf-repository", "directory for public TUF metadata and the test payload")
	flag.Parse()

	payload := []byte("HARPY HPM — ephemeral TAP 21 ML-DSA-65 proof-of-concept payload\n")
	repository, err := harpyhpm.BuildRepository(payload)
	if err != nil {
		fmt.Fprintln(os.Stderr, "create proof repository:", err)
		os.Exit(1)
	}

	if err := os.MkdirAll(*outputDirectory, 0o755); err != nil {
		fmt.Fprintln(os.Stderr, "create output directory:", err)
		os.Exit(1)
	}
	files := map[string][]byte{
		"root.json":      repository.RootBytes,
		"targets.json":   repository.TargetsBytes,
		"snapshot.json":  repository.SnapshotBytes,
		"timestamp.json": repository.TimestampBytes,
		"payload.bin":    repository.Payload,
	}
	for name, data := range files {
		path := filepath.Join(*outputDirectory, name)
		if err := os.WriteFile(path, data, 0o644); err != nil {
			fmt.Fprintln(os.Stderr, "write", path, ":", err)
			os.Exit(1)
		}
	}

	fmt.Println("TUF TAP 21 ML-DSA-65 proof repository created and verified.")
	fmt.Println("Four role-separated ephemeral private keys were held in memory only.")
	fmt.Println("Output contains public metadata and a test payload; it is not a production repository.")
	fmt.Println("Location:", *outputDirectory)
}
