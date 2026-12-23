package bridge

/*
#cgo CFLAGS: -std=c11 -O2 -fstack-protector-strong -D_FORTIFY_SOURCE=2 -I${SRCDIR}/../../../include
#cgo LDFLAGS: -lcrypto
#include <stdlib.h>
#include <openssl/evp.h>
#include "harpy/pqc.h"
*/
import "C"

import (
	"crypto"
	"crypto/mldsa"
	"crypto/rand"
	"crypto/x509"
	"errors"
	"fmt"
	"io"
	"sync"
	"unsafe"

	"github.com/sigstore/sigstore/pkg/signature"
)

const (
	maxMessageBytes   = 32 << 20
	maxSignatureBytes = 65536
	maxPublicDERBytes = 8192
)

var (
	ErrClosed            = errors.New("HARPY ML-DSA signer is closed")
	ErrUnsupportedOption = errors.New("TAP 21 ML-DSA-65 v1 requires pure ML-DSA with an empty context")
)

// Signer owns one ephemeral OpenSSL EVP ML-DSA-65 private-key object.
// The key is never exported and remains in process memory until Close.
type Signer struct {
	mu      sync.Mutex
	private *C.EVP_PKEY
	public  *mldsa.PublicKey
}

// NewEphemeralMLDSA65 creates an ephemeral ML-DSA-65 key with the HARPY EVP
// adapter and parses its SubjectPublicKeyInfo with Go's independent parser.
func NewEphemeralMLDSA65() (*Signer, error) {
	if C.harpy_pqc_provider_check() != C.HARPY_PQC_OK {
		return nil, errors.New("OpenSSL default provider does not expose required HARPY PQC algorithms")
	}

	var privateKey *C.EVP_PKEY
	if result := C.harpy_pqc_keygen(C.HARPY_PQC_ML_DSA_65, &privateKey); result != C.HARPY_PQC_OK {
		return nil, fmt.Errorf("HARPY ML-DSA-65 key generation failed with adapter status %d", int(result))
	}
	if privateKey == nil {
		return nil, errors.New("HARPY ML-DSA-65 key generation returned a nil private key")
	}

	var der *C.uchar
	var derLen C.size_t
	if result := C.harpy_pqc_public_key_export(privateKey, &der, &derLen); result != C.HARPY_PQC_OK {
		C.EVP_PKEY_free(privateKey)
		return nil, fmt.Errorf("HARPY public-key export failed with adapter status %d", int(result))
	}
	if der == nil || derLen == 0 || derLen > maxPublicDERBytes {
		C.harpy_pqc_buffer_free(der, derLen)
		C.EVP_PKEY_free(privateKey)
		return nil, errors.New("HARPY exported an invalid ML-DSA-65 public-key encoding")
	}

	derBytes := C.GoBytes(unsafe.Pointer(der), C.int(derLen))
	C.harpy_pqc_buffer_free(der, derLen)

	parsed, err := x509.ParsePKIXPublicKey(derBytes)
	if err != nil {
		C.EVP_PKEY_free(privateKey)
		return nil, fmt.Errorf("Go could not parse HARPY ML-DSA-65 SubjectPublicKeyInfo: %w", err)
	}
	publicKey, ok := parsed.(*mldsa.PublicKey)
	if !ok || publicKey.Parameters() != mldsa.MLDSA65() {
		C.EVP_PKEY_free(privateKey)
		return nil, errors.New("HARPY public key is not the expected ML-DSA-65 parameter set")
	}

	return &Signer{private: privateKey, public: publicKey}, nil
}

// Public implements crypto.Signer. The returned key is immutable and contains
// only public material.
func (s *Signer) Public() crypto.PublicKey {
	if s == nil {
		return nil
	}
	return s.public
}

// PublicKey implements sigstore's external signer interface used by go-tuf.
func (s *Signer) PublicKey(opts ...signature.PublicKeyOption) (crypto.PublicKey, error) {
	if s == nil || s.public == nil {
		return nil, ErrClosed
	}
	if len(opts) != 0 {
		return nil, ErrUnsupportedOption
	}
	return s.public, nil
}

// Sign implements crypto.Signer. TAP 21 v1 requires pure ML-DSA with an empty
// context; it also supplies the complete pre-signing bytes to this method.
func (s *Signer) Sign(_ io.Reader, message []byte, opts crypto.SignerOpts) ([]byte, error) {
	if s == nil {
		return nil, ErrClosed
	}
	if len(message) > maxMessageBytes {
		return nil, fmt.Errorf("TUF signing message exceeds %d bytes", maxMessageBytes)
	}
	if opts != nil {
		switch option := opts.(type) {
		case crypto.Hash:
			if option != crypto.Hash(0) {
				return nil, ErrUnsupportedOption
			}
		case *mldsa.Options:
			if option != nil && option.Context != "" {
				return nil, ErrUnsupportedOption
			}
		default:
			return nil, ErrUnsupportedOption
		}
	}

	s.mu.Lock()
	defer s.mu.Unlock()
	if s.private == nil {
		return nil, ErrClosed
	}

	var messageMemory unsafe.Pointer
	var messagePointer *C.uchar
	if len(message) > 0 {
		messageMemory = C.CBytes(message)
		if messageMemory == nil {
			return nil, errors.New("could not allocate C signing-message buffer")
		}
		defer C.free(messageMemory)
		messagePointer = (*C.uchar)(messageMemory)
	}

	var signature *C.uchar
	var signatureLen C.size_t
	result := C.harpy_pqc_sign(
		s.private,
		messagePointer,
		C.size_t(len(message)),
		nil,
		0,
		&signature,
		&signatureLen,
	)
	if result != C.HARPY_PQC_OK {
		return nil, fmt.Errorf("HARPY ML-DSA-65 signing failed with adapter status %d", int(result))
	}
	if signature == nil || signatureLen == 0 || signatureLen > maxSignatureBytes {
		C.harpy_pqc_buffer_free(signature, signatureLen)
		return nil, errors.New("HARPY returned an invalid ML-DSA-65 signature buffer")
	}

	output := C.GoBytes(unsafe.Pointer(signature), C.int(signatureLen))
	C.harpy_pqc_buffer_free(signature, signatureLen)
	return output, nil
}

// SignMessage implements sigstore's signature.Signer interface. go-tuf calls
// this with TAP 21's fully prepared payload and no extra signing options.
func (s *Signer) SignMessage(message io.Reader, opts ...signature.SignOption) ([]byte, error) {
	if len(opts) != 0 {
		return nil, ErrUnsupportedOption
	}
	if message == nil {
		return nil, errors.New("TUF signing message must not be nil")
	}

	payload, err := io.ReadAll(io.LimitReader(message, maxMessageBytes+1))
	if err != nil {
		return nil, fmt.Errorf("read TUF signing payload: %w", err)
	}
	if len(payload) > maxMessageBytes {
		return nil, fmt.Errorf("TUF signing payload exceeds %d bytes", maxMessageBytes)
	}

	return s.Sign(rand.Reader, payload, &mldsa.Options{Context: ""})
}

// VerifyWithOpenSSL checks a Go ML-DSA-65 signature using the HARPY EVP
// verifier. This is the reverse direction of the go-tuf signer cross-check.
func VerifyWithOpenSSL(publicKey *mldsa.PublicKey, message, context, signatureBytes []byte) error {
	if publicKey == nil || publicKey.Parameters() != mldsa.MLDSA65() {
		return errors.New("expected a non-nil ML-DSA-65 public key")
	}
	if len(message) > maxMessageBytes || len(context) > 255 ||
		len(signatureBytes) == 0 || len(signatureBytes) > maxSignatureBytes {
		return errors.New("OpenSSL verification input exceeds the HARPY adapter bounds")
	}

	derBytes, err := x509.MarshalPKIXPublicKey(publicKey)
	if err != nil {
		return fmt.Errorf("marshal Go ML-DSA-65 public key: %w", err)
	}
	if len(derBytes) == 0 || len(derBytes) > maxPublicDERBytes {
		return errors.New("Go ML-DSA-65 public-key DER exceeds the HARPY adapter bound")
	}

	derMemory := C.CBytes(derBytes)
	if derMemory == nil {
		return errors.New("could not allocate C public-key buffer")
	}
	defer C.free(derMemory)

	var opensslPublic *C.EVP_PKEY
	result := C.harpy_pqc_public_key_import(
		C.HARPY_PQC_ML_DSA_65,
		(*C.uchar)(derMemory),
		C.size_t(len(derBytes)),
		&opensslPublic,
	)
	if result != C.HARPY_PQC_OK {
		return fmt.Errorf("HARPY could not import Go ML-DSA-65 key: adapter status %d", int(result))
	}
	defer C.EVP_PKEY_free(opensslPublic)

	var messageMemory, contextMemory, signatureMemory unsafe.Pointer
	var messagePointer, contextPointer, signaturePointer *C.uchar

	if len(message) > 0 {
		messageMemory = C.CBytes(message)
		if messageMemory == nil {
			return errors.New("could not allocate C message buffer")
		}
		defer C.free(messageMemory)
		messagePointer = (*C.uchar)(messageMemory)
	}
	if len(context) > 0 {
		contextMemory = C.CBytes(context)
		if contextMemory == nil {
			return errors.New("could not allocate C context buffer")
		}
		defer C.free(contextMemory)
		contextPointer = (*C.uchar)(contextMemory)
	}
	signatureMemory = C.CBytes(signatureBytes)
	if signatureMemory == nil {
		return errors.New("could not allocate C signature buffer")
	}
	defer C.free(signatureMemory)
	signaturePointer = (*C.uchar)(signatureMemory)

	result = C.harpy_pqc_verify(
		opensslPublic,
		messagePointer,
		C.size_t(len(message)),
		contextPointer,
		C.size_t(len(context)),
		signaturePointer,
		C.size_t(len(signatureBytes)),
	)
	if result != C.HARPY_PQC_OK {
		return fmt.Errorf("HARPY OpenSSL verifier rejected the Go ML-DSA-65 signature: adapter status %d", int(result))
	}
	return nil
}

// Close releases the ephemeral provider-managed private key. It is safe to
// call more than once. Callers must not use the signer after Close.
func (s *Signer) Close() {
	if s == nil {
		return
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.private != nil {
		C.EVP_PKEY_free(s.private)
		s.private = nil
	}
}
