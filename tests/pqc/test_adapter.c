#include "harpy/pqc.h"

#include <stdio.h>
#include <string.h>

#include <openssl/crypto.h>

static const unsigned char test_message[] =
    "HARPY PQC provider adapter functional test message";
static const unsigned char test_context[] = {
    0x48, 0x41, 0x52, 0x50, 0x59, 0x00, 0x80, 0xff
};

static int check_result(const char *name, harpy_pqc_result actual,
                        harpy_pqc_result expected)
{
    if (actual != expected) {
        fprintf(stderr, "[FAIL] %s: result=%d expected=%d\n",
                name, (int)actual, (int)expected);
        return 0;
    }
    return 1;
}

static int check_true(const char *name, int value)
{
    if (!value) {
        fprintf(stderr, "[FAIL] %s\n", name);
        return 0;
    }
    return 1;
}

static int test_kem(harpy_pqc_algorithm algorithm)
{
    EVP_PKEY *recipient_private = NULL;
    EVP_PKEY *recipient_public = NULL;
    EVP_PKEY *wrong_private = NULL;
    EVP_PKEY *wrong_public = NULL;
    EVP_PKEY *signing_key = NULL;
    unsigned char *public_der = NULL;
    size_t public_der_len = 0;
    unsigned char *wrong_der = NULL;
    size_t wrong_der_len = 0;
    unsigned char *ciphertext = NULL;
    size_t ciphertext_len = 0;
    unsigned char *sender_secret = NULL;
    size_t sender_secret_len = 0;
    unsigned char *recipient_secret = NULL;
    size_t recipient_secret_len = 0;
    unsigned char *wrong_secret = NULL;
    size_t wrong_secret_len = 0;
    unsigned char *tampered_ciphertext = NULL;
    unsigned char *tampered_secret = NULL;
    size_t tampered_secret_len = 0;
    unsigned char *dummy_ciphertext = NULL;
    size_t dummy_ciphertext_len = 0;
    unsigned char *dummy_secret = NULL;
    size_t dummy_secret_len = 0;
    unsigned char *malformed_secret = NULL;
    size_t malformed_secret_len = 0;
    harpy_pqc_result status;
    int ok = 0;
    const char *name = harpy_pqc_algorithm_name(algorithm);

    if (!check_result("KEM key generation",
                      harpy_pqc_keygen(algorithm, &recipient_private),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("KEM public-key export",
                      harpy_pqc_public_key_export(recipient_private,
                                                  &public_der, &public_der_len),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("KEM public-key import",
                      harpy_pqc_public_key_import(algorithm, public_der,
                                                  public_der_len, &recipient_public),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("KEM key encapsulation",
                      harpy_pqc_encapsulate(recipient_public,
                                            &ciphertext, &ciphertext_len,
                                            &sender_secret, &sender_secret_len),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("KEM key decapsulation",
                      harpy_pqc_decapsulate(recipient_private, ciphertext,
                                            ciphertext_len, &recipient_secret,
                                            &recipient_secret_len),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_true("KEM output lengths are non-zero",
                    ciphertext_len > 0 && sender_secret_len > 0 &&
                    sender_secret_len == recipient_secret_len))
        goto cleanup;
    if (!check_true("KEM sender and recipient secrets match",
                    CRYPTO_memcmp(sender_secret, recipient_secret,
                                  sender_secret_len) == 0))
        goto cleanup;

    if (!check_result("wrong-recipient KEM key generation",
                      harpy_pqc_keygen(algorithm, &wrong_private),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("wrong-recipient public-key export",
                      harpy_pqc_public_key_export(wrong_private,
                                                  &wrong_der, &wrong_der_len),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("wrong-recipient public-key import",
                      harpy_pqc_public_key_import(algorithm, wrong_der,
                                                  wrong_der_len, &wrong_public),
                      HARPY_PQC_OK))
        goto cleanup;
    status = harpy_pqc_decapsulate(wrong_private, ciphertext, ciphertext_len,
                                   &wrong_secret, &wrong_secret_len);
    if (!check_result("wrong-recipient decapsulation follows implicit rejection",
                      status, HARPY_PQC_OK))
        goto cleanup;
    if (!check_true("wrong-recipient shared secret differs",
                    wrong_secret_len != sender_secret_len ||
                    CRYPTO_memcmp(wrong_secret, sender_secret,
                                  sender_secret_len) != 0))
        goto cleanup;

    tampered_ciphertext = OPENSSL_memdup(ciphertext, ciphertext_len);
    if (!check_true("allocate tampered ciphertext", tampered_ciphertext != NULL))
        goto cleanup;
    tampered_ciphertext[ciphertext_len / 2] ^= 0x01;
    status = harpy_pqc_decapsulate(recipient_private, tampered_ciphertext,
                                   ciphertext_len, &tampered_secret,
                                   &tampered_secret_len);
    if (!check_result("tampered ciphertext follows implicit rejection",
                      status, HARPY_PQC_OK))
        goto cleanup;
    if (!check_true("tampered ciphertext does not recover original shared secret",
                    tampered_secret_len != sender_secret_len ||
                    CRYPTO_memcmp(tampered_secret, sender_secret,
                                  sender_secret_len) != 0))
        goto cleanup;

    status = harpy_pqc_decapsulate(recipient_private, ciphertext,
                                   ciphertext_len - 1, &malformed_secret,
                                   &malformed_secret_len);
    if (!check_true("malformed ciphertext length is rejected",
                    status != HARPY_PQC_OK && malformed_secret == NULL &&
                    malformed_secret_len == 0))
        goto cleanup;

    if (!check_result("signature key generation for KEM type rejection",
                      harpy_pqc_keygen(HARPY_PQC_ML_DSA_65, &signing_key),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("KEM API rejects signature keys",
                      harpy_pqc_encapsulate(signing_key,
                                            &dummy_ciphertext, &dummy_ciphertext_len,
                                            &dummy_secret, &dummy_secret_len),
                      HARPY_PQC_INVALID_KEY))
        goto cleanup;

    printf("[PASS] %s adapter encapsulation/decapsulation, DER round-trip and negative cases\n",
           name);
    ok = 1;

cleanup:
    EVP_PKEY_free(recipient_private);
    EVP_PKEY_free(recipient_public);
    EVP_PKEY_free(wrong_private);
    EVP_PKEY_free(wrong_public);
    EVP_PKEY_free(signing_key);
    harpy_pqc_buffer_free(public_der, public_der_len);
    harpy_pqc_buffer_free(wrong_der, wrong_der_len);
    harpy_pqc_buffer_free(ciphertext, ciphertext_len);
    harpy_pqc_buffer_free(sender_secret, sender_secret_len);
    harpy_pqc_buffer_free(recipient_secret, recipient_secret_len);
    harpy_pqc_buffer_free(wrong_secret, wrong_secret_len);
    harpy_pqc_buffer_free(tampered_ciphertext, ciphertext_len);
    harpy_pqc_buffer_free(tampered_secret, tampered_secret_len);
    harpy_pqc_buffer_free(dummy_ciphertext, dummy_ciphertext_len);
    harpy_pqc_buffer_free(dummy_secret, dummy_secret_len);
    harpy_pqc_buffer_free(malformed_secret, malformed_secret_len);
    return ok;
}

static int test_signature(harpy_pqc_algorithm algorithm)
{
    EVP_PKEY *private_key = NULL;
    EVP_PKEY *public_key = NULL;
    EVP_PKEY *wrong_private_key = NULL;
    EVP_PKEY *wrong_public_key = NULL;
    EVP_PKEY *kem_key = NULL;
    unsigned char *public_der = NULL;
    size_t public_der_len = 0;
    unsigned char *wrong_der = NULL;
    size_t wrong_der_len = 0;
    unsigned char *signature = NULL;
    size_t signature_len = 0;
    unsigned char *overlong_signature = NULL;
    size_t overlong_signature_len = 0;
    unsigned char *tampered_signature = NULL;
    size_t tampered_signature_len = 0;
    unsigned char *empty_signature = NULL;
    size_t empty_signature_len = 0;
    unsigned char *invalid_signature = NULL;
    size_t invalid_signature_len = 0;
    unsigned char *kem_ciphertext = NULL;
    size_t kem_ciphertext_len = 0;
    unsigned char *kem_secret = NULL;
    size_t kem_secret_len = 0;
    harpy_pqc_result status;
    int ok = 0;
    const char *name = harpy_pqc_algorithm_name(algorithm);

    if (!check_result("signature key generation",
                      harpy_pqc_keygen(algorithm, &private_key), HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("signature public-key export",
                      harpy_pqc_public_key_export(private_key,
                                                  &public_der, &public_der_len),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("signature public-key import",
                      harpy_pqc_public_key_import(algorithm, public_der,
                                                  public_der_len, &public_key),
                      HARPY_PQC_OK))
        goto cleanup;
    {
        EVP_PKEY *mismatched_key = NULL;
        harpy_pqc_algorithm other_algorithm =
            algorithm + 1 < HARPY_PQC_ALGORITHM_COUNT
                ? (harpy_pqc_algorithm)(algorithm + 1)
                : HARPY_PQC_ML_DSA_44;
        status = harpy_pqc_public_key_import(other_algorithm, public_der,
                                             public_der_len, &mismatched_key);
        if (!check_true("public-key importer rejects an algorithm identifier mismatch",
                        status == HARPY_PQC_INVALID_KEY && mismatched_key == NULL)) {
            EVP_PKEY_free(mismatched_key);
            goto cleanup;
        }
        EVP_PKEY_free(mismatched_key);
    }
    if (!check_result("signature creation",
                      harpy_pqc_sign(private_key, test_message,
                                     sizeof(test_message) - 1,
                                     test_context, sizeof(test_context),
                                     &signature, &signature_len),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_true("signature output is non-empty", signature_len > 0))
        goto cleanup;
    if (!check_result("signature verification",
                      harpy_pqc_verify(public_key, test_message,
                                       sizeof(test_message) - 1,
                                       test_context, sizeof(test_context),
                                       signature, signature_len),
                      HARPY_PQC_OK))
        goto cleanup;

    if (!check_result("truncated signature is rejected by the fixed-length guard",
                      harpy_pqc_verify(public_key, test_message,
                                       sizeof(test_message) - 1,
                                       test_context, sizeof(test_context),
                                       signature, signature_len - 1),
                      HARPY_PQC_VERIFY_FAILED))
        goto cleanup;
    overlong_signature_len = signature_len + 1;
    overlong_signature = OPENSSL_malloc(overlong_signature_len);
    if (!check_true("allocate overlong signature test buffer",
                    overlong_signature != NULL))
        goto cleanup;
    memcpy(overlong_signature, signature, signature_len);
    overlong_signature[signature_len] = 0x00;
    if (!check_result("overlong signature is rejected by the fixed-length guard",
                      harpy_pqc_verify(public_key, test_message,
                                       sizeof(test_message) - 1,
                                       test_context, sizeof(test_context),
                                       overlong_signature, overlong_signature_len),
                      HARPY_PQC_VERIFY_FAILED))
        goto cleanup;

    if (!check_result("wrong signer key generation",
                      harpy_pqc_keygen(algorithm, &wrong_private_key),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("wrong signer public-key export",
                      harpy_pqc_public_key_export(wrong_private_key,
                                                  &wrong_der, &wrong_der_len),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("wrong signer public-key import",
                      harpy_pqc_public_key_import(algorithm, wrong_der,
                                                  wrong_der_len, &wrong_public_key),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("wrong public key is rejected",
                      harpy_pqc_verify(wrong_public_key, test_message,
                                       sizeof(test_message) - 1,
                                       test_context, sizeof(test_context),
                                       signature, signature_len),
                      HARPY_PQC_VERIFY_FAILED))
        goto cleanup;

    if (!check_result("modified message is rejected",
                      harpy_pqc_verify(public_key, test_message,
                                       sizeof(test_message) - 2,
                                       test_context, sizeof(test_context),
                                       signature, signature_len),
                      HARPY_PQC_VERIFY_FAILED))
        goto cleanup;
    if (!check_result("wrong context is rejected",
                      harpy_pqc_verify(public_key, test_message,
                                       sizeof(test_message) - 1,
                                       (const unsigned char *)"OTHER", 5,
                                       signature, signature_len),
                      HARPY_PQC_VERIFY_FAILED))
        goto cleanup;

    tampered_signature = OPENSSL_memdup(signature, signature_len);
    if (!check_true("allocate tampered signature", tampered_signature != NULL))
        goto cleanup;
    tampered_signature_len = signature_len;
    tampered_signature[tampered_signature_len / 2] ^= 0x01;
    if (!check_result("modified signature is rejected",
                      harpy_pqc_verify(public_key, test_message,
                                       sizeof(test_message) - 1,
                                       test_context, sizeof(test_context),
                                       tampered_signature, tampered_signature_len),
                      HARPY_PQC_VERIFY_FAILED))
        goto cleanup;

    if (!check_result("empty message signature",
                      harpy_pqc_sign(private_key, NULL, 0, NULL, 0,
                                     &empty_signature, &empty_signature_len),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("empty message verification",
                      harpy_pqc_verify(public_key, NULL, 0, NULL, 0,
                                       empty_signature, empty_signature_len),
                      HARPY_PQC_OK))
        goto cleanup;

    if (!check_result("KEM key generation for signature type rejection",
                      harpy_pqc_keygen(HARPY_PQC_ML_KEM_768, &kem_key),
                      HARPY_PQC_OK))
        goto cleanup;
    if (!check_result("signature API rejects KEM private keys",
                      harpy_pqc_sign(kem_key, test_message, sizeof(test_message) - 1,
                                     NULL, 0, &kem_ciphertext, &kem_ciphertext_len),
                      HARPY_PQC_INVALID_KEY))
        goto cleanup;

    status = harpy_pqc_sign(private_key, test_message,
                            sizeof(test_message) - 1,
                            test_context, 256, &invalid_signature,
                            &invalid_signature_len);
    if (!check_result("signature context above FIPS 204 limit is rejected",
                      status, HARPY_PQC_INVALID_ARGUMENT))
        goto cleanup;

    printf("[PASS] %s adapter signing, verification, context and negative cases\n",
           name);
    ok = 1;

cleanup:
    EVP_PKEY_free(private_key);
    EVP_PKEY_free(public_key);
    EVP_PKEY_free(wrong_private_key);
    EVP_PKEY_free(wrong_public_key);
    EVP_PKEY_free(kem_key);
    harpy_pqc_buffer_free(public_der, public_der_len);
    harpy_pqc_buffer_free(wrong_der, wrong_der_len);
    harpy_pqc_buffer_free(signature, signature_len);
    harpy_pqc_buffer_free(overlong_signature, overlong_signature_len);
    harpy_pqc_buffer_free(tampered_signature, tampered_signature_len);
    harpy_pqc_buffer_free(empty_signature, empty_signature_len);
    harpy_pqc_buffer_free(invalid_signature, invalid_signature_len);
    harpy_pqc_buffer_free(kem_ciphertext, kem_ciphertext_len);
    harpy_pqc_buffer_free(kem_secret, kem_secret_len);
    return ok;
}

int main(void)
{
    static const harpy_pqc_algorithm kem_algorithms[] = {
        HARPY_PQC_ML_KEM_512, HARPY_PQC_ML_KEM_768, HARPY_PQC_ML_KEM_1024
    };
    static const harpy_pqc_algorithm signature_algorithms[] = {
        HARPY_PQC_ML_DSA_44, HARPY_PQC_ML_DSA_65, HARPY_PQC_ML_DSA_87,
        HARPY_PQC_SLH_DSA_SHA2_128S, HARPY_PQC_SLH_DSA_SHA2_192S,
        HARPY_PQC_SLH_DSA_SHA2_256S, HARPY_PQC_SLH_DSA_SHA2_128F,
        HARPY_PQC_SLH_DSA_SHA2_192F, HARPY_PQC_SLH_DSA_SHA2_256F,
        HARPY_PQC_SLH_DSA_SHAKE_128S, HARPY_PQC_SLH_DSA_SHAKE_192S,
        HARPY_PQC_SLH_DSA_SHAKE_256S, HARPY_PQC_SLH_DSA_SHAKE_128F,
        HARPY_PQC_SLH_DSA_SHAKE_192F, HARPY_PQC_SLH_DSA_SHAKE_256F
    };
    size_t i;

    if (!check_result("provider capability",
                      harpy_pqc_provider_check(), HARPY_PQC_OK))
        return 1;
    if (!check_true("unknown algorithm name is rejected",
                    harpy_pqc_algorithm_name((harpy_pqc_algorithm)99) == NULL))
        return 1;
    if (!check_result("null keygen output is rejected",
                      harpy_pqc_keygen(HARPY_PQC_ML_KEM_768, NULL),
                      HARPY_PQC_INVALID_ARGUMENT))
        return 1;
    {
        int sentinel = 0;
        EVP_PKEY *invalid_key = (EVP_PKEY *)(void *)&sentinel;
        unsigned char reset_byte = 0;
        unsigned char *reset_der = &reset_byte;
        size_t reset_der_len = 99;
        unsigned char oversized_der[8193] = {0};
        if (!check_result("unknown keygen algorithm is rejected",
                          harpy_pqc_keygen((harpy_pqc_algorithm)99, &invalid_key),
                          HARPY_PQC_INVALID_ARGUMENT) ||
            !check_true("keygen output is reset on invalid algorithm",
                        invalid_key == NULL))
            return 1;
        if (!check_result("null public-key export is rejected",
                          harpy_pqc_public_key_export(NULL, &reset_der,
                                                      &reset_der_len),
                          HARPY_PQC_INVALID_ARGUMENT) ||
            !check_true("public-key export outputs are reset on error",
                        reset_der == NULL && reset_der_len == 0))
            return 1;
        if (!check_result("oversized DER input is rejected",
                          harpy_pqc_public_key_import(
                              HARPY_PQC_ML_DSA_65, oversized_der,
                              sizeof(oversized_der), &invalid_key),
                          HARPY_PQC_INVALID_ARGUMENT) ||
            !check_true("DER import output is reset on invalid input",
                        invalid_key == NULL))
            return 1;
    }

    for (i = 0; i < sizeof(kem_algorithms) / sizeof(kem_algorithms[0]); ++i) {
        if (!test_kem(kem_algorithms[i]))
            return 1;
    }
    for (i = 0; i < sizeof(signature_algorithms) / sizeof(signature_algorithms[0]); ++i) {
        if (!test_signature(signature_algorithms[i]))
            return 1;
    }

    puts("All HARPY PQC EVP adapter functional tests passed.");
    return 0;
}
