#include "harpy/pqc.h"

#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

#include <openssl/crypto.h>

int LLVMFuzzerInitialize(int *argc, char ***argv)
{
    (void)argc;
    (void)argv;

    if (harpy_pqc_provider_check() != HARPY_PQC_OK)
        abort();
    return 0;
}

/*
 * Input format:
 *   byte 0: harpy_pqc_algorithm selector [0, HARPY_PQC_ALGORITHM_COUNT)
 *   bytes 1..N: DER SubjectPublicKeyInfo, N <= 8192
 *
 * Successful imports are checked for exact algorithm identity and public-key
 * export/import round-trip. Invalid or truncated DER is expected input.
 */
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    harpy_pqc_algorithm algorithm;
    const char *algorithm_name;
    EVP_PKEY *key = NULL;
    EVP_PKEY *round_trip_key = NULL;
    unsigned char *exported_der = NULL;
    size_t exported_der_len = 0;
    unsigned char *round_trip_der = NULL;
    size_t round_trip_der_len = 0;
    harpy_pqc_result result;

    if (data == NULL || size == 0 || size > 8193)
        return 0;

    if ((size_t)data[0] >= (size_t)HARPY_PQC_ALGORITHM_COUNT)
        return 0;

    algorithm = (harpy_pqc_algorithm)data[0];
    algorithm_name = harpy_pqc_algorithm_name(algorithm);
    if (algorithm_name == NULL)
        abort();

    result = harpy_pqc_public_key_import(
        algorithm, data + 1, size - 1, &key);

    if (result != HARPY_PQC_OK) {
        if (key != NULL)
            abort();
        return 0;
    }

    if (key == NULL || EVP_PKEY_is_a(key, algorithm_name) != 1)
        abort();

    if (harpy_pqc_public_key_export(
            key, &exported_der, &exported_der_len) != HARPY_PQC_OK ||
        exported_der == NULL || exported_der_len == 0 ||
        exported_der_len > 8192)
        abort();

    if (harpy_pqc_public_key_import(
            algorithm, exported_der, exported_der_len,
            &round_trip_key) != HARPY_PQC_OK ||
        round_trip_key == NULL ||
        EVP_PKEY_is_a(round_trip_key, algorithm_name) != 1 ||
        harpy_pqc_public_key_export(
            round_trip_key, &round_trip_der, &round_trip_der_len) != HARPY_PQC_OK ||
        round_trip_der == NULL ||
        round_trip_der_len != exported_der_len ||
        CRYPTO_memcmp(round_trip_der, exported_der, exported_der_len) != 0)
        abort();

    EVP_PKEY_free(round_trip_key);
    EVP_PKEY_free(key);
    harpy_pqc_buffer_free(round_trip_der, round_trip_der_len);
    harpy_pqc_buffer_free(exported_der, exported_der_len);
    return 0;
}
