#include "harpy/pqc.h"

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#include <openssl/crypto.h>

static const harpy_pqc_algorithm kem_algorithms[] = {
    HARPY_PQC_ML_KEM_512,
    HARPY_PQC_ML_KEM_768,
    HARPY_PQC_ML_KEM_1024
};

static int write_seed(const char *directory,
                      const char *algorithm_name,
                      const char *kind,
                      uint8_t algorithm_id,
                      const unsigned char *ciphertext,
                      size_t ciphertext_len)
{
    char path[4096];
    FILE *output = NULL;
    const unsigned char length_bytes[2] = {
        (unsigned char)((ciphertext_len >> 8) & 0xffU),
        (unsigned char)(ciphertext_len & 0xffU)
    };
    int written;
    int failed = 0;

    if (ciphertext_len > 2048 ||
        (ciphertext_len > 0 && ciphertext == NULL))
        return 0;

    written = snprintf(path, sizeof(path), "%s/%s-%s.seed",
                       directory, algorithm_name, kind);
    if (written < 0 || (size_t)written >= sizeof(path))
        return 0;

    output = fopen(path, "wb");
    if (output == NULL)
        return 0;

    if (fwrite(&algorithm_id, 1, 1, output) != 1 ||
        fwrite(length_bytes, 1, sizeof(length_bytes), output) != sizeof(length_bytes) ||
        (ciphertext_len > 0 &&
         fwrite(ciphertext, 1, ciphertext_len, output) != ciphertext_len))
        failed = 1;

    if (fclose(output) != 0)
        failed = 1;
    return failed == 0;
}

int main(int argc, char **argv)
{
    const char *directory;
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

    for (index = 0; index < sizeof(kem_algorithms) / sizeof(kem_algorithms[0]); ++index) {
        const harpy_pqc_algorithm algorithm = kem_algorithms[index];
        const harpy_pqc_algorithm wrong_algorithm =
            kem_algorithms[(index + 1U) %
                           (sizeof(kem_algorithms) / sizeof(kem_algorithms[0]))];
        const char *name = harpy_pqc_algorithm_name(algorithm);
        EVP_PKEY *recipient_private = NULL;
        unsigned char *ciphertext = NULL;
        size_t ciphertext_len = 0;
        unsigned char *shared_secret = NULL;
        size_t shared_secret_len = 0;
        unsigned char *mutated_ciphertext = NULL;
        unsigned char *overlong_ciphertext = NULL;
        int failed = 0;

        if (name == NULL ||
            harpy_pqc_keygen(algorithm, &recipient_private) != HARPY_PQC_OK ||
            recipient_private == NULL ||
            harpy_pqc_encapsulate(recipient_private,
                                  &ciphertext, &ciphertext_len,
                                  &shared_secret, &shared_secret_len) != HARPY_PQC_OK ||
            ciphertext == NULL || ciphertext_len == 0 || ciphertext_len > 1568 ||
            shared_secret == NULL || shared_secret_len != 32) {
            fprintf(stderr, "Could not create ML-KEM seed for algorithm index %zu.\n",
                    index);
            failed = 1;
            goto per_algorithm_cleanup;
        }

        mutated_ciphertext = OPENSSL_memdup(ciphertext, ciphertext_len);
        overlong_ciphertext = OPENSSL_malloc(ciphertext_len + 1U);
        if (mutated_ciphertext == NULL || overlong_ciphertext == NULL) {
            failed = 1;
            goto per_algorithm_cleanup;
        }

        mutated_ciphertext[0] ^= 0x01U;
        memcpy(overlong_ciphertext, ciphertext, ciphertext_len);
        overlong_ciphertext[ciphertext_len] = 0x00U;

        if (!write_seed(directory, name, "valid", (uint8_t)index,
                        ciphertext, ciphertext_len) ||
            !write_seed(directory, name, "mutated", (uint8_t)index,
                        mutated_ciphertext, ciphertext_len) ||
            !write_seed(directory, name, "truncated", (uint8_t)index,
                        ciphertext, ciphertext_len - 1U) ||
            !write_seed(directory, name, "overlong", (uint8_t)index,
                        overlong_ciphertext, ciphertext_len + 1U) ||
            !write_seed(directory, name, "empty", (uint8_t)index,
                        NULL, 0) ||
            !write_seed(directory, name, "wrong-parameter", (uint8_t)wrong_algorithm,
                        ciphertext, ciphertext_len))
            failed = 1;

per_algorithm_cleanup:
        EVP_PKEY_free(recipient_private);
        harpy_pqc_buffer_free(ciphertext, ciphertext_len);
        harpy_pqc_buffer_free(shared_secret, shared_secret_len);
        OPENSSL_clear_free(mutated_ciphertext, ciphertext_len);
        OPENSSL_clear_free(overlong_ciphertext, ciphertext_len + 1U);

        if (failed) {
            fprintf(stderr, "Could not write ML-KEM corpus for %s.\n",
                    name != NULL ? name : "(unknown)");
            goto cleanup;
        }
    }

    puts("Generated 18 ML-KEM decapsulation seeds across all three parameter sets.");
    exit_status = EXIT_SUCCESS;

cleanup:
    return exit_status;
}
