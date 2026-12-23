package harpyhpm

import (
	"context"
	"crypto/tls"
	"errors"
	"fmt"
	"net"
	"net/http"
	"net/url"
	"os"
	"path"
	"path/filepath"
	"strings"
	"time"

	"github.com/theupdateframework/go-tuf/v2/metadata"
	"github.com/theupdateframework/go-tuf/v2/metadata/config"
	"github.com/theupdateframework/go-tuf/v2/metadata/updater"
)

const (
	MaxTrustedRootBytes = 512000
	MaxTargetPathBytes  = 1024
)

// ClientOptions configures a TUF client using a root metadata file that the
// operator has already trusted out of band. This API never downloads or trusts
// an initial root automatically.
type ClientOptions struct {
	MetadataURL               string
	TargetsURL                string
	TrustedRoot               []byte
	LocalMetadataDir          string
	LocalTargetsDir           string
	AllowInsecureLoopbackHTTP bool
}

// VerifiedTarget is returned only after the TUF updater has verified the
// target bytes against the signed targets metadata.
type VerifiedTarget struct {
	Path string
	Info *metadata.TargetFiles
	Data []byte
}

// FetchVerifiedTarget runs the go-tuf client workflow using a pre-trusted root,
// refreshes top-level metadata and downloads one authenticated target.
// It does not install or execute the downloaded file.
func FetchVerifiedTarget(ctx context.Context, options ClientOptions, targetPath string) (*VerifiedTarget, error) {
	if ctx == nil {
		return nil, errors.New("TUF client context must not be nil")
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if err := validateTargetPath(targetPath); err != nil {
		return nil, err
	}
	if len(options.TrustedRoot) == 0 || len(options.TrustedRoot) > MaxTrustedRootBytes {
		return nil, fmt.Errorf("trusted root must be between 1 and %d bytes", MaxTrustedRootBytes)
	}
	if options.LocalMetadataDir == "" || options.LocalTargetsDir == "" {
		return nil, errors.New("private metadata and target cache directories are required")
	}

	metadataURL, err := validateRepositoryURL(options.MetadataURL, options.AllowInsecureLoopbackHTTP)
	if err != nil {
		return nil, fmt.Errorf("metadata URL: %w", err)
	}
	targetsURL, err := validateRepositoryURL(options.TargetsURL, options.AllowInsecureLoopbackHTTP)
	if err != nil {
		return nil, fmt.Errorf("targets URL: %w", err)
	}
	if metadataURL.Scheme != targetsURL.Scheme {
		return nil, errors.New("metadata and target URLs must use the same transport scheme")
	}

	metadataDir, err := ensurePrivateDirectory(options.LocalMetadataDir)
	if err != nil {
		return nil, fmt.Errorf("prepare metadata cache: %w", err)
	}
	targetsDir, err := ensurePrivateDirectory(options.LocalTargetsDir)
	if err != nil {
		return nil, fmt.Errorf("prepare target cache: %w", err)
	}
	if metadataDir == targetsDir || isSameOrNestedDirectory(metadataDir, targetsDir) ||
		isSameOrNestedDirectory(targetsDir, metadataDir) {
		return nil, errors.New("metadata and target cache directories must be separate, non-nested directories")
	}

	cfg, err := config.New(metadataURL.String(), options.TrustedRoot)
	if err != nil {
		return nil, fmt.Errorf("create TUF updater configuration: %w", err)
	}
	cfg.RemoteTargetsURL = targetsURL.String()
	cfg.LocalMetadataDir = metadataDir
	cfg.LocalTargetsDir = targetsDir

	httpClient := newSecureTUFHTTPClient()
	if err := cfg.SetDefaultFetcherHTTPClient(httpClient); err != nil {
		return nil, fmt.Errorf("configure TUF HTTPS fetcher: %w", err)
	}

	client, err := updater.NewContext(ctx, cfg)
	if err != nil {
		return nil, fmt.Errorf("initialize TUF client from trusted root: %w", err)
	}
	if err := client.RefreshContext(ctx); err != nil {
		return nil, fmt.Errorf("refresh and verify TUF metadata: %w", err)
	}

	targetInfo, err := client.GetTargetInfoContext(ctx, targetPath)
	if err != nil {
		return nil, fmt.Errorf("locate trusted target %q: %w", targetPath, err)
	}
	if targetInfo == nil {
		return nil, fmt.Errorf("TUF repository did not provide target %q", targetPath)
	}

	localPath, data, err := client.DownloadTargetContext(ctx, targetInfo, "", "")
	if err != nil {
		return nil, fmt.Errorf("download or verify target %q: %w", targetPath, err)
	}
	return &VerifiedTarget{
		Path: localPath,
		Info: targetInfo,
		Data: data,
	}, nil
}

func validateTargetPath(target string) error {
	if target == "" || len(target) > MaxTargetPathBytes {
		return fmt.Errorf("target path must be between 1 and %d bytes", MaxTargetPathBytes)
	}
	if strings.ContainsRune(target, '\x00') || strings.Contains(target, "\\") {
		return errors.New("target path contains a forbidden character")
	}
	if strings.HasPrefix(target, "/") || path.IsAbs(target) || path.Clean(target) != target {
		return errors.New("target path must be a clean relative TUF path")
	}
	for _, segment := range strings.Split(target, "/") {
		if segment == "" || segment == "." || segment == ".." {
			return errors.New("target path contains an empty or traversal segment")
		}
	}
	return nil
}

func validateRepositoryURL(raw string, allowInsecureLoopbackHTTP bool) (*url.URL, error) {
	if raw == "" {
		return nil, errors.New("URL is required")
	}
	parsed, err := url.Parse(raw)
	if err != nil {
		return nil, fmt.Errorf("parse URL: %w", err)
	}
	if !parsed.IsAbs() || parsed.Host == "" || parsed.User != nil ||
		parsed.RawQuery != "" || parsed.Fragment != "" {
		return nil, errors.New("URL must be absolute and must not contain user information, query or fragment")
	}
	if strings.Contains(parsed.Path, "\\") {
		return nil, errors.New("URL path must not contain backslashes")
	}
	normalizedPath := strings.TrimRight(parsed.Path, "/")
	if normalizedPath != "" && path.Clean(normalizedPath) != normalizedPath {
		return nil, errors.New("URL path must not contain traversal segments")
	}
	parsed.Path = normalizedPath

	switch parsed.Scheme {
	case "https":
		// HTTPS is the required transport for non-local repositories.
	case "http":
		if !allowInsecureLoopbackHTTP {
			return nil, errors.New("plain HTTP is disabled; HTTPS is required")
		}
		ip := net.ParseIP(parsed.Hostname())
		if ip == nil || !ip.IsLoopback() {
			return nil, errors.New("plain HTTP is allowed only for an IP-literal loopback address")
		}
	default:
		return nil, fmt.Errorf("unsupported URL scheme %q; use HTTPS", parsed.Scheme)
	}
	return parsed, nil
}

func ensurePrivateDirectory(rawPath string) (string, error) {
	if strings.TrimSpace(rawPath) == "" {
		return "", errors.New("directory path is required")
	}
	absolute, err := filepath.Abs(rawPath)
	if err != nil {
		return "", err
	}
	volumeRoot := filepath.VolumeName(absolute) + string(os.PathSeparator)
	if absolute == volumeRoot {
		return "", errors.New("filesystem root cannot be used as an HPM cache directory")
	}

	// Inspect existing path components before creating anything, then check
	// again after MkdirAll to reduce symlink/path-redirection risk.
	for current := absolute; ; current = filepath.Dir(current) {
		info, statErr := os.Lstat(current)
		if statErr == nil {
			if info.Mode()&os.ModeSymlink != 0 || !info.IsDir() {
				return "", fmt.Errorf("cache path component %q is not a real directory", current)
			}
		} else if !errors.Is(statErr, os.ErrNotExist) {
			return "", statErr
		}
		parent := filepath.Dir(current)
		if parent == current {
			break
		}
	}
	if err := os.MkdirAll(absolute, 0o700); err != nil {
		return "", err
	}
	for current := absolute; ; current = filepath.Dir(current) {
		info, statErr := os.Lstat(current)
		if statErr != nil {
			return "", statErr
		}
		if info.Mode()&os.ModeSymlink != 0 || !info.IsDir() {
			return "", fmt.Errorf("cache path component %q is not a real directory", current)
		}
		parent := filepath.Dir(current)
		if parent == current {
			break
		}
	}
	finalInfo, err := os.Lstat(absolute)
	if err != nil {
		return "", err
	}
	if finalInfo.Mode().Perm()&0o077 != 0 {
		return "", errors.New("cache directory must be private (owner-only permissions, normally 0700)")
	}
	return absolute, nil
}

func isSameOrNestedDirectory(parent, child string) bool {
	relative, err := filepath.Rel(parent, child)
	if err != nil {
		return false
	}
	return relative == "." ||
		(relative != ".." && !strings.HasPrefix(relative, ".."+string(os.PathSeparator)))
}

func newSecureTUFHTTPClient() *http.Client {
	transport := &http.Transport{
		Proxy:                 http.ProxyFromEnvironment,
		DialContext:            (&net.Dialer{Timeout: 10 * time.Second, KeepAlive: 30 * time.Second}).DialContext,
		TLSHandshakeTimeout:    10 * time.Second,
		ResponseHeaderTimeout:  15 * time.Second,
		IdleConnTimeout:        60 * time.Second,
		MaxIdleConns:            20,
		MaxIdleConnsPerHost:     4,
		TLSClientConfig:         &tls.Config{MinVersion: tls.VersionTLS12},
		ForceAttemptHTTP2:       true,
	}
	return &http.Client{
		Transport: transport,
		Timeout:   60 * time.Second,
		CheckRedirect: func(request *http.Request, previous []*http.Request) error {
			if len(previous) >= 5 {
				return errors.New("too many repository HTTP redirects")
			}
			if len(previous) > 0 && request.URL.Scheme != previous[0].URL.Scheme {
				return errors.New("repository redirect changed transport scheme")
			}
			return nil
		},
	}
}
