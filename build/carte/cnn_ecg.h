#pragma once
#include <stdint.h>

#define BEAT_LEN 180
#define FEAT_LEN 4                  // rapports R-R (déjà dans le domaine des activations)
#define BEAT_IN (BEAT_LEN + FEAT_LEN)
#define N_CLASSES 5
#define MAX_BEATS 256   // taille de lot maximale conseillée

// II de la convolution 2 : 1 = rapide (40 multiplications/cycle), 2 = moitié moins de matériel visé
#ifndef CONV2_II
#define CONV2_II 1
#endif

extern "C" void ecg_cnn(const int8_t *beats, int32_t *scores, int n_beats);
