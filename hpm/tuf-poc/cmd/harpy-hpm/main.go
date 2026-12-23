package main

import (
	"context"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
	"time"

	harpyhpm "github.com/v1ctor0x7z/harpy-hpm-tuf-poc"
)

const maxRootBytes = harpyhpm.MaxTrustedRootBytes

func main() {
	if err := run(os.Args[1:], os.Stdout, os.Stderr); err != nil {
		fmt.Fprintln(os.Stderr, "harpy-hpm:", err)
		os.Exit(1)
	}
}

func run(args []string, stdout, stderr io.Writer) error {
	flags := flag.NewFlagSet("harpy-hpm", flag.ContinueOnError)
	flags.SetOutput(stderr)

	trustedRootPath := flags.String("trusted-root", "", "path to an out-of-band trusted TUF root.json")
	metadataURL := flags.String("metadata-url", "", "HTTPS base URL for TUF metadata")
	targetsURL := flags.String("targets-url", "", "HTTPS base URL for target downloads")
	targetPath := flags.String("target", "", "relative TUF target path to fetch and verify")
	stateDirectory := flags.String("state-dir", "", "private HPM metadata/target cache directory")
	allowLoopbackHTTP := flags.Bool("allow-insecure-loopback-http", false,
		"allow plain HTTP only for IP-literal loopback development servers")

	if err := flags.Parse(args); err != nil {
		return err
	}
	if flags.NArg() != 0 {
		return errors.New("unexpected positional arguments")
	}
	if *trustedRootPath == "" || *metadataURL == "" || *targetsURL == "" || *targetPath == "" {
		flags.Usage()
		return errors.New("--trusted-root, --metadata-url, --targets-url and --target are required")
	}

	home, err := os.UserHomeDir()
	if err != nil {
		return fmt.Errorf("locate user home directory: %w", err)
	}
	if strings.TrimSpace(*stateDirectory) == "" {
		*stateDirectory = filepath.Join(home, ".cache", "harpy", "hpm")
	}
	rootBytes, err := readTrustedRoot(*trustedRootPath)
	if err != nil {
		return err
	}
	if *allowLoopbackHTTP {
		fmt.Fprintln(stderr, "WARNING: insecure loopback HTTP enabled for local development only.")
	}

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Minute)
	defer cancel()

	target, err := harpyhpm.FetchVerifiedTarget(ctx, harpyhpm.ClientOptions{
		MetadataURL:               *metadataURL,
		TargetsURL:                *targetsURL,
		TrustedRoot:               rootBytes,
		LocalMetadataDir:          filepath.Join(*stateDirectory, "metadata"),
		LocalTargetsDir:           filepath.Join(*stateDirectory, "targets"),
		AllowInsecureLoopbackHTTP: *allowLoopbackHTTP,
	}, *targetPath)
	if err != nil {
		return err
	}

	fmt.Fprintf(stdout, "TUF metadata verified and target authenticated.\n")
	fmt.Fprintf(stdout, "Target: %s\n", *targetPath)
	fmt.Fprintf(stdout, "Bytes: %d\n", len(target.Data))
	fmt.Fprintf(stdout, "Verified cache path: %s\n", target.Path)
	fmt.Fprintln(stdout, "No package was installed or executed.")
	return nil
}

func readTrustedRoot(path string) ([]byte, error) {
	info, err := os.Lstat(path)
	if err != nil {
		return nil, fmt.Errorf("inspect trusted root %q: %w", path, err)
	}
	if info.Mode()&os.ModeSymlink != 0 || !info.Mode().IsRegular() {
		return nil, errors.New("trusted root must be a regular file, not a symlink or device")
	}
	if info.Mode().Perm()&0o022 != 0 {
		return nil, errors.New("trusted root must not be writable by group or other users")
	}
	if info.Size() <= 0 || info.Size() > maxRootBytes {
		return nil, fmt.Errorf("trusted root file must be between 1 and %d bytes", maxRootBytes)
	}
	file, err := os.Open(path)
	if err != nil {
		return nil, fmt.Errorf("open trusted root: %w", err)
	}
	defer file.Close()

	data, err := io.ReadAll(io.LimitReader(file, maxRootBytes+1))
	if err != nil {
		return nil, fmt.Errorf("read trusted root: %w", err)
	}
	if len(data) == 0 || len(data) > maxRootBytes {
		return nil, fmt.Errorf("trusted root file must be between 1 and %d bytes", maxRootBytes)
	}
	return data, nil
}
