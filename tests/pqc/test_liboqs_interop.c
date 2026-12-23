#include "harpy/pqc.h"

#include <stdio.h>
#include <string.h>

#include <oqs/oqs.h>
#include <oqs/kem.h>
#include <oqs/sig.h>

#include <openssl/core_names.h>
#include <openssl/crypto.h>
#include <openssl/params.h>

static const unsigned char test_message[] =
    "HARPY PQC independent interoperability test; do not use as production data";
static const unsigned char test_context[] = {
    0x48, 0x41, 0x52, 0x50, 0x59, 0x2d, 0x49, 0x4e, 0x54, 0x45, 0x52, 0x4f, 0x50
};

typedef struct {
    harpy_pqc_algorithm harpy_algorithm;
    const char *openssl_name;
    const char *oqs_name;
    int is_kem;
} algorithm_case;

static const algorithm_case algorithms[] = {
    { HARPY_PQC_ML_KEM_512, "ML-KEM-512", "ML-KEM-512", 1 },
    { HARPY_PQC_ML_KEM_768, "ML-KEM-768", "ML-KEM-768", 1 },
    { HARPY_PQC_ML_KEM_1024, "ML-KEM-1024", "ML-KEM-1024", 1 },
    { HARPY_PQC_ML_DSA_44, "ML-DSA-44", "ML-DSA-44", 0 },
    { HARPY_PQC_ML_DSA_65, "ML-DSA-65", "ML-DSA-65", 0 },
    { HARPY_PQC_ML_DSA_87, "ML-DSA-87", "ML-DSA-87", 0 },
    { HARPY_PQC_SLH_DSA_SHA2_128S, "SLH-DSA-SHA2-128s", "SLH_DSA_PURE_SHA2_128S", 0 },
    { HARPY_PQC_SLH_DSA_SHA2_192S, "SLH-DSA-SHA2-192s", "SLH_DSA_PURE_SHA2_192S", 0 },
    { HARPY_PQC_SLH_DSA_SHA2_256S, "SLH-DSA-SHA2-256s", "SLH_DSA_PURE_SHA2_256S", 0 },
    { HARPY_PQC_SLH_DSA_SHA2_128F, "SLH-DSA-SHA2-128f", "SLH_DSA_PURE_SHA2_128F", 0 },
    { HARPY_PQC_SLH_DSA_SHA2_192F, "SLH-DSA-SHA2-192f", "SLH_DSA_PURE_SHA2_192F", 0 },
    { HARPY_PQC_SLH_DSA_SHA2_256F, "SLH-DSA-SHA2-256f", "SLH_DSA_PURE_SHA2_256F", 0 },
    { HARPY_PQC_SLH_DSA_SHAKE_128S, "SLH-DSA-SHAKE-128s", "SLH_DSA_PURE_SHAKE_128S", 0 },
    { HARPY_PQC_SLH_DSA_SHAKE_192S, "SLH-DSA-SHAKE-192s", "SLH_DSA_PURE_SHAKE_192S", 0 },
    { HARPY_PQC_SLH_DSA_SHAKE_256S, "SLH-DSA-SHAKE-256s", "SLH_DSA_PURE_SHAKE_256S", 0 },
    { HARPY_PQC_SLH_DSA_SHAKE_128F, "SLH-DSA-SHAKE-128f", "SLH_DSA_PURE_SHAKE_128F", 0 },
    { HARPY_PQC_SLH_DSA_SHAKE_192F, "SLH-DSA-SHAKE-192f", "SLH_DSA_PURE_SHAKE_192F", 0 },
    { HARPY_PQC_SLH_DSA_SHAKE_256F, "SLH-DSA-SHAKE-256f", "SLH_DSA_PURE_SHAKE_256F", 0 }
};

static int fail(const char *algorithm, const char *operation)
{
    fprintf(stderr, "[FAIL] %s: %s\n", algorithm, operation);
    return 0;
}

static EVP_PKEY *import_raw_public_key(const char *algorithm,
                                      const unsigned char *raw_public,
                                      size_t raw_public_len)
{
    EVP_PKEY_CTX *ctx = NULL;
    EVP_PKEY *key = NULL;
    OSSL_PARAM params[2];

    if (algorithm == NULL || raw_public == NULL || raw_public_len == 0)
        return NULL;

    params[0] = OSSL_PARAM_construct_octet_string(
        OSSL_PKEY_PARAM_PUB_KEY, (void *)raw_public, raw_public_len);
    params[1] = OSSL_PARAM_construct_end();

    ctx = EVP_PKEY_CTX_new_from_name(NULL, algorithm, "provider=default");
    if (ctx == NULL || EVP_PKEY_fromdata_init(ctx) <= 0 ||
        EVP_PKEY_fromdata(ctx, &key, EVP_PKEY_PUBLIC_KEY, params) <= 0) {
        EVP_PKEY_free(key);
        key = NULL;
    }

    EVP_PKEY_CTX_free(ctx);
    return key;
}

static int export_raw_public_key(EVP_PKEY *key,
                                 unsigned char **raw_public,
                                 size_t *raw_public_len)
{
    size_t required = 0;
    unsigned char *buffer = NULL;

    if (raw_public != NULL)
        *raw_public = NULL;
    if (raw_public_len != NULL)
        *raw_public_len = 0;
    if (key == NULL || raw_public == NULL || raw_public_len == NULL)
        return 0;

    if (EVP_PKEY_get_octet_string_param(
            key, OSSL_PKEY_PARAM_PUB_KEY, NULL, 0, &required) <= 0 ||
        required == 0 || required > 8192)
        return 0;

    buffer = OPENSSL_malloc(required);
    if (buffer == NULL)
        return 0;

    if (EVP_PKEY_get_octet_string_param(
            key, OSSL_PKEY_PARAM_PUB_KEY, buffer, required, raw_public_len) <= 0 ||
        *raw_public_len != required) {
        OPENSSL_clear_free(buffer, required);
        *raw_public_len = 0;
        return 0;
    }

    *raw_public = buffer;
    return 1;
}

static int test_kem_interoperability(const algorithm_case *test)
{
    OQS_KEM *oqs_kem = NULL;
    EVP_PKEY *evp_recipient_public = NULL;
    EVP_PKEY *evp_recipient_private = NULL;
    unsigned char *oqs_public = NULL;
    unsigned char *oqs_private = NULL;
    unsigned char *oqs_ciphertext = NULL;
    unsigned char *oqs_secret = NULL;
    unsigned char *evp_ciphertext = NULL;
    unsigned char *evp_secret = NULL;
    unsigned char *evp_decapsulated_secret = NULL;
    size_t evp_ciphertext_len = 0;
    size_t evp_secret_len = 0;
    size_t evp_decapsulated_secret_len = 0;
    size_t evp_public_len = 0;
    unsigned char *evp_public_raw = NULL;
    int success = 0;

    oqs_kem = OQS_KEM_new(test->oqs_name);
    if (oqs_kem == NULL)
        return fail(test->openssl_name, "liboqs KEM is unavailable in the pinned build");

    oqs_public = OPENSSL_malloc(oqs_kem->length_public_key);
    oqs_private = OPENSSL_malloc(oqs_kem->length_secret_key);
    oqs_ciphertext = OPENSSL_malloc(oqs_kem->length_ciphertext);
    oqs_secret = OPENSSL_malloc(oqs_kem->length_shared_secret);
    if (oqs_public == NULL || oqs_private == NULL ||
        oqs_ciphertext == NULL || oqs_secret == NULL) {
        fail(test->openssl_name, "liboqs test buffer allocation failed");
        goto cleanup;
    }

    /* Direction A: OpenSSL encapsulates to a liboqs-generated recipient key. */
    if (OQS_KEM_keypair(oqs_kem, oqs_public, oqs_private) != OQS_SUCCESS) {
        fail(test->openssl_name, "liboqs keypair generation failed");
        goto cleanup;
    }

    evp_recipient_public = import_raw_public_key(
        test->openssl_name, oqs_public, oqs_kem->length_public_key);
    if (evp_recipient_public == NULL) {
        fail(test->openssl_name, "OpenSSL could not import liboqs public key");
        goto cleanup;
    }

    if (harpy_pqc_encapsulate(evp_recipient_public,
                              &evp_ciphertext, &evp_ciphertext_len,
                              &evp_secret, &evp_secret_len) != HARPY_PQC_OK) {
        fail(test->openssl_name, "HARPY/OpenSSL encapsulation to liboqs key failed");
        goto cleanup;
    }
    if (evp_ciphertext_len != oqs_kem->length_ciphertext ||
        evp_secret_len != oqs_kem->length_shared_secret) {
        fail(test->openssl_name, "ciphertext/shared-secret length differs across providers");
        goto cleanup;
    }
    if (OQS_KEM_decaps(oqs_kem, oqs_secret, evp_ciphertext, oqs_private) != OQS_SUCCESS) {
        fail(test->openssl_name, "liboqs could not decapsulate OpenSSL ciphertext");
        goto cleanup;
    }
    if (CRYPTO_memcmp(evp_secret, oqs_secret, evp_secret_len) != 0) {
        fail(test->openssl_name, "OpenSSL encapsulation and liboqs decapsulation secrets differ");
        goto cleanup;
    }

    /* Direction B: liboqs encapsulates to an OpenSSL-generated recipient key. */
    if (harpy_pqc_keygen(test->harpy_algorithm, &evp_recipient_private) != HARPY_PQC_OK) {
        fail(test->openssl_name, "HARPY/OpenSSL recipient key generation failed");
        goto cleanup;
    }
    if (!export_raw_public_key(evp_recipient_private, &evp_public_raw, &evp_public_len)) {
        fail(test->openssl_name, "could not export OpenSSL raw ML-KEM public key");
        goto cleanup;
    }

    if (OQS_KEM_encaps(oqs_kem, oqs_ciphertext, oqs_secret,
                       evp_public_raw) != OQS_SUCCESS) {
        fail(test->openssl_name, "liboqs encapsulation to OpenSSL public key failed");
        goto cleanup;
    }
    if (harpy_pqc_decapsulate(evp_recipient_private, oqs_ciphertext,
                              oqs_kem->length_ciphertext,
                              &evp_decapsulated_secret,
                              &evp_decapsulated_secret_len) != HARPY_PQC_OK) {
        fail(test->openssl_name, "OpenSSL could not decapsulate liboqs ciphertext");
        goto cleanup;
    }
    if (evp_decapsulated_secret_len != oqs_kem->length_shared_secret ||
        CRYPTO_memcmp(evp_decapsulated_secret, oqs_secret,
                      oqs_kem->length_shared_secret) != 0) {
        fail(test->openssl_name, "liboqs encapsulation and OpenSSL decapsulation secrets differ");
        goto cleanup;
    }

    printf("[PASS] %s: OpenSSL/liboqs KEM interoperability in both directions\n",
           test->openssl_name);
    success = 1;

cleanup:
    EVP_PKEY_free(evp_recipient_public);
    EVP_PKEY_free(evp_recipient_private);
    OPENSSL_clear_free(oqs_public, oqs_kem == NULL ? 0 : oqs_kem->length_public_key);
    OPENSSL_clear_free(oqs_private, oqs_kem == NULL ? 0 : oqs_kem->length_secret_key);
    OPENSSL_clear_free(oqs_ciphertext, oqs_kem == NULL ? 0 : oqs_kem->length_ciphertext);
    OPENSSL_clear_free(oqs_secret, oqs_kem == NULL ? 0 : oqs_kem->length_shared_secret);
    harpy_pqc_buffer_free(evp_ciphertext, evp_ciphertext_len);
    harpy_pqc_buffer_free(evp_secret, evp_secret_len);
    harpy_pqc_buffer_free(evp_decapsulated_secret, evp_decapsulated_secret_len);
    OPENSSL_clear_free(evp_public_raw, evp_public_len);
    OQS_KEM_free(oqs_kem);
    return success;
}

static int test_signature_interoperability(const algorithm_case *test)
{
    OQS_SIG *oqs_sig = NULL;
    EVP_PKEY *evp_public = NULL;
    EVP_PKEY *evp_private = NULL;
    unsigned char *oqs_public = NULL;
    unsigned char *oqs_private = NULL;
    unsigned char *oqs_signature = NULL;
    size_t oqs_signature_len = 0;
    unsigned char *evp_signature = NULL;
    size_t evp_signature_len = 0;
    unsigned char *evp_public_raw = NULL;
    size_t evp_public_len = 0;
    int success = 0;

    oqs_sig = OQS_SIG_new(test->oqs_name);
    if (oqs_sig == NULL)
        return fail(test->openssl_name, "liboqs signature scheme unavailable in pinned build");
    if (!OQS_SIG_supports_ctx_str(test->oqs_name)) {
        fail(test->openssl_name, "liboqs does not expose context-string signing for this parameter set");
        goto cleanup;
    }

    oqs_public = OPENSSL_malloc(oqs_sig->length_public_key);
    oqs_private = OPENSSL_malloc(oqs_sig->length_secret_key);
    oqs_signature = OPENSSL_malloc(oqs_sig->length_signature);
    if (oqs_public == NULL || oqs_private == NULL || oqs_signature == NULL) {
        fail(test->openssl_name, "liboqs signature buffer allocation failed");
        goto cleanup;
    }

    /* Direction A: liboqs signs; OpenSSL verifies. */
    if (OQS_SIG_keypair(oqs_sig, oqs_public, oqs_private) != OQS_SUCCESS) {
        fail(test->openssl_name, "liboqs signature keypair generation failed");
        goto cleanup;
    }

    if (OQS_SIG_sign_with_ctx_str(
            oqs_sig, oqs_signature, &oqs_signature_len,
            test_message, sizeof(test_message) - 1,
            test_context, sizeof(test_context), oqs_private) != OQS_SUCCESS ||
        oqs_signature_len == 0 || oqs_signature_len > oqs_sig->length_signature) {
        fail(test->openssl_name, "liboqs signing failed or returned an invalid signature length");
        goto cleanup;
    }

    evp_public = import_raw_public_key(
        test->openssl_name, oqs_public, oqs_sig->length_public_key);
    if (evp_public == NULL) {
        fail(test->openssl_name, "OpenSSL could not import liboqs signature public key");
        goto cleanup;
    }

    if (harpy_pqc_verify(evp_public, test_message, sizeof(test_message) - 1,
                         test_context, sizeof(test_context),
                         oqs_signature, oqs_signature_len) != HARPY_PQC_OK) {
        fail(test->openssl_name, "OpenSSL could not verify liboqs signature");
        goto cleanup;
    }
    if (harpy_pqc_verify(evp_public, test_message, sizeof(test_message) - 1,
                         (const unsigned char *)"WRONG-CONTEXT", 13,
                         oqs_signature, oqs_signature_len) != HARPY_PQC_VERIFY_FAILED) {
        fail(test->openssl_name, "OpenSSL accepted liboqs signature under a wrong context");
        goto cleanup;
    }

    /* Direction B: OpenSSL signs; liboqs verifies. */
    if (harpy_pqc_keygen(test->harpy_algorithm, &evp_private) != HARPY_PQC_OK) {
        fail(test->openssl_name, "HARPY/OpenSSL signature key generation failed");
        goto cleanup;
    }
    if (!export_raw_public_key(evp_private, &evp_public_raw, &evp_public_len)) {
        fail(test->openssl_name, "could not export OpenSSL raw signature public key");
        goto cleanup;
    }

    if (harpy_pqc_sign(evp_private, test_message, sizeof(test_message) - 1,
                       test_context, sizeof(test_context),
                       &evp_signature, &evp_signature_len) != HARPY_PQC_OK ||
        evp_signature_len == 0 || evp_signature_len != oqs_sig->length_signature) {
        fail(test->openssl_name, "HARPY/OpenSSL signing failed or signature length differs from liboqs");
        goto cleanup;
    }
    if (OQS_SIG_verify_with_ctx_str(
            oqs_sig, test_message, sizeof(test_message) - 1,
            evp_signature, evp_signature_len,
            test_context, sizeof(test_context), evp_public_raw) != OQS_SUCCESS) {
        fail(test->openssl_name, "liboqs could not verify OpenSSL signature");
        goto cleanup;
    }
    if (OQS_SIG_verify_with_ctx_str(
            oqs_sig, test_message, sizeof(test_message) - 1,
            evp_signature, evp_signature_len,
            (const unsigned char *)"WRONG-CONTEXT", 13, evp_public_raw) != OQS_ERROR) {
        fail(test->openssl_name, "liboqs accepted OpenSSL signature under a wrong context");
        goto cleanup;
    }

    printf("[PASS] %s: OpenSSL/liboqs signature interoperability in both directions\n",
           test->openssl_name);
    success = 1;

cleanup:
    EVP_PKEY_free(evp_public);
    EVP_PKEY_free(evp_private);
    OPENSSL_clear_free(oqs_public, oqs_sig == NULL ? 0 : oqs_sig->length_public_key);
    OPENSSL_clear_free(oqs_private, oqs_sig == NULL ? 0 : oqs_sig->length_secret_key);
    OPENSSL_clear_free(oqs_signature, oqs_sig == NULL ? 0 : oqs_sig->length_signature);
    OPENSSL_clear_free(evp_public_raw, evp_public_len);
    harpy_pqc_buffer_free(evp_signature, evp_signature_len);
    OQS_SIG_free(oqs_sig);
    return success;
}

int main(void)
{
    size_t i;

    if (harpy_pqc_provider_check() != HARPY_PQC_OK) {
        fprintf(stderr, "[FAIL] OpenSSL default provider does not expose the HARPY PQC adapter algorithms\n");
        return 1;
    }

    OQS_init();

    for (i = 0; i < sizeof(algorithms) / sizeof(algorithms[0]); ++i) {
        int result = algorithms[i].is_kem
            ? test_kem_interoperability(&algorithms[i])
            : test_signature_interoperability(&algorithms[i]);
        if (!result) {
            OQS_destroy();
            return 1;
        }
    }

    OQS_destroy();
    puts("All independent OpenSSL/liboqs interoperability tests passed.");
    return 0;
}
