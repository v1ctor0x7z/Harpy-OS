#define _POSIX_C_SOURCE 200809L

#include "harpy/pqc.h"

#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#include <openssl/crypto.h>
#include <openssl/opensslv.h>

static const unsigned char bench_message[] =
    "HARPY PQC benchmark payload for operation and parameter-set comparison";
static const unsigned char bench_context[] =
    "HARPY-PQC-BENCH-v1";

static uint64_t monotonic_ns(void)
{
    struct timespec ts;

    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) {
        perror("clock_gettime");
        exit(EXIT_FAILURE);
    }

    return (uint64_t)ts.tv_sec * UINT64_C(1000000000) +
           (uint64_t)ts.tv_nsec;
}

static unsigned int bench_iterations(void)
{
    const char *value = getenv("HARPY_PQC_BENCH_ITERATIONS");
    char *end = NULL;
    unsigned long parsed;

    if (value == NULL || *value == '\0')
        return 3;

    errno = 0;
    parsed = strtoul(value, &end, 10);
    if (errno != 0 || end == value || *end != '\0' ||
        parsed == 0 || parsed > 20) {
        fprintf(stderr,
                "HARPY_PQC_BENCH_ITERATIONS must be an integer from 1 to 20.\n");
        exit(EXIT_FAILURE);
    }
    return (unsigned int)parsed;
}

static int benchmark_keygen(harpy_pqc_algorithm algorithm,
                            unsigned int iterations,
                            double *average_us)
{
    uint64_t total = 0;
    unsigned int i;

    for (i = 0; i < iterations; ++i) {
        EVP_PKEY *key = NULL;
        uint64_t start = monotonic_ns();
        harpy_pqc_result result = harpy_pqc_keygen(algorithm, &key);
        uint64_t end = monotonic_ns();

        if (result != HARPY_PQC_OK || key == NULL) {
            EVP_PKEY_free(key);
            return 0;
        }
        total += end - start;
        EVP_PKEY_free(key);
    }

    *average_us = (double)total / (double)iterations / 1000.0;
    return 1;
}

static int benchmark_kem(harpy_pqc_algorithm algorithm,
                         unsigned int iterations,
                         double *keygen_us,
                         double *encaps_us,
                         double *decaps_us,
                         size_t *public_der_bytes,
                         size_t *ciphertext_bytes,
                         size_t *shared_secret_bytes)
{
    EVP_PKEY *recipient_private = NULL;
    EVP_PKEY *recipient_public = NULL;
    unsigned char *public_der = NULL;
    size_t public_der_len = 0;
    uint64_t encap_total = 0;
    uint64_t decap_total = 0;
    unsigned int i;
    int success = 0;

    if (!benchmark_keygen(algorithm, iterations, keygen_us))
        goto cleanup;
    if (harpy_pqc_keygen(algorithm, &recipient_private) != HARPY_PQC_OK)
        goto cleanup;
    if (harpy_pqc_public_key_export(recipient_private,
                                    &public_der, &public_der_len) != HARPY_PQC_OK)
        goto cleanup;
    *public_der_bytes = public_der_len;
    if (harpy_pqc_public_key_import(algorithm, public_der, public_der_len,
                                    &recipient_public) != HARPY_PQC_OK)
        goto cleanup;

    for (i = 0; i < iterations; ++i) {
        unsigned char *ciphertext = NULL;
        size_t ciphertext_len = 0;
        unsigned char *sender_secret = NULL;
        size_t sender_secret_len = 0;
        unsigned char *recipient_secret = NULL;
        size_t recipient_secret_len = 0;
        uint64_t start;
        uint64_t end;

        start = monotonic_ns();
        if (harpy_pqc_encapsulate(recipient_public, &ciphertext, &ciphertext_len,
                                  &sender_secret, &sender_secret_len) != HARPY_PQC_OK) {
            harpy_pqc_buffer_free(ciphertext, ciphertext_len);
            harpy_pqc_buffer_free(sender_secret, sender_secret_len);
            goto cleanup;
        }
        end = monotonic_ns();
        encap_total += end - start;

        start = monotonic_ns();
        if (harpy_pqc_decapsulate(recipient_private, ciphertext, ciphertext_len,
                                  &recipient_secret, &recipient_secret_len) != HARPY_PQC_OK) {
            harpy_pqc_buffer_free(ciphertext, ciphertext_len);
            harpy_pqc_buffer_free(sender_secret, sender_secret_len);
            harpy_pqc_buffer_free(recipient_secret, recipient_secret_len);
            goto cleanup;
        }
        end = monotonic_ns();
        decap_total += end - start;

        if (ciphertext_len == 0 || sender_secret_len == 0 ||
            recipient_secret_len != sender_secret_len ||
            CRYPTO_memcmp(sender_secret, recipient_secret, sender_secret_len) != 0) {
            harpy_pqc_buffer_free(ciphertext, ciphertext_len);
            harpy_pqc_buffer_free(sender_secret, sender_secret_len);
            harpy_pqc_buffer_free(recipient_secret, recipient_secret_len);
            goto cleanup;
        }

        *ciphertext_bytes = ciphertext_len;
        *shared_secret_bytes = sender_secret_len;
        harpy_pqc_buffer_free(ciphertext, ciphertext_len);
        harpy_pqc_buffer_free(sender_secret, sender_secret_len);
        harpy_pqc_buffer_free(recipient_secret, recipient_secret_len);
    }

    *encaps_us = (double)encap_total / (double)iterations / 1000.0;
    *decaps_us = (double)decap_total / (double)iterations / 1000.0;
    success = 1;

cleanup:
    EVP_PKEY_free(recipient_private);
    EVP_PKEY_free(recipient_public);
    harpy_pqc_buffer_free(public_der, public_der_len);
    return success;
}

static int benchmark_signature(harpy_pqc_algorithm algorithm,
                               unsigned int iterations,
                               double *keygen_us,
                               double *sign_us,
                               double *verify_us,
                               size_t *public_der_bytes,
                               size_t *signature_bytes)
{
    EVP_PKEY *private_key = NULL;
    EVP_PKEY *public_key = NULL;
    unsigned char *public_der = NULL;
    size_t public_der_len = 0;
    unsigned char *signature = NULL;
    size_t signature_len = 0;
    uint64_t sign_total = 0;
    uint64_t verify_total = 0;
    unsigned int i;
    int success = 0;

    if (!benchmark_keygen(algorithm, iterations, keygen_us))
        goto cleanup;
    if (harpy_pqc_keygen(algorithm, &private_key) != HARPY_PQC_OK)
        goto cleanup;
    if (harpy_pqc_public_key_export(private_key,
                                    &public_der, &public_der_len) != HARPY_PQC_OK)
        goto cleanup;
    *public_der_bytes = public_der_len;
    if (harpy_pqc_public_key_import(algorithm, public_der, public_der_len,
                                    &public_key) != HARPY_PQC_OK)
        goto cleanup;

    for (i = 0; i < iterations; ++i) {
        unsigned char *current_signature = NULL;
        size_t current_signature_len = 0;
        uint64_t start = monotonic_ns();
        harpy_pqc_result result = harpy_pqc_sign(
            private_key, bench_message, sizeof(bench_message) - 1,
            bench_context, sizeof(bench_context) - 1,
            &current_signature, &current_signature_len);
        uint64_t end = monotonic_ns();

        if (result != HARPY_PQC_OK || current_signature == NULL ||
            current_signature_len == 0) {
            harpy_pqc_buffer_free(current_signature, current_signature_len);
            goto cleanup;
        }
        sign_total += end - start;
        harpy_pqc_buffer_free(signature, signature_len);
        signature = current_signature;
        signature_len = current_signature_len;
    }

    for (i = 0; i < iterations; ++i) {
        uint64_t start = monotonic_ns();
        harpy_pqc_result result = harpy_pqc_verify(
            public_key, bench_message, sizeof(bench_message) - 1,
            bench_context, sizeof(bench_context) - 1,
            signature, signature_len);
        uint64_t end = monotonic_ns();

        if (result != HARPY_PQC_OK)
            goto cleanup;
        verify_total += end - start;
    }

    *sign_us = (double)sign_total / (double)iterations / 1000.0;
    *verify_us = (double)verify_total / (double)iterations / 1000.0;
    *signature_bytes = signature_len;
    success = 1;

cleanup:
    EVP_PKEY_free(private_key);
    EVP_PKEY_free(public_key);
    harpy_pqc_buffer_free(public_der, public_der_len);
    harpy_pqc_buffer_free(signature, signature_len);
    return success;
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
    const unsigned int iterations = bench_iterations();
    size_t i;

    if (harpy_pqc_provider_check() != HARPY_PQC_OK) {
        fprintf(stderr, "PQC provider capability check failed.\n");
        return EXIT_FAILURE;
    }

    fprintf(stderr, "# HARPY PQC benchmark; OpenSSL=%s; iterations=%u\n",
            OpenSSL_version(OPENSSL_VERSION), iterations);
    puts("algorithm,public_spki_der_bytes,signature_bytes,ciphertext_bytes,shared_secret_bytes,keygen_us_avg,encaps_us_avg,decaps_us_avg,sign_us_avg,verify_us_avg");

    for (i = 0; i < sizeof(kem_algorithms) / sizeof(kem_algorithms[0]); ++i) {
        const harpy_pqc_algorithm algorithm = kem_algorithms[i];
        const char *name = harpy_pqc_algorithm_name(algorithm);
        double keygen_us = 0.0;
        double encaps_us = 0.0;
        double decaps_us = 0.0;
        size_t public_der_bytes = 0;
        size_t ciphertext_bytes = 0;
        size_t shared_secret_bytes = 0;

        if (!benchmark_kem(algorithm, iterations, &keygen_us,
                           &encaps_us, &decaps_us, &public_der_bytes,
                           &ciphertext_bytes, &shared_secret_bytes)) {
            fprintf(stderr, "Benchmark failed for %s.\n", name);
            return EXIT_FAILURE;
        }
        printf("%s,%zu,0,%zu,%zu,%.3f,%.3f,%.3f,0,0\n",
               name, public_der_bytes, ciphertext_bytes, shared_secret_bytes,
               keygen_us, encaps_us, decaps_us);
    }

    for (i = 0; i < sizeof(signature_algorithms) / sizeof(signature_algorithms[0]); ++i) {
        const harpy_pqc_algorithm algorithm = signature_algorithms[i];
        const char *name = harpy_pqc_algorithm_name(algorithm);
        double keygen_us = 0.0;
        double sign_us = 0.0;
        double verify_us = 0.0;
        size_t public_der_bytes = 0;
        size_t signature_bytes = 0;

        if (!benchmark_signature(algorithm, iterations, &keygen_us,
                                 &sign_us, &verify_us, &public_der_bytes,
                                 &signature_bytes)) {
            fprintf(stderr, "Benchmark failed for %s.\n", name);
            return EXIT_FAILURE;
        }
        printf("%s,%zu,%zu,0,0,%.3f,0,0,%.3f,%.3f\n",
               name, public_der_bytes, signature_bytes,
               keygen_us, sign_us, verify_us);
    }

    return EXIT_SUCCESS;
}
