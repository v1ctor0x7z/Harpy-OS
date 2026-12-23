#include "harpy/pqc.h"

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>

static int write_seed(const char *directory,
                      const char *algorithm_name,
                      const char *kind,
                      uint8_t algorithm_id,
                      const unsigned char *der,
                      size_t der_prefix_len,
                      const unsigned char *suffix,
                      size_t suffix_len)
{
    char path[4096];
    FILE *output = NULL;
    int written;
    int failed = 0;

    written = snprintf(path, sizeof(path), "%s/%s-%s.seed",
                       directory, algorithm_name, kind);
    if (written < 0 || (size_t)written >= sizeof(path))
        return 0;

    output = fopen(path, "wb");
    if (output == NULL)
        return 0;

    if (fwrite(&algorithm_id, 1, 1, output) != 1)
        failed = 1;
    if (!failed && der_prefix_len > 0 &&
        (der == NULL || fwrite(der, 1, der_prefix_len, output) != der_prefix_len))
        failed = 1;
    if (!failed && suffix_len > 0 &&
        (suffix == NULL || fwrite(suffix, 1, suffix_len, output) != suffix_len))
        failed = 1;
    if (fclose(output) != 0)
        failed = 1;

    return failed == 0;
}

int main(int argc, char **argv)
{
    static const unsigned char malformed_der[] = { 0x30, 0x00 };
    static const unsigned char trailing_byte[] = { 0x00 };
    const char *directory;
    unsigned char *public_der[HARPY_PQC_ALGORITHM_COUNT] = { NULL };
    size_t public_der_len[HARPY_PQC_ALGORITHM_COUNT] = { 0 };
    size_t index;
    int exit_status = EXIT_FAILURE;

    if (argc != 2) {
        fprintf(stderr, "Usage: %s <seed-corpus-directory>\n", argv[0]);
        return EXIT_FAILURE;
    }
    directory = argv[1];

    if (harpy_pqc_provider_check() != HARPY_PQC_OK) {
        fprintf(stderr, "Required OpenSSL PQC provider algorithms are unavailable.\n");
        return EXIT_FAILURE;
    }

    for (index = 0; index < (size_t)HARPY_PQC_ALGORITHM_COUNT; ++index) {
        const harpy_pqc_algorithm algorithm = (harpy_pqc_algorithm)index;
        const char *name = harpy_pqc_algorithm_name(algorithm);
        EVP_PKEY *key = NULL;

        if (name == NULL ||
            harpy_pqc_keygen(algorithm, &key) != HARPY_PQC_OK ||
            key == NULL ||
            harpy_pqc_public_key_export(
                key, &public_der[index], &public_der_len[index]) != HARPY_PQC_OK ||
            public_der[index] == NULL ||
            public_der_len[index] == 0 ||
            public_der_len[index] > 8192) {
            fprintf(stderr, "Could not create a DER seed for algorithm index %zu.\n",
                    index);
            EVP_PKEY_free(key);
            goto cleanup;
        }

        EVP_PKEY_free(key);
    }

    for (index = 0; index < (size_t)HARPY_PQC_ALGORITHM_COUNT; ++index) {
        const harpy_pqc_algorithm algorithm = (harpy_pqc_algorithm)index;
        const char *name = harpy_pqc_algorithm_name(algorithm);
        const size_t next_index =
            (index + 1U) % (size_t)HARPY_PQC_ALGORITHM_COUNT;
        const uint8_t algorithm_id = (uint8_t)index;
        const size_t truncated_len = public_der_len[index] / 2U;
        int failed = 0;

        if (!write_seed(directory, name, "valid", algorithm_id,
                        public_der[index], public_der_len[index], NULL, 0) ||
            !write_seed(directory, name, "empty", algorithm_id,
                        NULL, 0, NULL, 0) ||
            !write_seed(directory, name, "truncated", algorithm_id,
                        public_der[index], truncated_len, NULL, 0) ||
            !write_seed(directory, name, "malformed", algorithm_id,
                        malformed_der, sizeof(malformed_der), NULL, 0) ||
            !write_seed(directory, name, "trailing", algorithm_id,
                        public_der[index], public_der_len[index],
                        trailing_byte, sizeof(trailing_byte)) ||
            !write_seed(directory, name, "wrong-key-type", algorithm_id,
                        public_der[next_index], public_der_len[next_index], NULL, 0))
            failed = 1;

        if (failed) {
            fprintf(stderr, "Could not write fuzz corpus for %s.\n",
                    name != NULL ? name : "(unknown)");
            goto cleanup;
        }
    }

    puts("Generated 108 DER seeds: valid, empty, truncated, malformed, trailing-data, and wrong-key-type cases for all 18 algorithms.");
    exit_status = EXIT_SUCCESS;

cleanup:
    for (index = 0; index < (size_t)HARPY_PQC_ALGORITHM_COUNT; ++index)
        harpy_pqc_buffer_free(public_der[index], public_der_len[index]);

    return exit_status;
}
