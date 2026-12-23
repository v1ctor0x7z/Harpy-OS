package harpyhpm

import (
	"fmt"

	"github.com/theupdateframework/go-tuf/v2/metadata"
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
