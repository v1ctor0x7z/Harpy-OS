#include "harpy/pqc.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <openssl/core_names.h>
#include <openssl/crypto.h>
#include <openssl/evp.h>
#include <openssl/params.h>

static harpy_pqc_algorithm parse_algorithm(const char *name)
{
    int i;

    for (i = 0; i < HARPY_PQC_ALGORITHM_COUNT; ++i) {
        harpy_pqc_algorithm algorithm = (harpy_pqc_algorithm)i;
        const char *candidate = harpy_pqc_algorithm_name(algorithm);
        if (candidate != NULL && strcmp(candidate, name) == 0)
            return algorithm;
    }
    return HARPY_PQC_ALGORITHM_COUNT;
}

static int read_bounded_file(const char *path, size_t maximum,
                             unsigned char **out, size_t *out_len)
{
    FILE *input = NULL;
    unsigned char *buffer = NULL;
    long file_size;
    size_t length;
    size_t count = 0;
    int extra;
    int read_error;
    int close_error;

    if (out != NULL)
        *out = NULL;
    if (out_len != NULL)
        *out_len = 0;
    if (path == NULL || out == NULL || out_len == NULL)
        return 0;

    input = fopen(path, "rb");
    if (input == NULL) {
        fprintf(stderr, "Cannot open input file %s: %s\n",
                path, strerror(errno));
        return 0;
    }
    if (fseek(input, 0, SEEK_END) != 0) {
        fclose(input);
        return 0;
    }
    file_size = ftell(input);
    if (file_size < 0 || (unsigned long)file_size > maximum ||
        fseek(input, 0, SEEK_SET) != 0) {
        fclose(input);
        return 0;
    }

    length = (size_t)file_size;
    buffer = OPENSSL_malloc(length == 0 ? 1 : length);
    if (buffer == NULL) {
        fclose(input);
        return 0;
    }

    if (length > 0)
        count = fread(buffer, 1, length, input);
    extra = fgetc(input);
    read_error = ferror(input);
    close_error = fclose(input);
    input = NULL;

    if (read_error || close_error != 0 || count != length || extra != EOF) {
        OPENSSL_clear_free(buffer, length == 0 ? 1 : length);
        return 0;
    }

    *out = buffer;
    *out_len = length;
    return 1;
}

static EVP_PKEY *import_raw_public_key(harpy_pqc_algorithm algorithm,
                                       const unsigned char *public_key,
                                       size_t public_key_len)
{
    EVP_PKEY_CTX *ctx = NULL;
    EVP_PKEY *key = NULL;
    const char *name = harpy_pqc_algorithm_name(algorithm);
    OSSL_PARAM params[2];

    if (name == NULL || public_key == NULL || public_key_len == 0 ||
        public_key_len > 4096)
        return NULL;

    params[0] = OSSL_PARAM_construct_octet_string(
        OSSL_PKEY_PARAM_PUB_KEY, (void *)public_key, public_key_len);
    params[1] = OSSL_PARAM_construct_end();

    ctx = EVP_PKEY_CTX_new_from_name(NULL, name, "provider=default");
    if (ctx == NULL || EVP_PKEY_fromdata_init(ctx) <= 0 ||
        EVP_PKEY_fromdata(ctx, &key, EVP_PKEY_PUBLIC_KEY, params) <= 0 ||
        EVP_PKEY_is_a(key, name) != 1) {
        EVP_PKEY_free(key);
        key = NULL;
    }

    EVP_PKEY_CTX_free(ctx);
    return key;
}

int main(int argc, char **argv)
{
    harpy_pqc_algorithm algorithm;
    EVP_PKEY *public_key = NULL;
    unsigned char *public_key_bytes = NULL;
    size_t public_key_len = 0;
    unsigned char *message = NULL;
    size_t message_len = 0;
    unsigned char *context = NULL;
    size_t context_len = 0;
    unsigned char *signature = NULL;
    size_t signature_len = 0;
    harpy_pqc_result result;
    int expected_valid;
    int exit_status = EXIT_FAILURE;

    if (argc != 7) {
        fprintf(stderr,
                "Usage: %s <algorithm> <public-key> <message> <context> <signature> <accept|reject>\n",
                argv[0]);
        return EXIT_FAILURE;
    }

    algorithm = parse_algorithm(argv[1]);
    if (algorithm == HARPY_PQC_ALGORITHM_COUNT) {
        fprintf(stderr, "Unsupported algorithm: %s\n", argv[1]);
        goto cleanup;
    }
    if (strcmp(argv[6], "accept") == 0)
        expected_valid = 1;
    else if (strcmp(argv[6], "reject") == 0)
        expected_valid = 0;
    else {
        fprintf(stderr, "Expected outcome must be accept or reject.\n");
        goto cleanup;
    }

    if (!read_bounded_file(argv[2], 4096, &public_key_bytes, &public_key_len) ||
        !read_bounded_file(argv[3], 16384, &message, &message_len) ||
        !read_bounded_file(argv[4], 255, &context, &context_len) ||
        !read_bounded_file(argv[5], 65536, &signature, &signature_len)) {
        fprintf(stderr, "Could not read bounded ACVP signature-verification inputs.\n");
        goto cleanup;
    }

    public_key = import_raw_public_key(algorithm, public_key_bytes, public_key_len);
    if (public_key == NULL) {
        fprintf(stderr, "OpenSSL rejected the raw ACVP public key for %s.\n",
                argv[1]);
        goto cleanup;
    }

    result = harpy_pqc_verify(public_key, message, message_len,
                              context, context_len, signature, signature_len);
    if (expected_valid && result == HARPY_PQC_OK) {
        printf("[PASS] %s ACVP sigVer tcId=%s: accepted valid signature\n",
               argv[1], getenv("HARPY_ACVP_TC_ID") ?
               getenv("HARPY_ACVP_TC_ID") : "unknown");
        exit_status = EXIT_SUCCESS;
    } else if (!expected_valid && result == HARPY_PQC_VERIFY_FAILED) {
        printf("[PASS] %s ACVP sigVer tcId=%s: rejected invalid signature\n",
               argv[1], getenv("HARPY_ACVP_TC_ID") ?
               getenv("HARPY_ACVP_TC_ID") : "unknown");
        exit_status = EXIT_SUCCESS;
    } else {
        fprintf(stderr,
                "[FAIL] %s ACVP sigVer: adapter result=%d, expected=%s\n",
                argv[1], (int)result, expected_valid ? "accept" : "reject");
    }

cleanup:
    EVP_PKEY_free(public_key);
    OPENSSL_clear_free(public_key_bytes, public_key_len == 0 ? 1 : public_key_len);
    OPENSSL_clear_free(message, message_len == 0 ? 1 : message_len);
    OPENSSL_clear_free(context, context_len == 0 ? 1 : context_len);
    OPENSSL_clear_free(signature, signature_len == 0 ? 1 : signature_len);
    return exit_status;
}
