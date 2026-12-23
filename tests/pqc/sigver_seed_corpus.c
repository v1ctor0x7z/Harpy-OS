#include "harpy/pqc.h"

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#include <openssl/crypto.h>

static int write_u16(FILE *output, size_t value)
{
    const unsigned char bytes[2] = {
        (unsigned char)((value >> 8) & 0xffU),
        (unsigned char)(value & 0xffU)
    };
    return fwrite(bytes, 1, sizeof(bytes), output) == sizeof(bytes);
}

static int write_u32(FILE *output, size_t value)
{
    const uint32_t v = (uint32_t)value;
    const unsigned char bytes[4] = {
        (unsigned char)((v >> 24) & UINT32_C(0xff)),
        (unsigned char)((v >> 16) & UINT32_C(0xff)),
        (unsigned char)((v >> 8) & UINT32_C(0xff)),
        (unsigned char)(v & UINT32_C(0xff))
    };
    return fwrite(bytes, 1, sizeof(bytes), output) == sizeof(bytes);
}

static int write_field(FILE *output, const unsigned char *bytes, size_t length)
{
    return length == 0 ||
           (bytes != NULL && fwrite(bytes, 1, length, output) == length);
}

static int write_seed(const char *directory,
                      const char *algorithm_name,
                      const char *kind,
                      uint8_t algorithm_id,
                      const unsigned char *der,
                      size_t der_len,
                      const unsigned char *message,
                      size_t message_len,
                      const unsigned char *context,
                      size_t context_len,
                      const unsigned char *signature,
                      size_t signature_len)
{
    char path[4096];
    FILE *output = NULL;
    int written;
    int failed = 0;

    if (der_len == 0 || der_len > 8192 || message_len > 16384 ||
        context_len > 255 || signature_len > 65536)
        return 0;

    written = snprintf(path, sizeof(path), "%s/%s-%s.seed",
                       directory, algorithm_name, kind);
    if (written < 0 || (size_t)written >= sizeof(path))
        return 0;

    output = fopen(path, "wb");
    if (output == NULL)
        return 0;

    if (fwrite(&algorithm_id, 1, 1, output) != 1 ||
        !write_u16(output, der_len) || !write_field(output, der, der_len) ||
        !write_u16(output, message_len) || !write_field(output, message, message_len) ||
        fputc((int)context_len, output) == EOF ||
        !write_field(output, context, context_len) ||
        !write_u32(output, signature_len) ||
        !write_field(output, signature, signature_len))
        failed = 1;

    if (fclose(output) != 0)
        failed = 1;
    return failed == 0;
}

int main(int argc, char **argv)
{
    static const unsigned char base_message[] =
        "HARPY PQC signature-verification fuzz seed message";
    static const unsigned char base_context[] =
        "HARPY-SIGVER-FUZZ";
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

    for (index = (size_t)HARPY_PQC_ML_DSA_44;
         index < (size_t)HARPY_PQC_ALGORITHM_COUNT; ++index) {
        const harpy_pqc_algorithm algorithm = (harpy_pqc_algorithm)index;
        const harpy_pqc_algorithm wrong_algorithm =
            index + 1U < (size_t)HARPY_PQC_ALGORITHM_COUNT
                ? (harpy_pqc_algorithm)(index + 1U)
                : HARPY_PQC_ML_DSA_44;
        const char *name = harpy_pqc_algorithm_name(algorithm);
        EVP_PKEY *private_key = NULL;
        unsigned char *der = NULL;
        size_t der_len = 0;
        unsigned char *signature = NULL;
        size_t signature_len = 0;
        unsigned char *mutated_message = NULL;
        unsigned char *mutated_context = NULL;
        unsigned char *mutated_signature = NULL;
        unsigned char *overlong_signature = NULL;
        int failed = 0;

        if (name == NULL ||
            harpy_pqc_keygen(algorithm, &private_key) != HARPY_PQC_OK ||
            private_key == NULL ||
            harpy_pqc_public_key_export(private_key, &der, &der_len) != HARPY_PQC_OK ||
            der == NULL || der_len == 0 || der_len > 8192 ||
            harpy_pqc_sign(private_key,
                           base_message, sizeof(base_message) - 1,
                           base_context, sizeof(base_context) - 1,
                           &signature, &signature_len) != HARPY_PQC_OK ||
            signature == NULL || signature_len == 0 || signature_len > 65536) {
            fprintf(stderr, "Could not create signature fuzz seed for algorithm index %zu.\n",
                    index);
            failed = 1;
            goto per_algorithm_cleanup;
        }

        mutated_message = OPENSSL_memdup(base_message, sizeof(base_message) - 1);
        mutated_context = OPENSSL_memdup(base_context, sizeof(base_context) - 1);
        mutated_signature = OPENSSL_memdup(signature, signature_len);
        overlong_signature = OPENSSL_malloc(signature_len + 1U);
        if (mutated_message == NULL || mutated_context == NULL ||
            mutated_signature == NULL || overlong_signature == NULL) {
            failed = 1;
            goto per_algorithm_cleanup;
        }

        mutated_message[0] ^= 0x01U;
        mutated_context[0] ^= 0x01U;
        mutated_signature[signature_len / 2U] ^= 0x01U;
        memcpy(overlong_signature, signature, signature_len);
        overlong_signature[signature_len] = 0x00U;

        if (!write_seed(directory, name, "valid", (uint8_t)index,
                        der, der_len, base_message, sizeof(base_message) - 1,
                        base_context, sizeof(base_context) - 1,
                        signature, signature_len) ||
            !write_seed(directory, name, "message-mutated", (uint8_t)index,
                        der, der_len, mutated_message, sizeof(base_message) - 1,
                        base_context, sizeof(base_context) - 1,
                        signature, signature_len) ||
            !write_seed(directory, name, "context-mutated", (uint8_t)index,
                        der, der_len, base_message, sizeof(base_message) - 1,
                        mutated_context, sizeof(base_context) - 1,
                        signature, signature_len) ||
            !write_seed(directory, name, "signature-mutated", (uint8_t)index,
                        der, der_len, base_message, sizeof(base_message) - 1,
                        base_context, sizeof(base_context) - 1,
                        mutated_signature, signature_len) ||
            !write_seed(directory, name, "wrong-key-type", (uint8_t)wrong_algorithm,
                        der, der_len, base_message, sizeof(base_message) - 1,
                        base_context, sizeof(base_context) - 1,
                        signature, signature_len) ||
            !write_seed(directory, name, "signature-truncated", (uint8_t)index,
                        der, der_len, base_message, sizeof(base_message) - 1,
                        base_context, sizeof(base_context) - 1,
                        signature, signature_len - 1U) ||
            !write_seed(directory, name, "signature-overlong", (uint8_t)index,
                        der, der_len, base_message, sizeof(base_message) - 1,
                        base_context, sizeof(base_context) - 1,
                        overlong_signature, signature_len + 1U))
            failed = 1;

per_algorithm_cleanup:
        EVP_PKEY_free(private_key);
        harpy_pqc_buffer_free(der, der_len);
        harpy_pqc_buffer_free(signature, signature_len);
        OPENSSL_clear_free(mutated_message, sizeof(base_message) - 1);
        OPENSSL_clear_free(mutated_context, sizeof(base_context) - 1);
        OPENSSL_clear_free(mutated_signature, signature_len);
        OPENSSL_clear_free(overlong_signature, signature_len + 1U);

        if (failed) {
            fprintf(stderr, "Could not write signature fuzz corpus for %s.\n",
                    name != NULL ? name : "(unknown)");
            goto cleanup;
        }
    }

    puts("Generated 105 signature-verification seeds for all 15 signature algorithms.");
    exit_status = EXIT_SUCCESS;

cleanup:
    return exit_status;
}
