// Testbench : les scores C++ doivent être IDENTIQUES à ceux de la référence Python.
#include <cstdio>
#include "cnn_ecg.h"
#include "tb_data.h"

int main() {
    static int8_t beats[N_TB * BEAT_IN];
    static int32_t scores[N_TB * N_CLASSES];
    for (int i = 0; i < N_TB; i++)
        for (int j = 0; j < BEAT_IN; j++)
            beats[i * BEAT_IN + j] = TB_BEATS[i][j];

    ecg_cnn(beats, scores, N_TB);

    int errors = 0;
    for (int i = 0; i < N_TB; i++)
        for (int n = 0; n < N_CLASSES; n++)
            if (scores[i * N_CLASSES + n] != TB_SCORES[i][n]) errors++;

    std::printf("%d battements, %d scores differents : %s\n",
                N_TB, errors, errors ? "ECHEC" : "OK");
    return errors ? 1 : 0;
}
