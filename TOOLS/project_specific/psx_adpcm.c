/*
 * PSX ADPCM (Sony SPU) decoder for SOUND_ID.BIN (*.STV).
 *
 * Correct parameters (verified against working game audio, corr 0.997-0.999):
 *   frame = 16 bytes: header(shift low nibble, predictor high nibble) + 14 data bytes
 *   samples_per_frame = 28, LOW nibble first
 *   scale = 20 - header_shift
 *   sample = (n << scale) + coef[pred][0]*hist1 + coef[pred][1]*hist2  (all >> 8)
 *   stereo interleave = 0x1000 bytes, sample rate = 44100 Hz
 *
 * usage: psx_adpcm in.stv out.raw [interleave=4096] [mono_force=0]
 *
 * Build: gcc -O2 -o psx_adpcm psx_adpcm.c
 */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>

static const double COEF[5][2] = {
    {0.0, 0.0},
    {0.9375, 0.0},
    {1.796875, -0.8125},
    {1.53125, -0.859375},
    {1.90625, -0.9375},
};

static int clamp16(int v) {
    return v > 32767 ? 32767 : (v < -32768 ? -32768 : v);
}

static size_t decode_channel(const uint8_t *d, size_t len, int16_t *out) {
    int s0 = 0, s1 = 0;
    size_t o = 0;
    for (size_t i = 0; i + 16 <= len; i += 16) {
        int rawshift = d[i] & 0x0f;
        int pred = (d[i] >> 4) & 0x0f;
        if (pred > 4) pred = 0;
        if (rawshift > 12) rawshift = 9;
        int scale = 20 - rawshift;
        for (int k = 0; k < 28; k++) {
            uint8_t pair = d[i + 2 + k / 2];
            int n = (k & 1) ? (pair >> 4) : (pair & 0x0f);
            if (n & 8) n -= 16;
            /* n * 2^scale instead of (n << scale): shifting a negative int is UB */
            int s = n * (1 << scale)
                  + (int)((COEF[pred][0] * s0 + COEF[pred][1] * s1) * 256.0);
            s = clamp16(s >> 8);
            s1 = s0; s0 = s;
            out[o++] = (int16_t)s;
        }
    }
    return o;
}

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "usage: %s in.stv out.raw [interleave]\n", argv[0]);
        return 1;
    }
    int il = (argc > 3) ? atoi(argv[3]) : 0x1000;
    int mono_force = (argc > 4) ? atoi(argv[4]) : 0;
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror("open"); return 1; }
    fseek(f, 0, SEEK_END);
    long sz = ftell(f);
    fseek(f, 0, SEEK_SET);
    uint8_t *buf = (uint8_t *)malloc(sz);
    if (fread(buf, 1, sz, f) != (size_t)sz) { perror("read"); return 1; }
    fclose(f);

    /* 16 байт -> 28 int16 = 3.5 байта выхода на байт входа; 4x с запасом */
    int16_t *p[2] = {(int16_t *)malloc(sz * 4 + 64), (int16_t *)malloc(sz * 4 + 64)};
    size_t pn[2] = {0, 0};

    if (mono_force || sz < il * 2) {
        /* Короткий файл — моно. Декодируем один поток и дублируем в стерео. */
        pn[0] = decode_channel(buf, sz, p[0]);
        memcpy(p[1], p[0], pn[0] * sizeof(int16_t));
        pn[1] = pn[0];
    } else {
        uint8_t *ch[2] = {(uint8_t *)malloc(sz + 64), (uint8_t *)malloc(sz + 64)};
        size_t cl[2] = {0, 0};
        for (long i = 0; i < sz; i += il) {
            int c = (i / il) % 2;
            long n = (sz - i < il) ? sz - i : il;
            memcpy(ch[c] + cl[c], buf + i, n);
            cl[c] += n;
        }
        pn[0] = decode_channel(ch[0], cl[0], p[0]);
        pn[1] = decode_channel(ch[1], cl[1], p[1]);
        free(ch[0]); free(ch[1]);
    }
    size_t n = pn[0] < pn[1] ? pn[0] : pn[1];
    FILE *o = fopen(argv[2], "wb");
    if (!o) { perror("out"); return 1; }
    for (size_t i = 0; i < n; i++) {
        fwrite(&p[0][i], 2, 1, o);
        fwrite(&p[1][i], 2, 1, o);
    }
    fclose(o);
    printf("%zu\n", n);
    return 0;
}
