package harpyhpm

import (
	"crypto/sha256"
	"errors"
	"fmt"
	"time"

	"github.com/theupdateframework/go-tuf/v2/metadata"

	"github.com/v1ctor0x7z/harpy-hpm-tuf-poc/bridge"
)

const (
	MaxTargetBytes = 16 << 20
	targetPath     = "payload.bin"
	metadataExpiry = 30 * 24 * time.Hour
)

// Repository is a fully serialized, in-memory TUF top-level metadata set.
// Signers are ephemeral and are closed before BuildRepository returns.
type Repository struct {
	Root          *metadata.Metadata[metadata.RootType]
	Targets       *metadata.Metadata[metadata.TargetsType]
	Snapshot      *metadata.Metadata[metadata.SnapshotType]
	Timestamp     *metadata.Metadata[metadata.TimestampType]
	RootBytes     []byte
	TargetsBytes  []byte
	SnapshotBytes []byte
	TimestampBytes []byte
	Payload       []byte
	RoleKeyIDs    map[string]string
}

// BuildRepository creates a minimal TAP 21 v1 repository using four separate
// ephemeral ML-DSA-65 keys, one for each top-level TUF role.
func BuildRepository(payload []byte) (*Repository, error) {
	if len(payload) == 0 || len(payload) > MaxTargetBytes {
		return nil, fmt.Errorf("target payload must be between 1 and %d bytes", MaxTargetBytes)
	}

	rootSigner, err := bridge.NewEphemeralMLDSA65()
	if err != nil {
		return nil, fmt.Errorf("create ephemeral root signer: %w", err)
	}
	defer rootSigner.Close()

	targetsSigner, err := bridge.NewEphemeralMLDSA65()
	if err != nil {
		return nil, fmt.Errorf("create ephemeral targets signer: %w", err)
	}
	defer targetsSigner.Close()

	snapshotSigner, err := bridge.NewEphemeralMLDSA65()
	if err != nil {
		return nil, fmt.Errorf("create ephemeral snapshot signer: %w", err)
	}
	defer snapshotSigner.Close()

	timestampSigner, err := bridge.NewEphemeralMLDSA65()
	if err != nil {
		return nil, fmt.Errorf("create ephemeral timestamp signer: %w", err)
	}
	defer timestampSigner.Close()

	expiry := time.Now().UTC().Add(metadataExpiry).Truncate(time.Second)
	root := metadata.Root(expiry)
	// This proof writes the four top-level metadata files without versioned filenames.
	root.Signed.ConsistentSnapshot = false
	roleSigners := []struct {
		role   string
		signer *bridge.Signer
	}{
		{metadata.ROOT, rootSigner},
		{metadata.TARGETS, targetsSigner},
		{metadata.SNAPSHOT, snapshotSigner},
		{metadata.TIMESTAMP, timestampSigner},
	}

	roleKeyIDs := make(map[string]string, len(roleSigners))
	for _, item := range roleSigners {
		tufKey, keyErr := metadata.KeyFromPublicKey(item.signer.Public())
		if keyErr != nil {
			return nil, fmt.Errorf("convert %s public key to TUF key: %w", item.role, keyErr)
		}
		if tufKey.Type != metadata.KeyTypeMLDSA || tufKey.Scheme != metadata.KeySchemeMLDSA65 {
			return nil, fmt.Errorf("%s signer produced unexpected TUF type/scheme %q/%q",
				item.role, tufKey.Type, tufKey.Scheme)
		}
		keyID, idErr := tufKey.ID()
		if idErr != nil {
			return nil, fmt.Errorf("derive %s TUF key ID: %w", item.role, idErr)
		}
		if err := root.Signed.AddKey(tufKey, item.role); err != nil {
			return nil, fmt.Errorf("delegate %s role to its ML-DSA-65 key: %w", item.role, err)
		}
		roleKeyIDs[item.role] = keyID
	}

	if err := requireDistinctRoleKeys(roleKeyIDs); err != nil {
		return nil, err
	}
	if _, err := root.Sign(rootSigner); err != nil {
		return nil, fmt.Errorf("sign TUF root metadata with TAP 21: %w", err)
	}

	targets := metadata.Targets(expiry)
	targetFile, err := metadata.TargetFile().FromBytes(targetPath, payload, "sha256", "sha512")
	if err != nil {
		return nil, fmt.Errorf("calculate target payload length and hashes: %w", err)
	}
	targets.Signed.Targets[targetPath] = targetFile
	if _, err := targets.Sign(targetsSigner); err != nil {
		return nil, fmt.Errorf("sign TUF targets metadata: %w", err)
	}
	targetsBytes, err := targets.ToBytes(false)
	if err != nil {
		return nil, fmt.Errorf("serialize TUF targets metadata: %w", err)
	}

	snapshot := metadata.Snapshot(expiry)
	snapshot.Signed.Meta["targets.json"] = metaFileFor(targetsBytes, targets.Signed.Version)
	if _, err := snapshot.Sign(snapshotSigner); err != nil {
		return nil, fmt.Errorf("sign TUF snapshot metadata: %w", err)
	}
	snapshotBytes, err := snapshot.ToBytes(false)
	if err != nil {
		return nil, fmt.Errorf("serialize TUF snapshot metadata: %w", err)
	}

	timestamp := metadata.Timestamp(expiry)
	timestamp.Signed.Meta["snapshot.json"] = metaFileFor(snapshotBytes, snapshot.Signed.Version)
	if _, err := timestamp.Sign(timestampSigner); err != nil {
		return nil, fmt.Errorf("sign TUF timestamp metadata: %w", err)
	}
	timestampBytes, err := timestamp.ToBytes(false)
	if err != nil {
		return nil, fmt.Errorf("serialize TUF timestamp metadata: %w", err)
	}

	rootBytes, err := root.ToBytes(false)
	if err != nil {
		return nil, fmt.Errorf("serialize TUF root metadata: %w", err)
	}

	result := &Repository{
		Root:           root,
		Targets:        targets,
		Snapshot:       snapshot,
		Timestamp:      timestamp,
		RootBytes:      rootBytes,
		TargetsBytes:   targetsBytes,
		SnapshotBytes:  snapshotBytes,
		TimestampBytes: timestampBytes,
		Payload:        append([]byte(nil), payload...),
		RoleKeyIDs:     roleKeyIDs,
	}
	if err := VerifyRepository(result); err != nil {
		return nil, fmt.Errorf("self-check generated TUF repository: %w", err)
	}
	return result, nil
}

// VerifyRepository validates role signatures and the metadata/target hash chain.
// It is a proof helper, not a complete TUF client update workflow.
func VerifyRepository(repository *Repository) error {
	if repository == nil {
		return errors.New("TUF repository is required")
	}

	// Parse the exact serialized bytes that would be distributed. go-tuf's
	// FromBytes path performs structural validation as part of decoding.
	root, err := metadata.Root().FromBytes(repository.RootBytes)
	if err != nil {
		return fmt.Errorf("parse/validate root.json: %w", err)
	}
	targets, err := metadata.Targets().FromBytes(repository.TargetsBytes)
	if err != nil {
		return fmt.Errorf("parse/validate targets.json: %w", err)
	}
	snapshot, err := metadata.Snapshot().FromBytes(repository.SnapshotBytes)
	if err != nil {
		return fmt.Errorf("parse/validate snapshot.json: %w", err)
	}
	timestamp, err := metadata.Timestamp().FromBytes(repository.TimestampBytes)
	if err != nil {
		return fmt.Errorf("parse/validate timestamp.json: %w", err)
	}

	if err := root.VerifyDelegate(metadata.ROOT, root); err != nil {
		return fmt.Errorf("root role signature/threshold verification failed: %w", err)
	}
	if err := root.VerifyDelegate(metadata.TARGETS, targets); err != nil {
		return fmt.Errorf("targets role signature/threshold verification failed: %w", err)
	}
	if err := root.VerifyDelegate(metadata.SNAPSHOT, snapshot); err != nil {
		return fmt.Errorf("snapshot role signature/threshold verification failed: %w", err)
	}
	if err := root.VerifyDelegate(metadata.TIMESTAMP, timestamp); err != nil {
		return fmt.Errorf("timestamp role signature/threshold verification failed: %w", err)
	}

	targetsMeta, ok := snapshot.Signed.Meta["targets.json"]
	if !ok || targetsMeta == nil {
		return errors.New("snapshot metadata does not bind targets.json")
	}
	if targetsMeta.Version != targets.Signed.Version {
		return fmt.Errorf("snapshot targets.json version %d does not match targets metadata version %d",
			targetsMeta.Version, targets.Signed.Version)
	}
	if err := targetsMeta.VerifyLengthHashes(repository.TargetsBytes); err != nil {
		return fmt.Errorf("snapshot targets.json length/hash check failed: %w", err)
	}

	snapshotMeta, ok := timestamp.Signed.Meta["snapshot.json"]
	if !ok || snapshotMeta == nil {
		return errors.New("timestamp metadata does not bind snapshot.json")
	}
	if snapshotMeta.Version != snapshot.Signed.Version {
		return fmt.Errorf("timestamp snapshot.json version %d does not match snapshot metadata version %d",
			snapshotMeta.Version, snapshot.Signed.Version)
	}
	if err := snapshotMeta.VerifyLengthHashes(repository.SnapshotBytes); err != nil {
		return fmt.Errorf("timestamp snapshot.json length/hash check failed: %w", err)
	}

	target, ok := targets.Signed.Targets[targetPath]
	if !ok || target == nil {
		return errors.New("targets metadata does not contain payload.bin")
	}
	if err := target.VerifyLengthHashes(repository.Payload); err != nil {
		return fmt.Errorf("target payload length/hash check failed: %w", err)
	}
	return nil
}

func metaFileFor(data []byte, version int64) *metadata.MetaFiles {
	digest := sha256.Sum256(data)
	return &metadata.MetaFiles{
		Version: version,
		Length:  int64(len(data)),
		Hashes: metadata.Hashes{
			"sha256": metadata.HexBytes(digest[:]),
		},
	}
}

func requireDistinctRoleKeys(roleKeyIDs map[string]string) error {
	seen := make(map[string]string, len(roleKeyIDs))
	for role, keyID := range roleKeyIDs {
		if previousRole, exists := seen[keyID]; exists {
			return fmt.Errorf("TUF roles %s and %s must not share a signing key", previousRole, role)
		}
		seen[keyID] = role
	}
	if len(seen) != 4 {
		return fmt.Errorf("expected four separate TUF role keys, got %d", len(seen))
	}
	return nil
}
