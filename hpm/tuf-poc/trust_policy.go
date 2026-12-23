package harpyhpm

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/url"
	"path"
	"strconv"
	"strings"
	"time"

	"github.com/theupdateframework/go-tuf/v2/metadata"
	"github.com/theupdateframework/go-tuf/v2/metadata/config"
	"github.com/theupdateframework/go-tuf/v2/metadata/fetcher"
)

// validatePQCTrustedRoot enforces HARPY's initial and rotated trust policy.
// TUF itself supports multiple signature algorithms; HARPY's first repository
// profile deliberately permits only ML-DSA-65/1 (TAP 21 v1) for every
// top-level role. This prevents an otherwise valid TUF root rotation from
// silently downgrading repository authorization to a classical signature.
func validatePQCTrustedRoot(rootBytes []byte) error {
	if len(rootBytes) == 0 || len(rootBytes) > MaxTrustedRootBytes {
		return fmt.Errorf("trusted root must be between 1 and %d bytes", MaxTrustedRootBytes)
	}

	root, err := metadata.Root().FromBytes(rootBytes)
	if err != nil {
		return fmt.Errorf("parse HARPY trusted root: %w", err)
	}
	if len(root.Signed.Keys) == 0 {
		return fmt.Errorf("HARPY trusted root contains no keys")
	}

	usedKeyIDs := make(map[string]string)
	for _, roleName := range metadata.TOP_LEVEL_ROLE_NAMES {
		role, ok := root.Signed.Roles[roleName]
		if !ok || role == nil {
			return fmt.Errorf("HARPY trusted root is missing top-level role %q", roleName)
		}
		if role.Threshold < 1 || role.Threshold > len(role.KeyIDs) {
			return fmt.Errorf("HARPY role %q has invalid signature threshold %d for %d keys",
				roleName, role.Threshold, len(role.KeyIDs))
		}

		roleKeyIDs := make(map[string]struct{}, len(role.KeyIDs))
		for _, keyID := range role.KeyIDs {
			if keyID == "" {
				return fmt.Errorf("HARPY role %q contains an empty key ID", roleName)
			}
			if _, duplicate := roleKeyIDs[keyID]; duplicate {
				return fmt.Errorf("HARPY role %q repeats key ID %q", roleName, keyID)
			}
			roleKeyIDs[keyID] = struct{}{}

			key, ok := root.Signed.Keys[keyID]
			if !ok || key == nil {
				return fmt.Errorf("HARPY role %q references missing key %q", roleName, keyID)
			}
			if key.Type != metadata.KeyTypeMLDSA || key.Scheme != metadata.KeySchemeMLDSA65 {
				return fmt.Errorf("HARPY role %q key %q must use ml-dsa / ml-dsa-65/1",
					roleName, keyID)
			}
			canonicalID, err := key.ID()
			if err != nil {
				return fmt.Errorf("derive canonical key ID for HARPY role %q: %w", roleName, err)
			}
			if canonicalID != keyID {
				return fmt.Errorf("HARPY role %q key ID %q does not match its canonical ID",
					roleName, keyID)
			}
			if _, err := key.ToPublicKey(); err != nil {
				return fmt.Errorf("HARPY role %q contains an invalid ML-DSA-65 public key: %w",
					roleName, err)
			}
			if previousRole, reused := usedKeyIDs[keyID]; reused {
				return fmt.Errorf("HARPY key %q is reused by roles %q and %q",
					keyID, previousRole, roleName)
			}
			usedKeyIDs[keyID] = roleName
		}
	}

	// Even unreferenced keys in the trusted root must not advertise a
	// classical or alternate ML-DSA scheme that could later be mistaken for an
	// allowed trust anchor during maintenance or role-policy changes.
	for keyID, key := range root.Signed.Keys {
		if key == nil || key.Type != metadata.KeyTypeMLDSA ||
			key.Scheme != metadata.KeySchemeMLDSA65 {
			return fmt.Errorf("HARPY trusted root key %q is not ML-DSA-65/1", keyID)
		}
		canonicalID, err := key.ID()
		if err != nil {
			return fmt.Errorf("derive canonical HARPY root key ID %q: %w", keyID, err)
		}
		if canonicalID != keyID {
			return fmt.Errorf("HARPY trusted root key ID %q does not match its canonical ID", keyID)
		}
	}
	return nil
}

type pqcPolicyFetcher struct {
	inner            fetcher.ContextFetcher
	metadataBaseURL  *url.URL
}

func (f *pqcPolicyFetcher) DownloadFile(urlPath string, maxLength int64, timeout time.Duration) ([]byte, error) {
	if f == nil || f.inner == nil {
		return nil, errors.New("HARPY PQC metadata fetcher is not configured")
	}
	data, err := f.inner.DownloadFile(urlPath, maxLength, timeout)
	if err != nil {
		return nil, err
	}
	if err := validateDownloadedMetadata(urlPath, f.metadataBaseURL, data); err != nil {
		return nil, err
	}
	return data, nil
}

func (f *pqcPolicyFetcher) DownloadFileContext(ctx context.Context, urlPath string, maxLength int64) ([]byte, error) {
	if f == nil || f.inner == nil {
		return nil, errors.New("HARPY PQC metadata fetcher is not configured")
	}
	data, err := f.inner.DownloadFileContext(ctx, urlPath, maxLength)
	if err != nil {
		return nil, err
	}
	if err := validateDownloadedMetadata(urlPath, f.metadataBaseURL, data); err != nil {
		return nil, err
	}
	return data, nil
}

// validatePQCDelegations enforces the HARPY signature profile on every key
// advertised by a targets metadata document, including nested delegated roles.
// It is applied before remote metadata reaches go-tuf and again to the trusted
// metadata set after refresh/target lookup so cached metadata is covered too.
func validatePQCDelegations(targets *metadata.Metadata[metadata.TargetsType]) error {
	if targets == nil || targets.Signed.Delegations == nil {
		return nil
	}
	delegations := targets.Signed.Delegations
	if delegations.SuccinctRoles != nil && len(delegations.Roles) > 0 {
		return errors.New("HARPY TUF delegations must not mix named and succinct roles")
	}

	for keyID, key := range delegations.Keys {
		if key == nil || key.Type != metadata.KeyTypeMLDSA || key.Scheme != metadata.KeySchemeMLDSA65 {
			return fmt.Errorf("delegated key %q must use ml-dsa / ml-dsa-65/1", keyID)
		}
		canonicalID, err := key.ID()
		if err != nil {
			return fmt.Errorf("derive canonical delegated key ID %q: %w", keyID, err)
		}
		if canonicalID != keyID {
			return fmt.Errorf("delegated key ID %q does not match its canonical ID", keyID)
		}
		if _, err := key.ToPublicKey(); err != nil {
			return fmt.Errorf("delegated key %q is not a valid ML-DSA-65 public key: %w", keyID, err)
		}
	}

	usedKeyIDs := make(map[string]string)
	validateRole := func(roleName string, keyIDs []string, threshold int) error {
		if len(keyIDs) == 0 || threshold < 1 || threshold > len(keyIDs) {
			return fmt.Errorf("delegated role %q has invalid threshold %d for %d keys",
				roleName, threshold, len(keyIDs))
		}
		seen := make(map[string]struct{}, len(keyIDs))
		for _, keyID := range keyIDs {
			if _, duplicate := seen[keyID]; duplicate {
				return fmt.Errorf("delegated role %q repeats key ID %q", roleName, keyID)
			}
			seen[keyID] = struct{}{}
			if _, ok := delegations.Keys[keyID]; !ok {
				return fmt.Errorf("delegated role %q references missing key %q", roleName, keyID)
			}
			if prior, reused := usedKeyIDs[keyID]; reused && prior != roleName {
				return fmt.Errorf("delegated key %q is reused by roles %q and %q", keyID, prior, roleName)
			}
			usedKeyIDs[keyID] = roleName
		}
		return nil
	}

	for _, role := range delegations.Roles {
		if err := validateRole(role.Name, role.KeyIDs, role.Threshold); err != nil {
			return err
		}
	}
	if succinct := delegations.SuccinctRoles; succinct != nil {
		if err := validateRole(succinct.NamePrefix+"*", succinct.KeyIDs, succinct.Threshold); err != nil {
			return err
		}
	}
	return nil
}

func validatePQCDelegatedTargetSet(targets map[string]*metadata.Metadata[metadata.TargetsType]) error {
	for roleName, roleMetadata := range targets {
		if err := validatePQCDelegations(roleMetadata); err != nil {
			return fmt.Errorf("TUF targets role %q violates the HARPY ML-DSA-65/1 delegation policy: %w", roleName, err)
		}
	}
	return nil
}

// validateDownloadedMetadata runs before go-tuf receives metadata from the
// configured repository endpoint. It validates every root rotation, not just
// the final root, and validates named/nested delegated-target key material.
func validateDownloadedMetadata(rawURL string, metadataBaseURL *url.URL, data []byte) error {
	parsed, err := url.Parse(rawURL)
	if err != nil || metadataBaseURL == nil {
		return nil // The underlying fetcher/updater will report malformed URLs.
	}
	if parsed.Scheme != metadataBaseURL.Scheme ||
		!strings.EqualFold(parsed.Host, metadataBaseURL.Host) {
		return nil
	}

	baseDirectory := path.Clean(metadataBaseURL.Path)
	if baseDirectory == "." || baseDirectory == "" {
		baseDirectory = "/"
	}
	cleanPath := path.Clean(parsed.Path)
	withinMetadata := cleanPath == baseDirectory
	if baseDirectory == "/" {
		withinMetadata = strings.HasPrefix(cleanPath, "/")
	} else {
		withinMetadata = strings.HasPrefix(cleanPath, strings.TrimRight(baseDirectory, "/")+"/")
	}
	if !withinMetadata {
		return nil // Targets and unrelated endpoints are outside the metadata namespace.
	}

	var envelope struct {
		Signed struct {
			Type string `json:"_type"`
		} `json:"signed"`
	}
	if err := json.Unmarshal(data, &envelope); err != nil {
		return nil // Let go-tuf return the authoritative malformed-metadata error.
	}
	switch envelope.Signed.Type {
	case metadata.ROOT:
		if path.Dir(cleanPath) != baseDirectory {
			return errors.New("TUF root metadata must be stored at the repository metadata root")
		}
		name := path.Base(cleanPath)
		if name != "root.json" {
			if !strings.HasSuffix(name, ".root.json") {
				return fmt.Errorf("unexpected root metadata filename %q", name)
			}
			version := strings.TrimSuffix(name, ".root.json")
			number, parseErr := strconv.ParseInt(version, 10, 64)
			if parseErr != nil || number < 1 {
				return fmt.Errorf("invalid versioned root metadata filename %q", name)
			}
		}
		if err := validatePQCTrustedRoot(data); err != nil {
			return fmt.Errorf("refuse TUF root metadata %q outside HARPY ML-DSA-65/1 policy: %w", name, err)
		}
	case "targets":
		targets, err := metadata.Targets().FromBytes(data)
		if err != nil {
			return fmt.Errorf("parse delegated TUF targets metadata for PQC policy: %w", err)
		}
		if err := validatePQCDelegations(targets); err != nil {
			return fmt.Errorf("refuse TUF targets metadata outside HARPY ML-DSA-65/1 delegation policy: %w", err)
		}
	}
	return nil
}

func installPQCPolicyFetcher(cfg *config.UpdaterConfig, metadataBaseURL string) error {
	if cfg == nil {
		return errors.New("TUF updater configuration is required")
	}
	inner, ok := cfg.Fetcher.(fetcher.ContextFetcher)
	if !ok {
		return errors.New("HARPY HPM requires a context-aware TUF metadata fetcher")
	}
	base, err := url.Parse(metadataBaseURL)
	if err != nil || base.Scheme == "" || base.Host == "" {
		return errors.New("HARPY HPM metadata base URL is invalid")
	}
	cfg.Fetcher = &pqcPolicyFetcher{inner: inner, metadataBaseURL: base}
	return nil
}
