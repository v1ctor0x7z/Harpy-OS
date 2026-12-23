#include "harpy/pqc.h"

#include <stddef.h>
#include <stdint.h>

#include <openssl/crypto.h>

int LLVMFuzzerInitialize(int *argc, char ***argv)
{
    (void)argc;
    (void)argv;
    return harpy_pqc_provider_check() == HARPY_PQC_OK ? 0 : -1;
}

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    EVP_PKEY *imported_key = NULL;
    EVP_PKEY *roundtrip_key = NULL;
    unsigned char *exported_der = NULL;
    size_t exported_der_len = 0;
    harpy_pqc_result result;
    harpy_pqc_algorithm algorithm;

    if (data == NULL || size == 0)
        return 0;

    /*
     * Corpus format: one algorithm identifier byte followed by DER
     * SubjectPublicKeyInfo bytes. The first byte is fuzzed too, so invalid
     * algorithm IDs and algorithm/key mismatches are part of the input space.
     */
    algorithm = (harpy_pqc_algorithm)data[0];
    result = harpy_pqc_public_key_import(algorithm, data + 1, size - 1,
                                         &imported_key);

    if (result == HARPY_PQC_OK && imported_key != NULL) {
        if (harpy_pqc_public_key_export(imported_key, &exported_der,
                                        &exported_der_len) == HARPY_PQC_OK &&
            exported_der != NULL && exported_der_len > 0) {
            (void)harpy_pqc_public_key_import(algorithm, exported_der,
                                              exported_der_len, &roundtrip_key);
        }
    }

    EVP_PKEY_free(imported_key);
    EVP_PKEY_free(roundtrip_key);
    harpy_pqc_buffer_free(exported_der, exported_der_len);
    return 0;
}
