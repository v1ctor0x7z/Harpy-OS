package harpyhpm

import (
	"context"
	"crypto/sha256"
	"crypto/sha512"
	"crypto/subtle"
	"crypto/tls"
	"encoding/hex"
	"errors"
	"fmt"
	"hash"
	"io"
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
	MaxTrustedRootBytes          = 512000
	MaxTargetPathBytes           = 1024
	DefaultMaxTargetDownloadSize = int64(24 << 30) // 24 GiB; covers the planned 12–20 GiB HARPY ISO range.
	HardMaxTargetDownloadSize    = int64(64 << 30)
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
	MaxTargetDownloadBytes    int64
}

// VerifiedTarget is returned only after the TUF updater has verified the
// signed target metadata and a streaming download has matched its length/hash.
type VerifiedTarget struct {
	Path string
	Info *metadata.TargetFiles
	Size int64
}

// FetchVerifiedTarget runs the go-tuf client workflow using a pre-trusted root,
// refreshes top-level metadata and downloads one authenticated target.
// The target is streamed to a private temporary file; it is never fully loaded
// into RAM. This function does not install or execute the downloaded file.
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
	if err := validatePQCTrustedRoot(options.TrustedRoot); err != nil {
		return nil, fmt.Errorf("trusted root does not meet the HARPY ML-DSA-65/1 policy: %w", err)
	}
	if options.LocalMetadataDir == "" || options.LocalTargetsDir == "" {
		return nil, errors.New("private metadata and target cache directories are required")
	}

	maxDownloadBytes := options.MaxTargetDownloadBytes
	if maxDownloadBytes == 0 {
		maxDownloadBytes = DefaultMaxTargetDownloadSize
	}
	if maxDownloadBytes < 1 || maxDownloadBytes > HardMaxTargetDownloadSize {
		return nil, fmt.Errorf("maximum target download size must be between 1 byte and %d bytes", HardMaxTargetDownloadSize)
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

	httpClient := newSecureTUFHTTPClient()
	cfg, err := config.New(metadataURL.String(), options.TrustedRoot)
	if err != nil {
		return nil, fmt.Errorf("create TUF updater configuration: %w", err)
	}
	cfg.RemoteTargetsURL = targetsURL.String()
	cfg.LocalMetadataDir = metadataDir
	cfg.LocalTargetsDir = targetsDir
	if err := cfg.SetDefaultFetcherHTTPClient(httpClient); err != nil {
		return nil, fmt.Errorf("configure TUF HTTPS fetcher: %w", err)
	}
	if err := installPQCPolicyFetcher(cfg, metadataURL.String()); err != nil {
		return nil, fmt.Errorf("install HARPY PQC root policy fetcher: %w", err)
	}

	client, err := updater.NewContext(ctx, cfg)
	if err != nil {
		return nil, fmt.Errorf("initialize TUF client from trusted root: %w", err)
	}
	if err := client.RefreshContext(ctx); err != nil {
		return nil, fmt.Errorf("refresh and verify TUF metadata: %w", err)
	}

	trusted := client.GetTrustedMetadataSet()
	if trusted.Root == nil {
		return nil, errors.New("TUF client has no trusted root after refresh")
	}
	refreshedRoot, err := trusted.Root.ToBytes(false)
	if err != nil {
		return nil, fmt.Errorf("serialize refreshed trusted root for policy check: %w", err)
	}
	if err := validatePQCTrustedRoot(refreshedRoot); err != nil {
		return nil, fmt.Errorf("refreshed TUF root violates the HARPY ML-DSA-65/1 policy: %w", err)
	}
	if err := validatePQCDelegatedTargetSet(trusted.Targets); err != nil {
		return nil, fmt.Errorf("cached/refreshed TUF delegations violate the HARPY PQC policy: %w", err)
	}

	targetInfo, err := client.GetTargetInfoContext(ctx, targetPath)
	if err != nil {
		return nil, fmt.Errorf("locate trusted target %q: %w", targetPath, err)
	}
	if targetInfo == nil {
		return nil, fmt.Errorf("TUF repository did not provide target %q", targetPath)
	}
	trusted = client.GetTrustedMetadataSet()
	if err := validatePQCDelegatedTargetSet(trusted.Targets); err != nil {
		return nil, fmt.Errorf("loaded TUF delegations violate the HARPY PQC policy: %w", err)
	}
	if err := validateTargetPath(targetInfo.Path); err != nil {
		return nil, fmt.Errorf("repository returned an unsafe target path: %w", err)
	}
	if targetInfo.Path != targetPath {
		return nil, fmt.Errorf("repository target path %q does not match requested path %q", targetInfo.Path, targetPath)
	}
	if targetInfo.Length < 0 || targetInfo.Length > maxDownloadBytes {
		return nil, fmt.Errorf("target size %d exceeds configured limit %d", targetInfo.Length, maxDownloadBytes)
	}

	remotePath, err := targetRemotePath(targetInfo, trusted.Root.Signed.ConsistentSnapshot)
	if err != nil {
		return nil, fmt.Errorf("construct TUF target path: %w", err)
	}
	targetURL, err := joinTargetURL(targetsURL, remotePath)
	if err != nil {
		return nil, fmt.Errorf("construct target URL: %w", err)
	}

	localPath := filepath.Join(targetsDir, url.PathEscape(targetInfo.Path))
	if err := downloadAndVerifyTarget(ctx, httpClient, targetURL, localPath, targetInfo); err != nil {
		return nil, fmt.Errorf("download or verify target %q: %w", targetPath, err)
	}
	return &VerifiedTarget{
		Path: localPath,
		Info: targetInfo,
		Size: targetInfo.Length,
	}, nil
}

func targetRemotePath(target *metadata.TargetFiles, consistentSnapshot bool) (string, error) {
	if target == nil {
		return "", errors.New("target metadata is required")
	}
	if err := validateTargetPath(target.Path); err != nil {
		return "", err
	}
	if !consistentSnapshot {
		return target.Path, nil
	}

	var prefix string
	if digest, ok := target.Hashes["sha256"]; ok {
		prefix = hex.EncodeToString(digest)
	} else if digest, ok := target.Hashes["sha512"]; ok {
		prefix = hex.EncodeToString(digest)
	} else {
		return "", errors.New("consistent-snapshot target has no supported SHA-256 or SHA-512 hash")
	}
	if prefix == "" {
		return "", errors.New("consistent-snapshot target hash is empty")
	}

	dir, base := path.Split(target.Path)
	return dir + prefix + "." + base, nil
}

func joinTargetURL(base *url.URL, targetPath string) (string, error) {
	if base == nil {
		return "", errors.New("target base URL is required")
	}
	if targetPath == "" {
		return "", errors.New("target path is required")
	}

	segments := strings.Split(targetPath, "/")
	escapedSegments := make([]string, len(segments))
	for i, segment := range segments {
		escapedSegments[i] = url.PathEscape(segment)
	}
	basePath := strings.TrimRight(base.EscapedPath(), "/")
	rawPath := basePath + "/" + strings.Join(escapedSegments, "/")
	decodedPath, err := url.PathUnescape(rawPath)
	if err != nil {
		return "", fmt.Errorf("escape target URL path: %w", err)
	}

	result := *base
	result.Path = decodedPath
	result.RawPath = rawPath
	return result.String(), nil
}

func downloadAndVerifyTarget(
	ctx context.Context,
	client *http.Client,
	targetURL string,
	destination string,
	target *metadata.TargetFiles,
) error {
	if ctx == nil || client == nil || target == nil {
		return errors.New("context, HTTP client and target metadata are required")
	}
	if target.Length < 0 || target.Length > HardMaxTargetDownloadSize {
		return fmt.Errorf("target length is outside the hard limit of %d bytes", HardMaxTargetDownloadSize)
	}
	hashers := make(map[string]hash.Hash, len(target.Hashes))
	for algorithm := range target.Hashes {
		switch algorithm {
		case "sha256":
			hashers[algorithm] = sha256.New()
		case "sha512":
			hashers[algorithm] = sha512.New()
		default:
			return fmt.Errorf("unsupported target hash algorithm %q", algorithm)
		}
	}
	if len(hashers) == 0 {
		return errors.New("signed target metadata contains no supported hashes")
	}

	directory := filepath.Dir(destination)
	info, err := os.Lstat(directory)
	if err != nil {
		return fmt.Errorf("inspect target cache directory: %w", err)
	}
	if info.Mode()&os.ModeSymlink != 0 || !info.IsDir() || info.Mode().Perm()&0o077 != 0 {
		return errors.New("target cache directory is not a private real directory")
	}
	if existing, err := os.Lstat(destination); err == nil {
		if existing.Mode()&os.ModeSymlink != 0 || !existing.Mode().IsRegular() {
			return errors.New("refusing to replace a non-regular cached target")
		}
	} else if !errors.Is(err, os.ErrNotExist) {
		return fmt.Errorf("inspect existing target path: %w", err)
	}

	request, err := http.NewRequestWithContext(ctx, http.MethodGet, targetURL, nil)
	if err != nil {
		return fmt.Errorf("create target request: %w", err)
	}
	response, err := client.Do(request)
	if err != nil {
		return fmt.Errorf("request target: %w", err)
	}
	defer response.Body.Close()
	if response.StatusCode != http.StatusOK {
		return fmt.Errorf("target server returned HTTP %d", response.StatusCode)
	}
	if response.ContentLength >= 0 && response.ContentLength != target.Length {
		return fmt.Errorf("HTTP Content-Length %d does not match signed target length %d", response.ContentLength, target.Length)
	}

	temporary, err := os.CreateTemp(directory, ".harpy-hpm-*.part")
	if err != nil {
		return fmt.Errorf("create temporary target file: %w", err)
	}
	temporaryPath := temporary.Name()
	defer os.Remove(temporaryPath)

	writers := []io.Writer{temporary}
	for _, hasher := range hashers {
		writers = append(writers, hasher)
	}
	limited := &io.LimitedReader{R: response.Body, N: target.Length + 1}
	written, copyErr := io.Copy(io.MultiWriter(writers...), limited)
	if copyErr != nil {
		_ = temporary.Close()
		return fmt.Errorf("stream target to private temporary file: %w", copyErr)
	}
	if written != target.Length {
		_ = temporary.Close()
		return fmt.Errorf("downloaded %d bytes, signed metadata requires %d", written, target.Length)
	}

	for algorithm, hasher := range hashers {
		expected := target.Hashes[algorithm]
		actual := hasher.Sum(nil)
		if subtle.ConstantTimeCompare(actual, expected) != 1 {
			_ = temporary.Close()
			return fmt.Errorf("target %s hash does not match signed metadata", algorithm)
		}
	}
	if err := temporary.Sync(); err != nil {
		_ = temporary.Close()
		return fmt.Errorf("sync verified target: %w", err)
	}
	if err := temporary.Close(); err != nil {
		return fmt.Errorf("close verified target: %w", err)
	}
	if err := os.Rename(temporaryPath, destination); err != nil {
		return fmt.Errorf("atomically publish verified target: %w", err)
	}

	directoryHandle, err := os.Open(directory)
	if err != nil {
		return fmt.Errorf("open target cache directory for sync: %w", err)
	}
	defer directoryHandle.Close()
	if err := directoryHandle.Sync(); err != nil {
		return fmt.Errorf("sync target cache directory: %w", err)
	}
	return nil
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
		// The caller supplies the overall context deadline. This permits
		// multi-gigabyte packages without a fixed 60-second whole-body timeout.
		// Repository URLs are explicit trust-policy inputs. Do not follow
		// redirects: an endpoint must not silently move metadata or target
		// requests to another origin (including from loopback HTTP to a
		// different local or private-network service). Configure the final
		// metadata and target endpoints directly instead.
		CheckRedirect: func(_ *http.Request, _ []*http.Request) error {
			return http.ErrUseLastResponse
		},
	}
}
