// The showroom: every number that makes one car drive unlike another.
#include "game.h"

const CarSpec CARS[NCARS] = {
  { "pico", "KESTREL", "PICO 16V", "Featherweight hatch. Lifts a wheel, never lifts off.", DRV_FF, 128, 1996, 965, 9500, 0,
    152, 5200, 6600, 7200, 5, {3.25f,1.95f,1.37f,1.05f,.85f}, 4.05f, .62f, .52f, .62f, .10f, 1.02f, 0,
    {0xC81E22,0xF0D018,0x1C6E46,0xE8E8EA,0x20242C,0x2A58B8}, 0xF0F0F0 },
  { "breeze", "MIRO", "BREEZE", "Top down, tail out, perfectly balanced.", DRV_FR, 146, 1998, 1010, 14500, 0,
    170, 5000, 6900, 7400, 5, {3.14f,1.89f,1.33f,1.0f,.81f}, 4.10f, .51f, .46f, .60f, .10f, 1.06f, 0,
    {0x1F4FA8,0xD02428,0x1E6B4C,0xD8DADE,0xE8C028,0x3A3C44}, 0xF0F0F0 },
  { "tsuru", "KAIDO", "TSURU RS", "The mountain-pass coupe everyone learned to drift in.", DRV_FR, 208, 1997, 1235, 24000, 1,
    270, 4800, 6600, 7400, 5, {3.32f,1.90f,1.31f,1.0f,.76f}, 3.90f, .54f, .47f, .60f, .16f, 1.08f, 0,
    {0xE8E8EC,0x2A2C34,0xC22026,0x6E7C94,0xE07A1C,0x2E4C9A}, 0xC82020 },
  { "boreal", "NORDA", "BOREAL 4T", "Rally homologation. Turbo lag, then the horizon.", DRV_4WD, 285, 1999, 1290, 36000, 1,
    372, 3600, 6400, 7200, 5, {2.93f,1.95f,1.41f,1.03f,.76f}, 4.35f, .59f, .50f, .68f, .30f, 1.12f, 0,
    {0x1C3C9C,0xE6E6E8,0xC01C20,0x34363E,0xD8B81C,0x1C7A58}, 0xE0B020 },
  { "vantor", "HALDEN", "VANTOR 572", "Nine and a half litres of straight-line argument.", DRV_FR, 415, 1970, 1580, 42000, 2,
    640, 3400, 5400, 6200, 5, {2.66f,1.78f,1.30f,1.0f,.74f}, 3.40f, .56f, .54f, .82f, .10f, 1.02f, 0,
    {0xE06A14,0x1E2026,0xC01A1E,0x1F56B0,0x2E6A34,0xE8C21E}, 0xF4F4F4 },
  { "raijin", "KAIDO", "RAIJIN GT4", "Twin turbos, four driven wheels, no mercy.", DRV_4WD, 345, 1999, 1500, 58000, 3,
    430, 4000, 6800, 8000, 6, {3.35f,2.12f,1.55f,1.18f,.95f,.77f}, 3.70f, .55f, .48f, .66f, .40f, 1.16f, 1,
    {0x5C6C94,0x2A3C8C,0xE8E8EC,0x23252C,0xB81C24,0x5C2C78}, 0xF0F0F0 },
  { "falco", "VELOCE", "FALCO V8", "Mid-engined Italian opera at 8500 rpm.", DRV_MR, 420, 1998, 1340, 98000, 4,
    385, 5200, 8200, 8700, 6, {3.29f,2.16f,1.61f,1.27f,1.03f,.85f}, 3.75f, .43f, .44f, .64f, .55f, 1.20f, 1,
    {0xD01418,0xF0C814,0xDADCE0,0x202228,0x1C50A4,0x8C1420}, 0x101014 },
  { "apexlm", "APEX", "LM-R", "Endurance prototype. Bring talent.", DRV_MR, 640, 1999, 1000, 250000, 4,
    590, 6000, 8800, 9500, 6, {2.90f,2.05f,1.60f,1.30f,1.09f,.93f}, 3.55f, .45f, .36f, .86f, 2.3f, 1.42f, 2,
    {0x1A3C9C,0xE8E8EC,0xC8181C,0x18744C,0x26282E,0xE87414}, 0xE82A20 },
};
