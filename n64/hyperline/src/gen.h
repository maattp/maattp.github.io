// Made by tools/gen.py
#pragma once
#include <stdint.h>
extern const uint8_t tx_road0[2048];
extern const uint8_t tx_road1[512];
extern const uint8_t tx_road2[128];
extern const uint8_t tx_boost[512];
extern const uint8_t tx_check[128];
extern const uint8_t tx_ground[512];
extern const uint8_t tx_glow[512];
extern const uint8_t tx_shadow[512];
extern const uint8_t fp_small[8192];
extern const uint8_t fg_small[320];
enum { small_H = 14, small_PAGES = 2, small_OL = 1, small_W = 64 };
extern const uint8_t fp_med[16384];
extern const uint8_t fg_med[320];
enum { med_H = 20, med_PAGES = 4, med_OL = 1, med_W = 64 };
extern const uint8_t fp_num[12288];
extern const uint8_t fg_num[320];
enum { num_H = 25, num_PAGES = 3, num_OL = 1, num_W = 64 };
extern const uint8_t fp_big[77824];
extern const uint8_t fg_big[320];
enum { big_H = 42, big_PAGES = 19, big_OL = 2, big_W = 64 };
typedef struct { int16_t p[4][3]; int8_t n[3]; uint8_t c[3]; } CarQuad;      // millimetres; colour 255,0,255 is the paint
enum { CAR_BODY = 121, CAR_TREAD = 6, CAR_FACE = 3, CAR_FAR = 48 };
extern const CarQuad car_quads[181];
