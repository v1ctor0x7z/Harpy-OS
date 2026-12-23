#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <openssl/core_names.h>
#include <openssl/crypto.h>
#include <openssl/err.h>
#include <openssl/evp.h>
#include <openssl/params.h>
#include <openssl/provider.h>

static int slh_security_parameter_bytes(const char *algorithm)
{
    const char *suffix;

    if (algorithm == NULL ||
        (strncmp(algorithm, "SLH-DSA-SHA2-", strlen("SLH-DSA-SHA2-")) != 0 &&
         strncmp(algorithm, "SLH-DSA-SHAKE-", strlen("SLH-DSA-SHAKE-")) != 0))
        return 0;

    suffix = strrchr(algorithm, '-') + 1;
    if (strcmp(suffix, "128s") == 0 || strcmp(suffix, "128f") == 0)
        return 16;
    if (strcmp(suffix, "192s") == 0 || strcmp(suffix, "192f") == 0)
        return 24;
    if (strcmp(suffix, "256s") == 0 || strcmp(suffix, "256f") == 0)
        return 32;
    return 0;
}

static int expected_seed_length(const char *algorithm)
{
    int slh_bytes;

    if (strcmp(algorithm, "ML-KEM-512") == 0 ||
        strcmp(algorithm, "ML-KEM-768") == 0 ||
        strcmp(algorithm, "ML-KEM-1024") == 0)
        return 64;
    if (strcmp(algorithm, "ML-DSA-44") == 0 ||
        strcmp(algorithm, "ML-DSA-65") == 0 ||
        strcmp(algorithm, "ML-DSA-87") == 0)
        return 32;

    slh_bytes = slh_security_parameter_bytes(algorithm);
    return slh_bytes == 0 ? -1 : slh_bytes * 3;
}

static size_t expected_public_length(const char *algorithm)
{
    int slh_bytes;

    if (strcmp(algorithm, "ML-KEM-512") == 0)
        return 800;
    if (strcmp(algorithm, "ML-KEM-768") == 0)
        return 1184;
    if (strcmp(algorithm, "ML-KEM-1024") == 0)
        return 1568;
    if (strcmp(algorithm, "ML-DSA-44") == 0)
        return 1312;
    if (strcmp(algorithm, "ML-DSA-65") == 0)
        return 1952;
    if (strcmp(algorithm, "ML-DSA-87") == 0)
        return 2592;

    slh_bytes = slh_security_parameter_bytes(algorithm);
    return slh_bytes == 0 ? 0 : (size_t)slh_bytes * 2;
}

static int read_seed(const char *path, unsigned char *seed, size_t expected)
{
    FILE *input = fopen(path, "rb");
    size_t count;
    int extra;

    if (input == NULL) {
        fprintf(stderr, "[FAIL] cannot open seed input: %s\n", strerror(errno));
        return 0;
    }

    count = fread(seed, 1, expected, input);
    extra = fgetc(input);
    {
        int read_error = ferror(input);
        int close_error = fclose(input);
        if (read_error || close_error != 0 || count != expected || extra != EOF) {
            fprintf(stderr, "[FAIL] seed input has an unexpected size or read error\n");
            return 0;
        }
    }
    return 1;
}

int main(int argc, char **argv)
{
    const char *algorithm;
    const char *seed_path;
    const char *public_path;
    unsigned char seed[96] = {0};
    unsigned char *public_key = NULL;
    size_t public_key_length = 0;
    size_t public_key_written = 0;
    int seed_length;
    size_t expected_public;
    int result = EXIT_FAILURE;
    FILE *output = NULL;
    OSSL_PROVIDER *default_provider = NULL;
    EVP_PKEY_CTX *keygen_context = NULL;
    EVP_PKEY *key = NULL;

    if (argc != 4) {
        fprintf(stderr, "Usage: %s <algorithm> <seed-file> <public-key-output>\n", argv[0]);
        return EXIT_FAILURE;
    }

    algorithm = argv[1];
    seed_path = argv[2];
    public_path = argv[3];
    seed_length = expected_seed_length(algorithm);
    expected_public = expected_public_length(algorithm);
    if (seed_length < 0 || expected_public == 0) {
        fprintf(stderr, "[FAIL] algorithm is not in the KAT allowlist\n");
        goto cleanup;
    }

    if (!read_seed(seed_path, seed, (size_t)seed_length))
        goto cleanup;

    default_provider = OSSL_PROVIDER_load(NULL, "default");
    if (default_provider == NULL) {
        fprintf(stderr, "[FAIL] cannot load OpenSSL default provider\n");
        ERR_print_errors_fp(stderr);
        goto cleanup;
    }

    keygen_context = EVP_PKEY_CTX_new_from_name(NULL, algorithm, "provider=default");
    if (keygen_context == NULL || EVP_PKEY_keygen_init(keygen_context) <= 0) {
        fprintf(stderr, "[FAIL] cannot initialize provider key generation\n");
        ERR_print_errors_fp(stderr);
        goto cleanup;
    }

    {
        OSSL_PARAM parameters[2];
        parameters[0] = OSSL_PARAM_construct_octet_string("seed", seed, (size_t)seed_length);
        parameters[1] = OSSL_PARAM_construct_end();
        if (EVP_PKEY_CTX_set_params(keygen_context, parameters) <= 0) {
            fprintf(stderr, "[FAIL] provider rejected the standardized test seed parameter\n");
            ERR_print_errors_fp(stderr);
            goto cleanup;
        }
    }

    if (EVP_PKEY_generate(keygen_context, &key) <= 0 || key == NULL) {
        fprintf(stderr, "[FAIL] provider key generation failed\n");
        ERR_print_errors_fp(stderr);
        goto cleanup;
    }

    if (EVP_PKEY_get_octet_string_param(
            key, OSSL_PKEY_PARAM_PUB_KEY, NULL, 0, &public_key_length) <= 0 ||
        public_key_length != expected_public) {
        fprintf(stderr, "[FAIL] provider returned an unexpected public-key length\n");
        ERR_print_errors_fp(stderr);
        goto cleanup;
    }

    public_key = OPENSSL_malloc(public_key_length);
    if (public_key == NULL) {
        fprintf(stderr, "[FAIL] public-key buffer allocation failed\n");
        goto cleanup;
    }

    if (EVP_PKEY_get_octet_string_param(
            key, OSSL_PKEY_PARAM_PUB_KEY, public_key,
            public_key_length, &public_key_written) <= 0 ||
        public_key_written != public_key_length) {
        fprintf(stderr, "[FAIL] public-key export failed\n");
        ERR_print_errors_fp(stderr);
        goto cleanup;
    }

    output = fopen(public_path, "wb");
    if (output == NULL) {
        fprintf(stderr, "[FAIL] cannot create public-key result file: %s\n", strerror(errno));
        goto cleanup;
    }

    {
        size_t written = fwrite(public_key, 1, public_key_length, output);
        int close_error = fclose(output);
        output = NULL;
        if (written != public_key_length || close_error != 0) {
            fprintf(stderr, "[FAIL] cannot write complete public-key result\n");
            goto cleanup;
        }
    }

    printf("[PASS] %s deterministic key-generation vector produced %zu public-key bytes\n",
           algorithm, public_key_length);
    result = EXIT_SUCCESS;

cleanup:
    if (output != NULL)
        fclose(output);
    if (public_key != NULL)
        OPENSSL_clear_free(public_key, public_key_length);
    OPENSSL_cleanse(seed, sizeof(seed));
    EVP_PKEY_free(key);
    EVP_PKEY_CTX_free(keygen_context);
    if (default_provider != NULL)
        OSSL_PROVIDER_unload(default_provider);
    return result;
}
