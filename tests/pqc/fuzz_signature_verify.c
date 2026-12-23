#include "harpy/pqc.h"

#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>

#include <openssl/crypto.h>

static int read_u16(const uint8_t *data, size_t size,
                    size_t *offset, size_t *value)
{
    if (*offset > size || size - *offset < 2)
        return 0;
    *value = ((size_t)data[*offset] << 8) | (size_t)data[*offset + 1];
    *offset += 2;
    return 1;
}

static int read_u32(const uint8_t *data, size_t size,
                    size_t *offset, size_t *value)
{
    if (*offset > size || size - *offset < 4)
        return 0;
    *value = ((size_t)data[*offset] << 24) |
             ((size_t)data[*offset + 1] << 16) |
             ((size_t)data[*offset + 2] << 8) |
             (size_t)data[*offset + 3];
    *offset += 4;
    return 1;
}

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
 *   u8 algorithm id
 *   u16 DER SPKI length + DER SPKI
 *   u16 message length + message
 *   u8 context length + context
 *   u32 signature length + signature
 *
 * All integer fields are network byte order. The harness only calls the
 * verifier when the complete bounded input structure is present.
 */
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    harpy_pqc_algorithm algorithm;
    const char *algorithm_name;
    size_t offset = 1;
    size_t der_len = 0;
    size_t message_len = 0;
    size_t context_len = 0;
    size_t signature_len = 0;
    const unsigned char *der;
    const unsigned char *message;
    const unsigned char *context;
    const unsigned char *signature;
    EVP_PKEY *public_key = NULL;
    harpy_pqc_result result;

    if (data == NULL || size < 1 || size > 90377)
        return 0;

    if ((size_t)data[0] < (size_t)HARPY_PQC_ML_DSA_44 ||
        (size_t)data[0] >= (size_t)HARPY_PQC_ALGORITHM_COUNT)
        return 0;

    algorithm = (harpy_pqc_algorithm)data[0];
    algorithm_name = harpy_pqc_algorithm_name(algorithm);
    if (algorithm_name == NULL)
        abort();

    if (!read_u16(data, size, &offset, &der_len) ||
        der_len == 0 || der_len > 8192 ||
        offset > size || der_len > size - offset)
        return 0;
    der = data + offset;
    offset += der_len;

    if (!read_u16(data, size, &offset, &message_len) ||
        message_len > 16384 ||
        offset > size || message_len > size - offset)
        return 0;
    message = data + offset;
    offset += message_len;

    if (offset >= size)
        return 0;
    context_len = (size_t)data[offset];
    offset += 1;
    /* The one-byte context length is intrinsically bounded to 0..255. */
    if (offset > size || context_len > size - offset)
        return 0;
    context = data + offset;
    offset += context_len;

    if (!read_u32(data, size, &offset, &signature_len) ||
        signature_len > 65536 ||
        offset > size || signature_len != size - offset)
        return 0;
    signature = data + offset;

    result = harpy_pqc_public_key_import(
        algorithm, der, der_len, &public_key);
    if (result != HARPY_PQC_OK) {
        if (public_key != NULL)
            abort();
        return 0;
    }

    if (public_key == NULL || EVP_PKEY_is_a(public_key, algorithm_name) != 1)
        abort();

    /* Invalid signatures and contexts are normal fuzz inputs. */
    (void)harpy_pqc_verify(public_key, message, message_len,
                           context, context_len, signature, signature_len);

    EVP_PKEY_free(public_key);
    return 0;
}
