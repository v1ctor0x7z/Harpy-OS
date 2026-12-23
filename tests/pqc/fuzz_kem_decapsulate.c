#include "harpy/pqc.h"

#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

#include <openssl/crypto.h>

static const harpy_pqc_algorithm kem_algorithms[] = {
    HARPY_PQC_ML_KEM_512,
    HARPY_PQC_ML_KEM_768,
    HARPY_PQC_ML_KEM_1024
};

static EVP_PKEY *test_private_keys[3] = { NULL, NULL, NULL };

static void release_test_keys(void)
{
    size_t i;

    for (i = 0; i < sizeof(test_private_keys) / sizeof(test_private_keys[0]); ++i) {
        EVP_PKEY_free(test_private_keys[i]);
        test_private_keys[i] = NULL;
    }
}

static int read_u16(const uint8_t *data, size_t size,
                    size_t *offset, size_t *value)
{
    if (*offset > size || size - *offset < 2)
        return 0;
    *value = ((size_t)data[*offset] << 8) | (size_t)data[*offset + 1];
    *offset += 2;
    return 1;
}

int LLVMFuzzerInitialize(int *argc, char ***argv)
{
    size_t i;

    (void)argc;
    (void)argv;

    if (harpy_pqc_provider_check() != HARPY_PQC_OK)
        abort();
    if (atexit(release_test_keys) != 0)
        abort();

    for (i = 0; i < sizeof(kem_algorithms) / sizeof(kem_algorithms[0]); ++i) {
        if (harpy_pqc_keygen(kem_algorithms[i], &test_private_keys[i]) != HARPY_PQC_OK ||
            test_private_keys[i] == NULL)
            abort();
    }
    return 0;
}

/*
 * Input format:
 *   u8 ML-KEM selector (0 = 512, 1 = 768, 2 = 1024)
 *   u16 ciphertext length
 *   ciphertext bytes
 *
 * A same-length mutated FIPS 203 ciphertext may correctly decapsulate through
 * implicit rejection and return an unrelated 32-byte secret. That is not a
 * verification failure. The target checks memory safety, output ownership,
 * return-value invariants and length handling only.
 */
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    size_t offset = 1;
    size_t ciphertext_len = 0;
    const unsigned char *ciphertext;
    unsigned int algorithm_index;
    unsigned char *shared_secret = NULL;
    size_t shared_secret_len = 0;
    harpy_pqc_result result;

    if (data == NULL || size < 3 || size > 2051)
        return 0;

    algorithm_index = (unsigned int)data[0];
    if (algorithm_index >=
        (unsigned int)(sizeof(kem_algorithms) / sizeof(kem_algorithms[0])))
        return 0;

    if (!read_u16(data, size, &offset, &ciphertext_len) ||
        ciphertext_len > 2048 ||
        offset > size || ciphertext_len != size - offset)
        return 0;

    ciphertext = data + offset;
    result = harpy_pqc_decapsulate(
        test_private_keys[algorithm_index],
        ciphertext,
        ciphertext_len,
        &shared_secret,
        &shared_secret_len);

    if (result == HARPY_PQC_OK) {
        if (shared_secret == NULL || shared_secret_len != 32)
            abort();
    } else {
        if (shared_secret != NULL || shared_secret_len != 0)
            abort();
    }

    harpy_pqc_buffer_free(shared_secret, shared_secret_len);
    return 0;
}
