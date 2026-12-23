package harpyhpm_test

import (
	"bytes"
	"crypto"
	"crypto/mldsa"
	"crypto/rand"
	"errors"
	"testing"

	"github.com/theupdateframework/go-tuf/v2/metadata"

	"github.com/v1ctor0x7z/harpy-hpm-tuf-poc"
	"github.com/v1ctor0x7z/harpy-hpm-tuf-poc/bridge"
)

func TestBuildRepositoryUsesTAP21AndDistinctRoleKeys(t *testing.T) {
	payload := []byte("HARPY HPM TUF TAP 21 proof payload")
	repository, err := harpyhpm.BuildRepository(payload)
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}
	if err := harpyhpm.VerifyRepository(repository); err != nil {
		t.Fatalf("VerifyRepository() error = %v", err)
	}

	roles := []string{metadata.ROOT, metadata.TARGETS, metadata.SNAPSHOT, metadata.TIMESTAMP}
	if repository.Root.Signed.ConsistentSnapshot {
		t.Fatal("isolated proof uses flat metadata filenames; consistent_snapshot must be false")
	}
	seen := make(map[string]struct{}, len(roles))
	for _, role := range roles {
		roleInfo := repository.Root.Signed.Roles[role]
		if roleInfo == nil || roleInfo.Threshold != 1 || len(roleInfo.KeyIDs) != 1 {
			t.Fatalf("%s role must have one key and threshold one in this isolated fixture", role)
		}
		keyID := roleInfo.KeyIDs[0]
		if _, duplicate := seen[keyID]; duplicate {
			t.Fatalf("TUF role %s reuses another role's key ID", role)
		}
		seen[keyID] = struct{}{}
		key := repository.Root.Signed.Keys[keyID]
		if key == nil || key.Type != metadata.KeyTypeMLDSA || key.Scheme != metadata.KeySchemeMLDSA65 {
			t.Fatalf("%s role does not use TUF ml-dsa-65/1", role)
		}
	}

	if got := repository.Targets.Signed.Targets["payload.bin"]; got == nil {
		t.Fatal("targets metadata is missing payload.bin")
	} else if err := got.VerifyLengthHashes(payload); err != nil {
		t.Fatalf("target payload verification failed: %v", err)
	}
}

func TestTUFMetadataRoundTripAndTamperRejection(t *testing.T) {
	repository, err := harpyhpm.BuildRepository([]byte("immutable metadata round-trip fixture"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}

	parsedTargets := metadata.Targets()
	targets, err := parsedTargets.FromBytes(repository.TargetsBytes)
	if err != nil {
		t.Fatalf("FromBytes(targets) error = %v", err)
	}
	if err := repository.Root.VerifyDelegate(metadata.TARGETS, targets); err != nil {
		t.Fatalf("round-tripped targets metadata did not verify: %v", err)
	}

	parsedSnapshot := metadata.Snapshot()
	snapshot, err := parsedSnapshot.FromBytes(repository.SnapshotBytes)
	if err != nil {
		t.Fatalf("FromBytes(snapshot) error = %v", err)
	}
	if err := repository.Root.VerifyDelegate(metadata.SNAPSHOT, snapshot); err != nil {
		t.Fatalf("round-tripped snapshot metadata did not verify: %v", err)
	}

	tampered := metadata.Targets()
	tamperedTargets, err := tampered.FromBytes(repository.TargetsBytes)
	if err != nil {
		t.Fatalf("FromBytes(tamper fixture) error = %v", err)
	}
	tamperedTargets.Signed.Version++
	if err := repository.Root.VerifyDelegate(metadata.TARGETS, tamperedTargets); err == nil {
		t.Fatal("TUF accepted targets metadata after its signed version was modified")
	}
}

func TestTUFRejectsSignatureFromUndelegatedKey(t *testing.T) {
	repository, err := harpyhpm.BuildRepository([]byte("wrong-role signature fixture"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}
	foreignSigner, err := bridge.NewEphemeralMLDSA65()
	if err != nil {
		t.Fatalf("NewEphemeralMLDSA65() error = %v", err)
	}
	defer foreignSigner.Close()

	foreignTargets := metadata.Targets()
	if _, err := foreignTargets.Sign(foreignSigner); err != nil {
		t.Fatalf("sign foreign targets metadata: %v", err)
	}
	if err := repository.Root.VerifyDelegate(metadata.TARGETS, foreignTargets); err == nil {
		t.Fatal("TUF accepted a signature whose key is not delegated to the targets role")
	}
}


func TestTUFRejectsWrongMLDSAParameterSetOrTAPVersion(t *testing.T) {
	repository, err := harpyhpm.BuildRepository([]byte("scheme mismatch test fixture"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}

	targetKeyID := repository.Root.Signed.Roles[metadata.TARGETS].KeyIDs[0]
	for _, scheme := range []string{metadata.KeySchemeMLDSA44, "ml-dsa-65/2"} {
		t.Run(scheme, func(t *testing.T) {
			rootCopy := metadata.Root()
			parsedRoot, err := rootCopy.FromBytes(repository.RootBytes)
			if err != nil {
				t.Fatalf("FromBytes(root) error = %v", err)
			}
			parsedRoot.Signed.Keys[targetKeyID].Scheme = scheme
			if err := parsedRoot.VerifyDelegate(metadata.TARGETS, repository.Targets); err == nil {
				t.Fatalf("TUF accepted targets signature with substituted scheme %q", scheme)
			}
		})
	}
}

func TestTUFEnforcesRoleThreshold(t *testing.T) {
	repository, err := harpyhpm.BuildRepository([]byte("threshold policy fixture"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}
	rootCopy := metadata.Root()
	parsedRoot, err := rootCopy.FromBytes(repository.RootBytes)
	if err != nil {
		t.Fatalf("FromBytes(root) error = %v", err)
	}
	parsedRoot.Signed.Roles[metadata.TARGETS].Threshold = 2
	if err := parsedRoot.VerifyDelegate(metadata.TARGETS, repository.Targets); err == nil {
		t.Fatal("TUF accepted a one-signature targets role after its threshold was raised to two")
	}
}

func TestRepositoryHashChainRejectsAlteredContent(t *testing.T) {
	repository, err := harpyhpm.BuildRepository([]byte("original content for hash-chain test"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}

	alteredPayload := *repository
	alteredPayload.Payload = append([]byte(nil), repository.Payload...)
	alteredPayload.Payload[0] ^= 0x01
	if err := harpyhpm.VerifyRepository(&alteredPayload); err == nil {
		t.Fatal("TUF targets metadata accepted a payload with modified bytes")
	}

	alteredTargets := *repository
	alteredTargets.TargetsBytes = append([]byte(nil), repository.TargetsBytes...)
	alteredTargets.TargetsBytes[len(alteredTargets.TargetsBytes)-1] ^= 0x01
	if err := harpyhpm.VerifyRepository(&alteredTargets); err == nil {
		t.Fatal("TUF snapshot metadata accepted modified targets.json bytes")
	}

	alteredSnapshot := *repository
	alteredSnapshot.SnapshotBytes = append([]byte(nil), repository.SnapshotBytes...)
	alteredSnapshot.SnapshotBytes[len(alteredSnapshot.SnapshotBytes)-1] ^= 0x01
	if err := harpyhpm.VerifyRepository(&alteredSnapshot); err == nil {
		t.Fatal("TUF timestamp metadata accepted modified snapshot.json bytes")
	}
}

func TestOpenSSLAndGoMLDSA65VerifyEachOther(t *testing.T) {
	signer, err := bridge.NewEphemeralMLDSA65()
	if err != nil {
		t.Fatalf("NewEphemeralMLDSA65() error = %v", err)
	}
	defer signer.Close()

	message := []byte("HARPY OpenSSL-to-Go ML-DSA-65 cross-implementation vector")
	signatureBytes, err := signer.Sign(rand.Reader, message, &mldsa.Options{Context: ""})
	if err != nil {
		t.Fatalf("OpenSSL-backed Sign() error = %v", err)
	}
	goPublic, ok := signer.Public().(*mldsa.PublicKey)
	if !ok {
		t.Fatalf("Public() returned %T, want *mldsa.PublicKey", signer.Public())
	}
	if err := mldsa.Verify(goPublic, message, signatureBytes, &mldsa.Options{Context: ""}); err != nil {
		t.Fatalf("Go ML-DSA verifier rejected OpenSSL signature: %v", err)
	}
	if err := mldsa.Verify(goPublic, message, signatureBytes, &mldsa.Options{Context: "wrong-domain"}); err == nil {
		t.Fatal("Go ML-DSA verifier accepted the signature under a different context")
	}

	goPrivate, err := mldsa.GenerateKey(mldsa.MLDSA65())
	if err != nil {
		t.Fatalf("Go ML-DSA-65 GenerateKey() error = %v", err)
	}
	goSignature, err := goPrivate.Sign(rand.Reader, message, &mldsa.Options{Context: ""})
	if err != nil {
		t.Fatalf("Go ML-DSA-65 signing failed: %v", err)
	}
	if err := bridge.VerifyWithOpenSSL(goPrivate.Public().(*mldsa.PublicKey), message, nil, goSignature); err != nil {
		t.Fatalf("OpenSSL verifier rejected Go ML-DSA signature: %v", err)
	}
	if err := bridge.VerifyWithOpenSSL(goPrivate.Public().(*mldsa.PublicKey), message, []byte("wrong-domain"), goSignature); err == nil {
		t.Fatal("OpenSSL verifier accepted Go signature under a different context")
	}
}

func TestTAP21BridgeRejectsUnsupportedContextAndHashModes(t *testing.T) {
	signer, err := bridge.NewEphemeralMLDSA65()
	if err != nil {
		t.Fatalf("NewEphemeralMLDSA65() error = %v", err)
	}
	defer signer.Close()

	message := []byte("TAP 21 requires a pure-message signer with empty context")
	if _, err := signer.Sign(rand.Reader, message, &mldsa.Options{Context: "non-empty"}); !errors.Is(err, bridge.ErrUnsupportedOption) {
		t.Fatalf("non-empty ML-DSA context error = %v, want ErrUnsupportedOption", err)
	}
	if _, err := signer.Sign(rand.Reader, message, crypto.SHA512); !errors.Is(err, bridge.ErrUnsupportedOption) {
		t.Fatalf("pre-hash signing error = %v, want ErrUnsupportedOption", err)
	}
	if _, err := signer.SignMessage(bytes.NewReader(message)); err != nil {
		t.Fatalf("TUF SignMessage with no extra options failed: %v", err)
	}
}

func TestClosedSignerCannotSign(t *testing.T) {
	signer, err := bridge.NewEphemeralMLDSA65()
	if err != nil {
		t.Fatalf("NewEphemeralMLDSA65() error = %v", err)
	}
	signer.Close()
	signer.Close()
	if _, err := signer.Sign(rand.Reader, []byte("closed"), &mldsa.Options{}); !errors.Is(err, bridge.ErrClosed) {
		t.Fatalf("Sign() after Close error = %v, want ErrClosed", err)
	}
}
