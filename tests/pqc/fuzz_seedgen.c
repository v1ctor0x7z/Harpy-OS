#include "harpy/pqc.h"

#include <stdio.h>
#include <string.h>

static int write_seed(const char *directory, harpy_pqc_algorithm algorithm)
{
    EVP_PKEY *key = NULL;
    unsigned char *der = NULL;
    size_t der_len = 0;
    unsigned char identifier = (unsigned char)algorithm;
    char path[512];
    int written;
    FILE *output = NULL;
    int ok = 0;

    if (harpy_pqc_keygen(algorithm, &key) != HARPY_PQC_OK || key == NULL)
        goto cleanup;
    if (harpy_pqc_public_key_export(key, &der, &der_len) != HARPY_PQC_OK ||
        der == NULL || der_len == 0 || der_len > 8192)
        goto cleanup;

    written = snprintf(path, sizeof(path), "%s/algorithm-%02u.seed",
                       directory, (unsigned int)algorithm);
    if (written < 0 || (size_t)written >= sizeof(path))
        goto cleanup;

    output = fopen(path, "wb");
    if (output == NULL)
        goto cleanup;
    if (fwrite(&identifier, sizeof(identifier), 1, output) != 1 ||
        fwrite(der, 1, der_len, output) != der_len ||
        fflush(output) != 0)
        goto cleanup;
    if (fclose(output) != 0) {
        output = NULL;
        goto cleanup;
    }
    output = NULL;
    ok = 1;

cleanup:
    if (output != NULL)
        (void)fclose(output);
    harpy_pqc_buffer_free(der, der_len);
    EVP_PKEY_free(key);
    return ok;
}

int main(int argc, char **argv)
{
    int algorithm;

    if (argc != 2) {
        fprintf(stderr, "Usage: %s <corpus-directory>\n", argv[0]);
        return 2;
    }

    if (harpy_pqc_provider_check() != HARPY_PQC_OK) {
        fprintf(stderr, "OpenSSL PQC provider capability check failed.\n");
        return 1;
    }

    for (algorithm = 0; algorithm < HARPY_PQC_ALGORITHM_COUNT; ++algorithm) {
        if (!write_seed(argv[1], (harpy_pqc_algorithm)algorithm) ) {
            fprintf(stderr, "Could not generate public-key seed for algorithm %d.\n",
                    algorithm);
            return 1;
        }
    }

    puts("Generated 18 public-only DER seeds for libFuzzer.");
    return 0;
}
