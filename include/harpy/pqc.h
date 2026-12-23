/*
 * HARPY PQC provider adapter.
 *
 * This layer deliberately wraps OpenSSL EVP APIs; it contains no cryptographic
 * primitive implementation and defines no wire format or protocol.
 */
#ifndef HARPY_PQC_H
#define HARPY_PQC_H

#include <stddef.h>
#include <openssl/evp.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    HARPY_PQC_ML_KEM_512 = 0,
    HARPY_PQC_ML_KEM_768,
    HARPY_PQC_ML_KEM_1024,
    HARPY_PQC_ML_DSA_44,
    HARPY_PQC_ML_DSA_65,
    HARPY_PQC_ML_DSA_87,
    HARPY_PQC_SLH_DSA_SHA2_128S,
    HARPY_PQC_SLH_DSA_SHA2_192S,
    HARPY_PQC_SLH_DSA_SHA2_256S,
    HARPY_PQC_SLH_DSA_SHA2_128F,
    HARPY_PQC_SLH_DSA_SHA2_192F,
    HARPY_PQC_SLH_DSA_SHA2_256F,
    HARPY_PQC_SLH_DSA_SHAKE_128S,
    HARPY_PQC_SLH_DSA_SHAKE_192S,
    HARPY_PQC_SLH_DSA_SHAKE_256S,
    HARPY_PQC_SLH_DSA_SHAKE_128F,
    HARPY_PQC_SLH_DSA_SHAKE_192F,
    HARPY_PQC_SLH_DSA_SHAKE_256F,
    HARPY_PQC_ALGORITHM_COUNT
} harpy_pqc_algorithm;

typedef enum {
    HARPY_PQC_OK = 0,
    HARPY_PQC_INVALID_ARGUMENT = 1,
    HARPY_PQC_UNSUPPORTED = 2,
    HARPY_PQC_INVALID_KEY = 3,
    HARPY_PQC_CRYPTO_FAILURE = 4,
    HARPY_PQC_VERIFY_FAILED = 5
} harpy_pqc_result;

/* Returns the exact standardized OpenSSL algorithm name, or NULL. */
const char *harpy_pqc_algorithm_name(harpy_pqc_algorithm algorithm);

/*
 * Runtime capability gate. Requires OpenSSL 3.5+ and the requested algorithm
 * names in the default provider. It does not establish provider certification.
 */
harpy_pqc_result harpy_pqc_provider_check(void);

/*
 * Generates a provider-managed key pair. Caller owns *out_key and must call
 * EVP_PKEY_free(). This does not persist or protect a production private key.
 */
harpy_pqc_result harpy_pqc_keygen(harpy_pqc_algorithm algorithm,
                                  EVP_PKEY **out_key);

/*
 * Public keys are exported/imported as standard DER SubjectPublicKeyInfo.
 * DER is bounded to 8192 bytes. Returned buffers use OPENSSL_malloc and must
 * be freed with harpy_pqc_buffer_free(). Import checks the expected algorithm
 * identifier but does not authenticate the public key's owner.
 */
harpy_pqc_result harpy_pqc_public_key_export(EVP_PKEY *key,
                                             unsigned char **out_der,
                                             size_t *out_der_len);
harpy_pqc_result harpy_pqc_public_key_import(harpy_pqc_algorithm algorithm,
                                             const unsigned char *der,
                                             size_t der_len,
                                             EVP_PKEY **out_public_key);

/*
 * ML-KEM only. Returned ciphertext is public; returned 32-byte shared secret
 * is sensitive raw key material, NOT a ready-to-use encryption key. Protocol
 * code must authenticate the peer, derive keys with a specified KDF and use
 * authenticated symmetric encryption. Decapsulation may succeed on a modified
 * same-length ciphertext using FIPS 203 implicit rejection.
 */
harpy_pqc_result harpy_pqc_encapsulate(EVP_PKEY *recipient_public_key,
                                       unsigned char **out_ciphertext,
                                       size_t *out_ciphertext_len,
                                       unsigned char **out_shared_secret,
                                       size_t *out_shared_secret_len);
harpy_pqc_result harpy_pqc_decapsulate(EVP_PKEY *recipient_private_key,
                                       const unsigned char *ciphertext,
                                       size_t ciphertext_len,
                                       unsigned char **out_shared_secret,
                                       size_t *out_shared_secret_len);

/*
 * ML-DSA / SLH-DSA only. This uses pure-message signing/verification.
 * Context is an octet string limited to 255 bytes; use a protocol-specific
 * domain-separation context and the exact same bytes during verification.
 */
harpy_pqc_result harpy_pqc_sign(EVP_PKEY *private_key,
                                const unsigned char *message,
                                size_t message_len,
                                const unsigned char *context,
                                size_t context_len,
                                unsigned char **out_signature,
                                size_t *out_signature_len);
harpy_pqc_result harpy_pqc_verify(EVP_PKEY *public_key,
                                  const unsigned char *message,
                                  size_t message_len,
                                  const unsigned char *context,
                                  size_t context_len,
                                  const unsigned char *signature,
                                  size_t signature_len);

/* Frees adapter-owned output buffers and cleanses their contents first. */
void harpy_pqc_buffer_free(unsigned char *buffer, size_t buffer_len);

#ifdef __cplusplus
}
#endif

#endif /* HARPY_PQC_H */
