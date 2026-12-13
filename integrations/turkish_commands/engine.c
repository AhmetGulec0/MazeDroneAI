#include "trdronek_mcu.h"

static TrdModel model;
static TrdArena arena;
static TrdOut output;

int load_ek2(const uint8_t *blob, size_t length) {
    return trd_load(&model, blob, length);
}

int token_ek2(const char *token, int alpha, int32_t *ids, int capacity) {
    return trd_tok_ek2_greedy(&model, token, alpha, ids, capacity);
}

int infer_ek2(int tokens, int words, const int32_t *ids, const int32_t *indices,
              const float *features, const uint8_t *suffixes, float *result) {
    int rc = trd_forward(&model, &arena, tokens, words, ids, indices, features, suffixes, &output);
    if (rc != 0) return rc;
    for (int i = 0; i < TRD_N_ADIM1; ++i) result[i] = output.adim1[i];
    for (int i = 0; i < TRD_N_ADIM23; ++i) {
        result[TRD_N_ADIM1 + i] = output.adim2[i];
        result[TRD_N_ADIM1 + TRD_N_ADIM23 + i] = output.adim3[i];
    }
    result[53] = model.hdr.T_cal;
    result[54] = model.hdr.esik;
    return 0;
}
