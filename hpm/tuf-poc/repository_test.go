package harpyhpm_test

import (
	"bytes"
	"crypto"
	"crypto/mldsa"
	"crypto/rand"
	"crypto/sha512"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"sync"
	"testing"

	"github.com/secure-systems-lab/go-securesystemslib/cjson"
	"github.com/theupdateframework/go-tuf/v2/metadata"
	"github.com/theupdateframework/go-tuf/v2/metadata/config"
	"github.com/theupdateframework/go-tuf/v2/metadata/updater"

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


func TestTAP21SignaturesUseExactDomainSeparatedPayload(t *testing.T) {
	repository, err := harpyhpm.BuildRepository([]byte("TAP 21 payload reconstruction fixture"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}

	roles := []struct {
		name       string
		signed     any
		signatures []metadata.Signature
	}{
		{metadata.ROOT, repository.Root.Signed, repository.Root.Signatures},
		{metadata.TARGETS, repository.Targets.Signed, repository.Targets.Signatures},
		{metadata.SNAPSHOT, repository.Snapshot.Signed, repository.Snapshot.Signatures},
		{metadata.TIMESTAMP, repository.Timestamp.Signed, repository.Timestamp.Signatures},
	}

	for _, role := range roles {
		t.Run(role.name, func(t *testing.T) {
			canonical, err := cjson.EncodeCanonical(role.signed)
			if err != nil {
				t.Fatalf("EncodeCanonical(%s) error = %v", role.name, err)
			}

			digest := sha512.Sum512(canonical)
			tap21Payload := make([]byte, 0, 4+len(digest))
			tap21Payload = append(tap21Payload, 't', 'u', 'f', 0x01)
			tap21Payload = append(tap21Payload, digest[:]...)

			keyID := repository.RoleKeyIDs[role.name]
			key := repository.Root.Signed.Keys[keyID]
			if key == nil {
				t.Fatalf("%s role key %s not found in root", role.name, keyID)
			}
			publicValue, err := key.ToPublicKey()
			if err != nil {
				t.Fatalf("TUF key ToPublicKey() error = %v", err)
			}
			publicKey, ok := publicValue.(*mldsa.PublicKey)
			if !ok || publicKey.Parameters() != mldsa.MLDSA65() {
				t.Fatalf("TUF key converted to %T, want ML-DSA-65", publicValue)
			}

			var roleSignature []byte
			for _, candidate := range role.signatures {
				if candidate.KeyID == keyID {
					roleSignature = candidate.Signature
					break
				}
			}
			if len(roleSignature) == 0 {
				t.Fatalf("%s signature for key ID %s not found", role.name, keyID)
			}

			if err := mldsa.Verify(publicKey, tap21Payload, roleSignature,
				&mldsa.Options{Context: ""}); err != nil {
				t.Fatalf("Go crypto/mldsa rejected the reconstructed TAP 21 payload: %v", err)
			}

			wrongVersion := append([]byte(nil), tap21Payload...)
			wrongVersion[3] = 0x02
			if err := mldsa.Verify(publicKey, wrongVersion, roleSignature,
				&mldsa.Options{Context: ""}); err == nil {
				t.Fatal("ML-DSA signature verified with TAP 21 version byte 0x02")
			}

			wrongDomain := append([]byte(nil), tap21Payload...)
			wrongDomain[0] ^= 0x01
			if err := mldsa.Verify(publicKey, wrongDomain, roleSignature,
				&mldsa.Options{Context: ""}); err == nil {
				t.Fatal("ML-DSA signature verified with a modified TUF domain separator")
			}

			if err := mldsa.Verify(publicKey, tap21Payload, roleSignature,
				&mldsa.Options{Context: "wrong-context"}); err == nil {
				t.Fatal("ML-DSA signature verified with a non-empty context")
			}
		})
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


func TestTUFUpdaterRefreshesAndRejectsAlteredTarget(t *testing.T) {
	payload := []byte("HARPY HPM target fetched only after TAP 21 metadata verification")
	repository, err := harpyhpm.BuildRepository(payload)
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

	rootDir := t.TempDir()
	metadataDir := filepath.Join(rootDir, "metadata-cache")
	targetsDir := filepath.Join(rootDir, "targets-cache")

	cfg, err := config.New(server.URL+"/metadata", repository.RootBytes)
	if err != nil {
		t.Fatalf("config.New() error = %v", err)
	}
	cfg.LocalMetadataDir = metadataDir
	cfg.LocalTargetsDir = targetsDir
	cfg.RemoteTargetsURL = server.URL + "/targets"
	cfg.PrefixTargetsWithHash = false
	if err := cfg.SetDefaultFetcherHTTPClient(server.Client()); err != nil {
		t.Fatalf("SetDefaultFetcherHTTPClient() error = %v", err)
	}

	client, err := updater.New(cfg)
	if err != nil {
		t.Fatalf("updater.New() error = %v", err)
	}
	if err := client.Refresh(); err != nil {
		t.Fatalf("TUF client Refresh() error = %v", err)
	}

	targetInfo, err := client.GetTargetInfo("payload.bin")
	if err != nil {
		t.Fatalf("TUF client GetTargetInfo() error = %v", err)
	}
	if targetInfo == nil || targetInfo.Path != "payload.bin" {
		t.Fatalf("GetTargetInfo() = %#v, want payload.bin", targetInfo)
	}

	downloadPath := filepath.Join(targetsDir, "payload.bin")
	path, downloaded, err := client.DownloadTarget(targetInfo, downloadPath, "")
	if err != nil {
		t.Fatalf("TUF client DownloadTarget() error = %v", err)
	}
	if path != downloadPath {
		t.Fatalf("DownloadTarget() path = %q, want %q", path, downloadPath)
	}
	if !bytes.Equal(downloaded, payload) {
		t.Fatalf("downloaded payload = %q, want %q", downloaded, payload)
	}
	cached, err := os.ReadFile(downloadPath)
	if err != nil {
		t.Fatalf("read downloaded target: %v", err)
	}
	if !bytes.Equal(cached, payload) {
		t.Fatal("cached target differs from the signed target payload")
	}

	payloadMu.Lock()
	servedPayload = append([]byte(nil), payload...)
	servedPayload[0] ^= 0x01
	payloadMu.Unlock()

	if _, _, err := client.DownloadTarget(targetInfo,
		filepath.Join(targetsDir, "tampered.bin"), ""); err == nil {
		t.Fatal("TUF client accepted target bytes that do not match signed metadata hashes")
	}
	if _, err := os.Stat(filepath.Join(targetsDir, "tampered.bin")); !errors.Is(err, os.ErrNotExist) {
		t.Fatalf("tampered target must not be persisted; stat error = %v", err)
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
