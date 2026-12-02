// Accélérateur CNN 1D pour battements ECG (Vitis HLS).
// Conv1(8,k5) -> Pool2 -> Conv2(16,k5) -> Pool2 -> Dense(5), tout en int8.
#include "cnn_ecg.h"
#include "weights.h"

static int8_t requant(int32_t acc, int shift) {
#pragma HLS INLINE
    if (shift > 0) acc = (acc + (1 << (shift - 1))) >> shift;
    if (acc < 0) acc = 0;          // ReLU
    if (acc > 127) acc = 127;      // saturation
    return (int8_t)acc;
}

static void infer(const int8_t x[BEAT_IN], int32_t y[N_CLASSES]) {
    int8_t o1[176][8], p1[88][8], o2[84][16], p2[42][16];
#pragma HLS ARRAY_PARTITION variable=x  cyclic factor=5 dim=1
#pragma HLS ARRAY_PARTITION variable=o1 complete dim=2
#pragma HLS ARRAY_PARTITION variable=p1 cyclic factor=5 dim=1
#pragma HLS ARRAY_PARTITION variable=p1 complete dim=2
#pragma HLS ARRAY_PARTITION variable=o2 complete dim=2
#pragma HLS ARRAY_PARTITION variable=p2 complete dim=2
#pragma HLS ARRAY_PARTITION variable=W1 complete dim=2
#pragma HLS ARRAY_PARTITION variable=W2 complete dim=2
#pragma HLS ARRAY_PARTITION variable=W2 complete dim=3
#pragma HLS ARRAY_PARTITION variable=W3 complete dim=1

CONV1_POS:
    for (int p = 0; p < 176; p++) {
    CONV1_F:
        for (int f = 0; f < 8; f++) {
#pragma HLS PIPELINE II=1
            int32_t acc = B1[f];
            for (int k = 0; k < 5; k++)
                acc += x[p + k] * W1[f][k];
            o1[p][f] = requant(acc, SHIFT1);
        }
    }

POOL1:
    for (int p = 0; p < 88; p++) {
#pragma HLS PIPELINE II=1
        for (int c = 0; c < 8; c++) {
            int8_t a = o1[2 * p][c], b = o1[2 * p + 1][c];
            p1[p][c] = a > b ? a : b;
        }
    }

CONV2_POS:
    for (int p = 0; p < 84; p++) {
    CONV2_F:
        for (int f = 0; f < 16; f++) {
#pragma HLS PIPELINE II=CONV2_II
            int32_t acc = B2[f];
            for (int c = 0; c < 8; c++)
                for (int k = 0; k < 5; k++)
                    acc += p1[p + k][c] * W2[f][c][k];
            o2[p][f] = requant(acc, SHIFT2);
        }
    }

POOL2:
    for (int p = 0; p < 42; p++) {
#pragma HLS PIPELINE II=1
        for (int c = 0; c < 16; c++) {
            int8_t a = o2[2 * p][c], b = o2[2 * p + 1][c];
            p2[p][c] = a > b ? a : b;
        }
    }

    int32_t acc[N_CLASSES];
#pragma HLS ARRAY_PARTITION variable=acc complete
    for (int n = 0; n < N_CLASSES; n++) {
#pragma HLS UNROLL
        acc[n] = B3[n];
    }
DENSE_POS:
    for (int p = 0; p < 42; p++) {
    DENSE_C:
        for (int c = 0; c < 16; c++) {
#pragma HLS PIPELINE II=1
            for (int n = 0; n < N_CLASSES; n++)
                acc[n] += p2[p][c] * W3[n][p * 16 + c];
        }
    }
FEAT:
    for (int k = 0; k < FEAT_LEN; k++) {
#pragma HLS PIPELINE II=1
        for (int n = 0; n < N_CLASSES; n++)
            acc[n] += x[BEAT_LEN + k] * W3[n][42 * 16 + k];
    }
    for (int n = 0; n < N_CLASSES; n++) {
#pragma HLS PIPELINE II=1
        y[n] = acc[n];
    }
}

extern "C" void ecg_cnn(const int8_t *beats, int32_t *scores, int n_beats) {
#pragma HLS INTERFACE m_axi     port=beats   offset=slave bundle=gmem0 depth=3680
#pragma HLS INTERFACE m_axi     port=scores  offset=slave bundle=gmem1 depth=100
#pragma HLS INTERFACE s_axilite port=beats   bundle=control
#pragma HLS INTERFACE s_axilite port=scores  bundle=control
#pragma HLS INTERFACE s_axilite port=n_beats bundle=control
#pragma HLS INTERFACE s_axilite port=return  bundle=control

BATCH:
    for (int i = 0; i < n_beats; i++) {
#pragma HLS LOOP_TRIPCOUNT min=1 max=256
        int8_t x[BEAT_IN];
        int32_t y[N_CLASSES];
    LOAD:
        for (int j = 0; j < BEAT_IN; j++) {
#pragma HLS PIPELINE II=1
            x[j] = beats[i * BEAT_IN + j];
        }
        infer(x, y);
    STORE:
        for (int n = 0; n < N_CLASSES; n++) {
#pragma HLS PIPELINE II=1
            scores[i * N_CLASSES + n] = y[n];
        }
    }
}
