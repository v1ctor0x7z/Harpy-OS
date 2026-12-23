#include "harpy/pqc.h"

#include <limits.h>
#include <string.h>

#include <openssl/core_names.h>
#include <openssl/err.h>
#include <openssl/x509.h>
#include <openssl/crypto.h>
#include <openssl/opensslv.h>
#include <openssl/params.h>

static const char *const algorithm_names[HARPY_PQC_ALGORITHM_COUNT] = {
    [HARPY_PQC_ML_KEM_512] = "ML-KEM-512",
    [HARPY_PQC_ML_KEM_768] = "ML-KEM-768",
    [HARPY_PQC_ML_KEM_1024] = "ML-KEM-1024",
    [HARPY_PQC_ML_DSA_44] = "ML-DSA-44",
    [HARPY_PQC_ML_DSA_65] = "ML-DSA-65",
    [HARPY_PQC_ML_DSA_87] = "ML-DSA-87",
    [HARPY_PQC_SLH_DSA_SHA2_128S] = "SLH-DSA-SHA2-128s",
    [HARPY_PQC_SLH_DSA_SHA2_192S] = "SLH-DSA-SHA2-192s",
    [HARPY_PQC_SLH_DSA_SHA2_256S] = "SLH-DSA-SHA2-256s",
    [HARPY_PQC_SLH_DSA_SHA2_128F] = "SLH-DSA-SHA2-128f",
    [HARPY_PQC_SLH_DSA_SHA2_192F] = "SLH-DSA-SHA2-192f",
    [HARPY_PQC_SLH_DSA_SHA2_256F] = "SLH-DSA-SHA2-256f",
    [HARPY_PQC_SLH_DSA_SHAKE_128S] = "SLH-DSA-SHAKE-128s",
    [HARPY_PQC_SLH_DSA_SHAKE_192S] = "SLH-DSA-SHAKE-192s",
    [HARPY_PQC_SLH_DSA_SHAKE_256S] = "SLH-DSA-SHAKE-256s",
    [HARPY_PQC_SLH_DSA_SHAKE_128F] = "SLH-DSA-SHAKE-128f",
    [HARPY_PQC_SLH_DSA_SHAKE_192F] = "SLH-DSA-SHAKE-192f",
    [HARPY_PQC_SLH_DSA_SHAKE_256F] = "SLH-DSA-SHAKE-256f"
};

static int algorithm_is_kem(harpy_pqc_algorithm algorithm)
{
    return algorithm >= HARPY_PQC_ML_KEM_512 &&
           algorithm <= HARPY_PQC_ML_KEM_1024;
}

static int algorithm_is_signature(harpy_pqc_algorithm algorithm)
{
    return algorithm >= HARPY_PQC_ML_DSA_44 &&
           algorithm < HARPY_PQC_ALGORITHM_COUNT;
}

static size_t expected_kem_ciphertext_length(const EVP_PKEY *key)
{
    if (key == NULL)
        return 0;
    if (EVP_PKEY_is_a(key, "ML-KEM-512") == 1)
        return 768;
    if (EVP_PKEY_is_a(key, "ML-KEM-768") == 1)
        return 1088;
    if (EVP_PKEY_is_a(key, "ML-KEM-1024") == 1)
        return 1568;
    return 0;
}

static int key_matches_family(const EVP_PKEY *key, int kem_family)
{
    int i;

    if (key == NULL)
        return 0;

    for (i = 0; i < HARPY_PQC_ALGORITHM_COUNT; ++i) {
        harpy_pqc_algorithm algorithm = (harpy_pqc_algorithm)i;
        if ((kem_family && algorithm_is_kem(algorithm)) ||
            (!kem_family && algorithm_is_signature(algorithm))) {
            if (EVP_PKEY_is_a(key, algorithm_names[i]) == 1)
                return 1;
        }
    }
    return 0;
}

static int key_matches_algorithm(const EVP_PKEY *key,
                                 harpy_pqc_algorithm algorithm)
{
    const char *name = harpy_pqc_algorithm_name(algorithm);
    if (key == NULL || name == NULL)
        return 0;
    return EVP_PKEY_is_a(key, name) == 1;
}

static const char *key_signature_algorithm_name(const EVP_PKEY *key)
{
    int i;

    if (key == NULL)
        return NULL;

    for (i = HARPY_PQC_ML_DSA_44; i < HARPY_PQC_ALGORITHM_COUNT; ++i) {
        if (EVP_PKEY_is_a(key, algorithm_names[i]) == 1)
            return algorithm_names[i];
    }
    return NULL;
}

static size_t expected_signature_length(const EVP_PKEY *key)
{
    if (key == NULL)
        return 0;

    if (EVP_PKEY_is_a(key, "ML-DSA-44") == 1)
        return 2420;
    if (EVP_PKEY_is_a(key, "ML-DSA-65") == 1)
        return 3309;
    if (EVP_PKEY_is_a(key, "ML-DSA-87") == 1)
        return 4627;

    if (EVP_PKEY_is_a(key, "SLH-DSA-SHA2-128s") == 1 ||
        EVP_PKEY_is_a(key, "SLH-DSA-SHAKE-128s") == 1)
        return 7856;
    if (EVP_PKEY_is_a(key, "SLH-DSA-SHA2-128f") == 1 ||
        EVP_PKEY_is_a(key, "SLH-DSA-SHAKE-128f") == 1)
        return 17088;
    if (EVP_PKEY_is_a(key, "SLH-DSA-SHA2-192s") == 1 ||
        EVP_PKEY_is_a(key, "SLH-DSA-SHAKE-192s") == 1)
        return 16224;
    if (EVP_PKEY_is_a(key, "SLH-DSA-SHA2-192f") == 1 ||
        EVP_PKEY_is_a(key, "SLH-DSA-SHAKE-192f") == 1)
        return 35664;
    if (EVP_PKEY_is_a(key, "SLH-DSA-SHA2-256s") == 1 ||
        EVP_PKEY_is_a(key, "SLH-DSA-SHAKE-256s") == 1)
        return 29792;
    if (EVP_PKEY_is_a(key, "SLH-DSA-SHA2-256f") == 1 ||
        EVP_PKEY_is_a(key, "SLH-DSA-SHAKE-256f") == 1)
        return 49856;

    return 0;
}

static int key_is_supported(const EVP_PKEY *key)
{
    return key_matches_family(key, 1) || key_matches_family(key, 0);
}

const char *harpy_pqc_algorithm_name(harpy_pqc_algorithm algorithm)
{
    if ((unsigned int)algorithm >= (unsigned int)HARPY_PQC_ALGORITHM_COUNT)
        return NULL;
    return algorithm_names[algorithm];
}

harpy_pqc_result harpy_pqc_provider_check(void)
{
#if OPENSSL_VERSION_MAJOR < 3 || \
    (OPENSSL_VERSION_MAJOR == 3 && OPENSSL_VERSION_MINOR < 5)
    return HARPY_PQC_UNSUPPORTED;
#else
    int i;
    for (i = 0; i < HARPY_PQC_ALGORITHM_COUNT; ++i) {
        EVP_PKEY_CTX *ctx = EVP_PKEY_CTX_new_from_name(
            NULL, algorithm_names[i], "provider=default");
        if (ctx == NULL)
            return HARPY_PQC_UNSUPPORTED;
        EVP_PKEY_CTX_free(ctx);

        if (algorithm_is_signature((harpy_pqc_algorithm)i)) {
            EVP_SIGNATURE *signature = EVP_SIGNATURE_fetch(
                NULL, algorithm_names[i], "provider=default");
            if (signature == NULL)
                return HARPY_PQC_UNSUPPORTED;
            EVP_SIGNATURE_free(signature);
        }
    }
    return HARPY_PQC_OK;
#endif
}

harpy_pqc_result harpy_pqc_keygen(harpy_pqc_algorithm algorithm,
                                  EVP_PKEY **out_key)
{
    EVP_PKEY_CTX *ctx = NULL;
    EVP_PKEY *key = NULL;
    const char *name = harpy_pqc_algorithm_name(algorithm);
    harpy_pqc_result result = HARPY_PQC_CRYPTO_FAILURE;

    if (out_key != NULL)
        *out_key = NULL;
    if (out_key == NULL || name == NULL)
        return HARPY_PQC_INVALID_ARGUMENT;
    ERR_clear_error();

    ctx = EVP_PKEY_CTX_new_from_name(NULL, name, "provider=default");
    if (ctx == NULL || EVP_PKEY_keygen_init(ctx) <= 0 ||
        EVP_PKEY_generate(ctx, &key) <= 0 || key == NULL)
        goto cleanup;

    if (!key_matches_algorithm(key, algorithm)) {
        result = HARPY_PQC_INVALID_KEY;
        goto cleanup;
    }

    *out_key = key;
    key = NULL;
    result = HARPY_PQC_OK;

cleanup:
    EVP_PKEY_free(key);
    EVP_PKEY_CTX_free(ctx);
    return result;
}

harpy_pqc_result harpy_pqc_public_key_export(EVP_PKEY *key,
                                             unsigned char **out_der,
                                             size_t *out_der_len)
{
    unsigned char *der = NULL;
    unsigned char *cursor;
    int encoded_len;

    if (out_der != NULL)
        *out_der = NULL;
    if (out_der_len != NULL)
        *out_der_len = 0;
    if (key == NULL || out_der == NULL || out_der_len == NULL)
        return HARPY_PQC_INVALID_ARGUMENT;
    if (!key_is_supported(key))
        return HARPY_PQC_INVALID_KEY;

    ERR_clear_error();
    encoded_len = i2d_PUBKEY(key, NULL);
    if (encoded_len <= 0 || encoded_len > 8192)
        return HARPY_PQC_CRYPTO_FAILURE;

    der = OPENSSL_malloc((size_t)encoded_len);
    if (der == NULL)
        return HARPY_PQC_CRYPTO_FAILURE;
    cursor = der;
    if (i2d_PUBKEY(key, &cursor) != encoded_len) {
        OPENSSL_clear_free(der, (size_t)encoded_len);
        return HARPY_PQC_CRYPTO_FAILURE;
    }

    *out_der = der;
    *out_der_len = (size_t)encoded_len;
    return HARPY_PQC_OK;
}

harpy_pqc_result harpy_pqc_public_key_import(harpy_pqc_algorithm algorithm,
                                             const unsigned char *der,
                                             size_t der_len,
                                             EVP_PKEY **out_public_key)
{
    const unsigned char *cursor = der;
    EVP_PKEY *key = NULL;
    const char *name = harpy_pqc_algorithm_name(algorithm);

    if (out_public_key != NULL)
        *out_public_key = NULL;
    if (out_public_key == NULL || der == NULL || der_len == 0 ||
        der_len > LONG_MAX || der_len > 8192 || name == NULL)
        return HARPY_PQC_INVALID_ARGUMENT;
    ERR_clear_error();

    key = d2i_PUBKEY_ex(NULL, &cursor, (long)der_len,
                        NULL, "provider=default");
    if (key == NULL || cursor != der + der_len ||
        EVP_PKEY_is_a(key, name) != 1) {
        EVP_PKEY_free(key);
        return HARPY_PQC_INVALID_KEY;
    }

    *out_public_key = key;
    return HARPY_PQC_OK;
}

harpy_pqc_result harpy_pqc_encapsulate(EVP_PKEY *recipient_public_key,
                                       unsigned char **out_ciphertext,
                                       size_t *out_ciphertext_len,
                                       unsigned char **out_shared_secret,
                                       size_t *out_shared_secret_len)
{
    EVP_PKEY_CTX *ctx = NULL;
    unsigned char *ciphertext = NULL;
    unsigned char *secret = NULL;
    size_t ciphertext_len = 0;
    size_t secret_len = 0;
    size_t ciphertext_capacity = 0;
    size_t secret_capacity = 0;
    size_t expected_ciphertext_len = 0;
    harpy_pqc_result result = HARPY_PQC_CRYPTO_FAILURE;

    if (out_ciphertext != NULL)
        *out_ciphertext = NULL;
    if (out_ciphertext_len != NULL)
        *out_ciphertext_len = 0;
    if (out_shared_secret != NULL)
        *out_shared_secret = NULL;
    if (out_shared_secret_len != NULL)
        *out_shared_secret_len = 0;
    if (recipient_public_key == NULL || out_ciphertext == NULL ||
        out_ciphertext_len == NULL || out_shared_secret == NULL ||
        out_shared_secret_len == NULL)
        return HARPY_PQC_INVALID_ARGUMENT;

    if (!key_is_supported(recipient_public_key))
        return HARPY_PQC_INVALID_KEY;
    expected_ciphertext_len = expected_kem_ciphertext_length(recipient_public_key);
    if (!key_matches_family(recipient_public_key, 1) ||
        expected_ciphertext_len == 0)
        return HARPY_PQC_INVALID_KEY;

    ERR_clear_error();
    ctx = EVP_PKEY_CTX_new_from_pkey(NULL, recipient_public_key,
                                     "provider=default");
    if (ctx == NULL || EVP_PKEY_encapsulate_init(ctx, NULL) <= 0 ||
        EVP_PKEY_encapsulate(ctx, NULL, &ciphertext_len, NULL, &secret_len) <= 0 ||
        ciphertext_len != expected_ciphertext_len || secret_len != 32)
        goto cleanup;

    ciphertext_capacity = ciphertext_len;
    secret_capacity = secret_len;
    ciphertext = OPENSSL_malloc(ciphertext_capacity);
    secret = OPENSSL_malloc(secret_capacity);
    if (ciphertext == NULL || secret == NULL)
        goto cleanup;

    ciphertext_len = ciphertext_capacity;
    secret_len = secret_capacity;
    if (EVP_PKEY_encapsulate(ctx, ciphertext, &ciphertext_len,
                             secret, &secret_len) <= 0 ||
        ciphertext_len != expected_ciphertext_len ||
        ciphertext_len > ciphertext_capacity ||
        secret_len != 32 || secret_len > secret_capacity)
        goto cleanup;

    *out_ciphertext = ciphertext;
    *out_ciphertext_len = ciphertext_len;
    *out_shared_secret = secret;
    *out_shared_secret_len = secret_len;
    ciphertext = NULL;
    secret = NULL;
    result = HARPY_PQC_OK;

cleanup:
    OPENSSL_clear_free(ciphertext, ciphertext_capacity);
    OPENSSL_clear_free(secret, secret_capacity);
    EVP_PKEY_CTX_free(ctx);
    return result;
}

harpy_pqc_result harpy_pqc_decapsulate(EVP_PKEY *recipient_private_key,
                                       const unsigned char *ciphertext,
                                       size_t ciphertext_len,
                                       unsigned char **out_shared_secret,
                                       size_t *out_shared_secret_len)
{
    EVP_PKEY_CTX *ctx = NULL;
    unsigned char *secret = NULL;
    size_t secret_len = 0;
    size_t secret_capacity = 0;
    harpy_pqc_result result = HARPY_PQC_CRYPTO_FAILURE;

    if (out_shared_secret != NULL)
        *out_shared_secret = NULL;
    if (out_shared_secret_len != NULL)
        *out_shared_secret_len = 0;
    if (recipient_private_key == NULL || ciphertext == NULL ||
        ciphertext_len == 0 || out_shared_secret == NULL ||
        out_shared_secret_len == NULL)
        return HARPY_PQC_INVALID_ARGUMENT;

    if (!key_matches_family(recipient_private_key, 1))
        return HARPY_PQC_INVALID_KEY;
    if (expected_kem_ciphertext_length(recipient_private_key) != ciphertext_len)
        return HARPY_PQC_INVALID_ARGUMENT;

    ERR_clear_error();
    ctx = EVP_PKEY_CTX_new_from_pkey(NULL, recipient_private_key,
                                     "provider=default");
    if (ctx == NULL || EVP_PKEY_decapsulate_init(ctx, NULL) <= 0 ||
        EVP_PKEY_decapsulate(ctx, NULL, &secret_len,
                             ciphertext, ciphertext_len) <= 0 ||
        secret_len != 32)
        goto cleanup;

    secret_capacity = secret_len;
    secret = OPENSSL_malloc(secret_capacity);
    if (secret == NULL)
        goto cleanup;
    secret_len = secret_capacity;
    if (EVP_PKEY_decapsulate(ctx, secret, &secret_len,
                             ciphertext, ciphertext_len) <= 0 ||
        secret_len != 32 || secret_len > secret_capacity)
        goto cleanup;

    *out_shared_secret = secret;
    *out_shared_secret_len = secret_len;
    secret = NULL;
    result = HARPY_PQC_OK;

cleanup:
    OPENSSL_clear_free(secret, secret_capacity);
    EVP_PKEY_CTX_free(ctx);
    return result;
}

static harpy_pqc_result signature_context_params(const unsigned char *context,
                                                  size_t context_len,
                                                  OSSL_PARAM params[2],
                                                  const OSSL_PARAM **out_params)
{
    if (context_len > 255 || (context_len > 0 && context == NULL))
        return HARPY_PQC_INVALID_ARGUMENT;
    if (context_len == 0) {
        *out_params = NULL;
        return HARPY_PQC_OK;
    }
    params[0] = OSSL_PARAM_construct_octet_string(
        OSSL_SIGNATURE_PARAM_CONTEXT_STRING,
        (void *)context, context_len);
    params[1] = OSSL_PARAM_construct_end();
    *out_params = params;
    return HARPY_PQC_OK;
}

harpy_pqc_result harpy_pqc_sign(EVP_PKEY *private_key,
                                const unsigned char *message,
                                size_t message_len,
                                const unsigned char *context,
                                size_t context_len,
                                unsigned char **out_signature,
                                size_t *out_signature_len)
{
    EVP_PKEY_CTX *ctx = NULL;
    EVP_SIGNATURE *signature_algorithm = NULL;
    unsigned char *signature = NULL;
    size_t signature_len = 0;
    size_t signature_capacity = 0;
    size_t expected_length = 0;
    const char *signature_name = NULL;
    OSSL_PARAM params[2];
    const OSSL_PARAM *params_ptr = NULL;
    harpy_pqc_result result;

    if (out_signature != NULL)
        *out_signature = NULL;
    if (out_signature_len != NULL)
        *out_signature_len = 0;
    if (private_key == NULL || (message == NULL && message_len != 0) ||
        out_signature == NULL || out_signature_len == NULL)
        return HARPY_PQC_INVALID_ARGUMENT;
    if (message == NULL)
        message = (const unsigned char *)"";
    if (!key_is_supported(private_key))
        return HARPY_PQC_INVALID_KEY;

    result = signature_context_params(context, context_len, params, &params_ptr);
    if (result != HARPY_PQC_OK)
        return result;
    signature_name = key_signature_algorithm_name(private_key);
    expected_length = expected_signature_length(private_key);
    if (signature_name == NULL || expected_length == 0)
        return HARPY_PQC_INVALID_KEY;

    ERR_clear_error();
    signature_algorithm = EVP_SIGNATURE_fetch(NULL, signature_name,
                                               "provider=default");
    ctx = EVP_PKEY_CTX_new_from_pkey(NULL, private_key, "provider=default");
    if (signature_algorithm == NULL || ctx == NULL ||
        EVP_PKEY_sign_message_init(ctx, signature_algorithm, params_ptr) <= 0 ||
        EVP_PKEY_sign(ctx, NULL, &signature_len, message, message_len) <= 0 ||
        signature_len != expected_length || signature_len > 65536) {
        result = HARPY_PQC_CRYPTO_FAILURE;
        goto cleanup;
    }

    signature_capacity = signature_len;
    signature = OPENSSL_malloc(signature_capacity);
    if (signature == NULL) {
        result = HARPY_PQC_CRYPTO_FAILURE;
        goto cleanup;
    }

    signature_len = signature_capacity;
    if (EVP_PKEY_sign(ctx, signature, &signature_len,
                      message, message_len) <= 0 ||
        signature_len != expected_length || signature_len > signature_capacity ||
        signature_len > 65536) {
        result = HARPY_PQC_CRYPTO_FAILURE;
        goto cleanup;
    }

    *out_signature = signature;
    *out_signature_len = signature_len;
    signature = NULL;
    result = HARPY_PQC_OK;

cleanup:
    OPENSSL_clear_free(signature, signature_capacity);
    EVP_PKEY_CTX_free(ctx);
    EVP_SIGNATURE_free(signature_algorithm);
    return result;
}

harpy_pqc_result harpy_pqc_verify(EVP_PKEY *public_key,
                                  const unsigned char *message,
                                  size_t message_len,
                                  const unsigned char *context,
                                  size_t context_len,
                                  const unsigned char *signature,
                                  size_t signature_len)
{
    EVP_PKEY_CTX *ctx = NULL;
    EVP_SIGNATURE *signature_algorithm = NULL;
    const char *signature_name = NULL;
    size_t expected_length = 0;
    OSSL_PARAM params[2];
    const OSSL_PARAM *params_ptr = NULL;
    harpy_pqc_result result;

    if (public_key == NULL || (message == NULL && message_len != 0) ||
        signature == NULL || signature_len == 0 || signature_len > 65536)
        return HARPY_PQC_INVALID_ARGUMENT;
    if (message == NULL)
        message = (const unsigned char *)"";
    if (!key_is_supported(public_key))
        return HARPY_PQC_INVALID_KEY;

    result = signature_context_params(context, context_len, params, &params_ptr);
    if (result != HARPY_PQC_OK)
        return result;
    signature_name = key_signature_algorithm_name(public_key);
    expected_length = expected_signature_length(public_key);
    if (signature_name == NULL || expected_length == 0)
        return HARPY_PQC_INVALID_KEY;
    if (signature_len != expected_length)
        return HARPY_PQC_VERIFY_FAILED;

    ERR_clear_error();
    signature_algorithm = EVP_SIGNATURE_fetch(NULL, signature_name,
                                               "provider=default");
    ctx = EVP_PKEY_CTX_new_from_pkey(NULL, public_key, "provider=default");
    if (signature_algorithm == NULL || ctx == NULL ||
        EVP_PKEY_verify_message_init(ctx, signature_algorithm, params_ptr) <= 0) {
        EVP_PKEY_CTX_free(ctx);
        EVP_SIGNATURE_free(signature_algorithm);
        return HARPY_PQC_CRYPTO_FAILURE;
    }

    {
        int verified = EVP_PKEY_verify(ctx, signature, signature_len,
                                       message, message_len);
        if (verified == 1)
            result = HARPY_PQC_OK;
        else if (verified == 0)
            result = HARPY_PQC_VERIFY_FAILED;
        else
            result = HARPY_PQC_CRYPTO_FAILURE;
    }

    EVP_PKEY_CTX_free(ctx);
    EVP_SIGNATURE_free(signature_algorithm);
    return result;
}

void harpy_pqc_buffer_free(unsigned char *buffer, size_t buffer_len)
{
    if (buffer != NULL)
        OPENSSL_clear_free(buffer, buffer_len);
}
