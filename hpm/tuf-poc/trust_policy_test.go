package harpyhpm

import (
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"net/http"
	"net/http/httptest"
	"net/url"
	"path/filepath"
	"sync/atomic"
	"testing"
	"time"

	"github.com/theupdateframework/go-tuf/v2/metadata"
)

func cloneRootForTrustPolicyTest(t *testing.T, raw []byte) *metadata.Metadata[metadata.RootType] {
	t.Helper()
	root, err := metadata.Root().FromBytes(raw)
	if err != nil {
		t.Fatalf("parse root fixture: %v", err)
	}
	return root
}

func rootBytesForTrustPolicyTest(t *testing.T, root *metadata.Metadata[metadata.RootType]) []byte {
	t.Helper()
	raw, err := root.ToBytes(false)
	if err != nil {
		t.Fatalf("serialize root fixture: %v", err)
	}
	return raw
}

func TestValidatePQCTrustedRootAcceptsDistinctTAP21Roles(t *testing.T) {
	repository, err := BuildRepository([]byte("HARPY TAP 21 trusted-root policy fixture"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}
	if err := validatePQCTrustedRoot(repository.RootBytes); err != nil {
		t.Fatalf("validatePQCTrustedRoot() rejected valid TAP 21 root: %v", err)
	}
}

func TestValidatePQCTrustedRootRejectsNonMLDSA65Profiles(t *testing.T) {
	repository, err := BuildRepository([]byte("HARPY TAP 21 downgrade test fixture"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}

	for _, roleName := range metadata.TOP_LEVEL_ROLE_NAMES {
		t.Run("wrong-parameter-"+roleName, func(t *testing.T) {
			root := cloneRootForTrustPolicyTest(t, repository.RootBytes)
			keyID := root.Signed.Roles[roleName].KeyIDs[0]
			root.Signed.Keys[keyID].Scheme = metadata.KeySchemeMLDSA44
			if err := validatePQCTrustedRoot(rootBytesForTrustPolicyTest(t, root)); err == nil {
				t.Fatalf("accepted %s role with ML-DSA-44 instead of ML-DSA-65/1", roleName)
			}
		})
	}

	t.Run("classical-key", func(t *testing.T) {
		root := cloneRootForTrustPolicyTest(t, repository.RootBytes)
		publicKey, _, err := ed25519.GenerateKey(rand.Reader)
		if err != nil {
			t.Fatalf("GenerateKey(Ed25519): %v", err)
		}
		classicalKey, err := metadata.KeyFromPublicKey(publicKey)
		if err != nil {
			t.Fatalf("KeyFromPublicKey(Ed25519): %v", err)
		}
		classicalID, err := classicalKey.ID()
		if err != nil {
			t.Fatalf("derive Ed25519 key ID: %v", err)
		}
		root.Signed.Keys[classicalID] = classicalKey
		root.Signed.Roles[metadata.TARGETS].KeyIDs = []string{classicalID}
		if err := validatePQCTrustedRoot(rootBytesForTrustPolicyTest(t, root)); err == nil {
			t.Fatal("accepted a root that delegates targets to a classical Ed25519 key")
		}
	})
}

func TestValidatePQCTrustedRootRejectsInvalidRolePolicy(t *testing.T) {
	repository, err := BuildRepository([]byte("HARPY TAP 21 role policy fixture"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}

	t.Run("missing-top-level-role", func(t *testing.T) {
		root := cloneRootForTrustPolicyTest(t, repository.RootBytes)
		delete(root.Signed.Roles, metadata.TIMESTAMP)
		if err := validatePQCTrustedRoot(rootBytesForTrustPolicyTest(t, root)); err == nil {
			t.Fatal("accepted root without timestamp role")
		}
	})

	t.Run("invalid-threshold", func(t *testing.T) {
		root := cloneRootForTrustPolicyTest(t, repository.RootBytes)
		root.Signed.Roles[metadata.TARGETS].Threshold = 2
		if err := validatePQCTrustedRoot(rootBytesForTrustPolicyTest(t, root)); err == nil {
			t.Fatal("accepted threshold greater than the number of delegated keys")
		}
	})

	t.Run("role-key-reuse", func(t *testing.T) {
		root := cloneRootForTrustPolicyTest(t, repository.RootBytes)
		root.Signed.Roles[metadata.TIMESTAMP].KeyIDs = append(
			[]string(nil), root.Signed.Roles[metadata.ROOT].KeyIDs...)
		if err := validatePQCTrustedRoot(rootBytesForTrustPolicyTest(t, root)); err == nil {
			t.Fatal("accepted a single key reused across distinct TUF roles")
		}
	})

	t.Run("missing-key", func(t *testing.T) {
		root := cloneRootForTrustPolicyTest(t, repository.RootBytes)
		keyID := root.Signed.Roles[metadata.TARGETS].KeyIDs[0]
		delete(root.Signed.Keys, keyID)
		if err := validatePQCTrustedRoot(rootBytesForTrustPolicyTest(t, root)); err == nil {
			t.Fatal("accepted a role that references a missing key")
		}
	})
}

func TestFetchVerifiedTargetRejectsClassicalRootBeforeNetwork(t *testing.T) {
	repository, err := BuildRepository([]byte("HARPY trusted-root preflight fixture"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}
	root := cloneRootForTrustPolicyTest(t, repository.RootBytes)
	publicKey, _, err := ed25519.GenerateKey(rand.Reader)
	if err != nil {
		t.Fatalf("GenerateKey(Ed25519): %v", err)
	}
	classicalKey, err := metadata.KeyFromPublicKey(publicKey)
	if err != nil {
		t.Fatalf("KeyFromPublicKey(Ed25519): %v", err)
	}
	classicalID, err := classicalKey.ID()
	if err != nil {
		t.Fatalf("derive Ed25519 key ID: %v", err)
	}
	root.Signed.Keys[classicalID] = classicalKey
	root.Signed.Roles[metadata.ROOT].KeyIDs = []string{classicalID}
	classicalRoot := rootBytesForTrustPolicyTest(t, root)

	var requests atomic.Int32
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		requests.Add(1)
		w.WriteHeader(http.StatusNotFound)
	}))
	defer server.Close()

	state := t.TempDir()
	_, err = FetchVerifiedTarget(context.Background(), ClientOptions{
		MetadataURL:               server.URL + "/metadata",
		TargetsURL:                server.URL + "/targets",
		TrustedRoot:               classicalRoot,
		LocalMetadataDir:          filepath.Join(state, "metadata"),
		LocalTargetsDir:           filepath.Join(state, "targets"),
		AllowInsecureLoopbackHTTP: true,
	}, "payload.bin")
	if err == nil {
		t.Fatal("FetchVerifiedTarget() accepted a classical root")
	}
	if got := requests.Load(); got != 0 {
		t.Fatalf("TUF client made %d HTTP requests before rejecting the classical root; want 0", got)
	}
}


type staticPolicyFetcher struct {
	data  []byte
	calls int
}

func (f *staticPolicyFetcher) DownloadFile(_ string, _ int64, _ time.Duration) ([]byte, error) {
	f.calls++
	return append([]byte(nil), f.data...), nil
}

func (f *staticPolicyFetcher) DownloadFileContext(_ context.Context, _ string, _ int64) ([]byte, error) {
	f.calls++
	return append([]byte(nil), f.data...), nil
}

func TestPQCPolicyFetcherRejectsDowngradedIntermediateRoot(t *testing.T) {
	repository, err := BuildRepository([]byte("HARPY root-rotation policy fixture"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}
	root := cloneRootForTrustPolicyTest(t, repository.RootBytes)
	publicKey, _, err := ed25519.GenerateKey(rand.Reader)
	if err != nil {
		t.Fatalf("GenerateKey(Ed25519): %v", err)
	}
	classicalKey, err := metadata.KeyFromPublicKey(publicKey)
	if err != nil {
		t.Fatalf("KeyFromPublicKey(Ed25519): %v", err)
	}
	classicalID, err := classicalKey.ID()
	if err != nil {
		t.Fatalf("derive Ed25519 key ID: %v", err)
	}
	root.Signed.Keys[classicalID] = classicalKey
	root.Signed.Roles[metadata.TIMESTAMP].KeyIDs = []string{classicalID}
	classicalRoot := rootBytesForTrustPolicyTest(t, root)

	inner := &staticPolicyFetcher{data: classicalRoot}
	policy := &pqcPolicyFetcher{inner: inner, metadataBaseURL: &url.URL{Scheme: "https", Host: "updates.example.invalid", Path: "/metadata"}}
	_, err = policy.DownloadFileContext(
		context.Background(),
		"https://updates.example.invalid/metadata/2.root.json",
		MaxTrustedRootBytes,
	)
	if err == nil {
		t.Fatal("policy fetcher returned a classical intermediate root to go-tuf")
	}
	if inner.calls != 1 {
		t.Fatalf("inner fetcher calls = %d, want 1", inner.calls)
	}
}

func TestPQCPolicyFetcherLeavesNonRootMetadataToTUF(t *testing.T) {
	inner := &staticPolicyFetcher{data: []byte("not a root document")}
	policy := &pqcPolicyFetcher{inner: inner, metadataBaseURL: &url.URL{Scheme: "https", Host: "updates.example.invalid", Path: "/metadata"}}
	data, err := policy.DownloadFileContext(
		context.Background(),
		"https://updates.example.invalid/metadata/timestamp.json",
		16_384,
	)
	if err != nil {
		t.Fatalf("policy fetcher rejected non-root metadata: %v", err)
	}
	if string(data) != "not a root document" {
		t.Fatalf("returned non-root bytes = %q", data)
	}
}

func TestPQCPolicyFetcherDoesNotTreatTargetFilesAsRootMetadata(t *testing.T) {
	inner := &staticPolicyFetcher{data: []byte("arbitrary target bytes")}
	policy := &pqcPolicyFetcher{
		inner: inner,
		metadataBaseURL: &url.URL{
			Scheme: "https", Host: "updates.example.invalid", Path: "/metadata",
		},
	}
	data, err := policy.DownloadFileContext(
		context.Background(),
		"https://updates.example.invalid/targets/2.root.json",
		1024,
	)
	if err != nil {
		t.Fatalf("policy fetcher misclassified a target as root metadata: %v", err)
	}
	if string(data) != "arbitrary target bytes" {
		t.Fatalf("returned target bytes = %q", data)
	}
}


func delegatedTargetsFixture(t *testing.T, useClassicalKey bool) ([]byte, string) {
	t.Helper()
	repository, err := BuildRepository([]byte("HARPY delegated metadata policy fixture"))
	if err != nil {
		t.Fatalf("BuildRepository() error = %v", err)
	}

	var keyID string
	var key *metadata.Key
	if useClassicalKey {
		publicKey, _, err := ed25519.GenerateKey(rand.Reader)
		if err != nil {
			t.Fatalf("GenerateKey(Ed25519): %v", err)
		}
		key, err = metadata.KeyFromPublicKey(publicKey)
		if err != nil {
			t.Fatalf("KeyFromPublicKey(Ed25519): %v", err)
		}
		keyID, err = key.ID()
		if err != nil {
			t.Fatalf("derive Ed25519 key ID: %v", err)
		}
	} else {
		root := cloneRootForTrustPolicyTest(t, repository.RootBytes)
		keyID = root.Signed.Roles[metadata.TARGETS].KeyIDs[0]
		key = root.Signed.Keys[keyID]
	}

	targets := metadata.Targets()
	targets.Signed.Delegations = &metadata.Delegations{
		Keys: map[string]*metadata.Key{keyID: key},
		Roles: []metadata.DelegatedRole{{
			Name: "packages",
			KeyIDs: []string{keyID},
			Threshold: 1,
			Paths: []string{"packages/*"},
		}},
	}
	data, err := targets.ToBytes(false)
	if err != nil {
		t.Fatalf("serialize delegated targets fixture: %v", err)
	}
	return data, keyID
}

func TestValidatePQCDelegationsAcceptsDistinctMLDSA65Delegation(t *testing.T) {
	data, _ := delegatedTargetsFixture(t, false)
	targets, err := metadata.Targets().FromBytes(data)
	if err != nil {
		t.Fatalf("parse delegated targets fixture: %v", err)
	}
	if err := validatePQCDelegations(targets); err != nil {
		t.Fatalf("validatePQCDelegations() rejected ML-DSA-65 delegation: %v", err)
	}
}

func TestValidatePQCDelegationsRejectsClassicalDelegationKey(t *testing.T) {
	data, _ := delegatedTargetsFixture(t, true)
	targets, err := metadata.Targets().FromBytes(data)
	if err != nil {
		t.Fatalf("parse classical delegated targets fixture: %v", err)
	}
	if err := validatePQCDelegations(targets); err == nil {
		t.Fatal("accepted a delegated role using a classical Ed25519 key")
	}
}

func TestValidatePQCDelegationsRejectsInvalidThresholdAndKeyReuse(t *testing.T) {
	t.Run("threshold-too-large", func(t *testing.T) {
		data, _ := delegatedTargetsFixture(t, false)
		targets, err := metadata.Targets().FromBytes(data)
		if err != nil {
			t.Fatalf("parse delegated targets fixture: %v", err)
		}
		targets.Signed.Delegations.Roles[0].Threshold = 2
		if err := validatePQCDelegations(targets); err == nil {
			t.Fatal("accepted delegated role threshold greater than its key count")
		}
	})

	t.Run("same-key-used-by-different-roles", func(t *testing.T) {
		data, _ := delegatedTargetsFixture(t, false)
		targets, err := metadata.Targets().FromBytes(data)
		if err != nil {
			t.Fatalf("parse delegated targets fixture: %v", err)
		}
		first := targets.Signed.Delegations.Roles[0]
		second := first
		second.Name = "packages-secondary"
		second.Paths = []string{"packages/secondary/*"}
		targets.Signed.Delegations.Roles = append(targets.Signed.Delegations.Roles, second)
		if err := validatePQCDelegations(targets); err == nil {
			t.Fatal("accepted one delegated signing key shared across distinct roles")
		}
	})

	t.Run("missing-key", func(t *testing.T) {
		data, _ := delegatedTargetsFixture(t, false)
		targets, err := metadata.Targets().FromBytes(data)
		if err != nil {
			t.Fatalf("parse delegated targets fixture: %v", err)
		}
		keyID := targets.Signed.Delegations.Roles[0].KeyIDs[0]
		delete(targets.Signed.Delegations.Keys, keyID)
		if err := validatePQCDelegations(targets); err == nil {
			t.Fatal("accepted delegated role referencing an absent public key")
		}
	})
}

func TestPQCPolicyFetcherRejectsClassicalDelegatedMetadataBeforeTUF(t *testing.T) {
	data, _ := delegatedTargetsFixture(t, true)
	inner := &staticPolicyFetcher{data: data}
	policy := &pqcPolicyFetcher{
		inner: inner,
		metadataBaseURL: &url.URL{
			Scheme: "https", Host: "updates.example.invalid", Path: "/metadata",
		},
	}
	_, err := policy.DownloadFileContext(
		context.Background(),
		"https://updates.example.invalid/metadata/targets.json",
		5_000_000,
	)
	if err == nil {
		t.Fatal("policy fetcher returned classical delegated metadata to go-tuf")
	}
}

func TestPQCPolicyFetcherAcceptsNestedMLDSADelegatedMetadata(t *testing.T) {
	data, _ := delegatedTargetsFixture(t, false)
	inner := &staticPolicyFetcher{data: data}
	policy := &pqcPolicyFetcher{
		inner: inner,
		metadataBaseURL: &url.URL{
			Scheme: "https", Host: "updates.example.invalid", Path: "/metadata",
		},
	}
	got, err := policy.DownloadFileContext(
		context.Background(),
		"https://updates.example.invalid/metadata/vendor/tools/targets.json",
		5_000_000,
	)
	if err != nil {
		t.Fatalf("policy fetcher rejected nested ML-DSA delegation: %v", err)
	}
	if string(got) != string(data) {
		t.Fatal("policy fetcher changed delegated metadata bytes")
	}
}

func TestPQCPolicyFetcherIgnoresTargetNamespaceOutsideMetadataBase(t *testing.T) {
	data, _ := delegatedTargetsFixture(t, true)
	inner := &staticPolicyFetcher{data: data}
	policy := &pqcPolicyFetcher{
		inner: inner,
		metadataBaseURL: &url.URL{
			Scheme: "https", Host: "updates.example.invalid", Path: "/metadata",
		},
	}
	got, err := policy.DownloadFileContext(
		context.Background(),
		"https://updates.example.invalid/targets/releases/targets.json",
		5_000_000,
	)
	if err != nil {
		t.Fatalf("metadata policy incorrectly inspected target download namespace: %v", err)
	}
	if string(got) != string(data) {
		t.Fatal("policy fetcher changed target bytes")
	}
}
