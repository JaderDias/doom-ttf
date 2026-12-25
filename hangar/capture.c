// SPDX-License-Identifier: GPL-2.0-or-later
// Headless doomgeneric platform. Capture the indexed framebuffer, before
// display scaling or gamma correction. The native engine only runs at build time.
#include <stdio.h>
#include <string.h>
#include "doomgeneric.h"
#include "doomstat.h"
#include "d_loop.h"
#include "i_video.h"
#include "p_local.h"
#include "r_main.h"
#include "st_stuff.h"
#include "am_map.h"
#include "hu_stuff.h"

extern void AM_Start(void);
extern void R_DrawPlayerSprites(void);

// Drawing the opaque weapon on two different backgrounds identifies every
// covered pixel, even those that match the room color underneath the pistol.
static int save_weapon_mask(FILE *masks)
{
    enum { pixels = 320 * 168 };
    static byte view[pixels], mask[pixels];
    memcpy(view, I_VideoBuffer, pixels);
    memset(I_VideoBuffer, 0, pixels);
    R_DrawPlayerSprites();
    memcpy(mask, I_VideoBuffer, pixels);
    memset(I_VideoBuffer, 255, pixels);
    R_DrawPlayerSprites();
    for (int i = 0; i < pixels; ++i)
        mask[i] = mask[i] == I_VideoBuffer[i];
    memcpy(I_VideoBuffer, view, pixels);
    return fwrite(mask, 1, pixels, masks) == pixels;
}

static uint32_t clock_ms = 1;
void DG_Init(void) { singletics = true; }
void DG_DrawFrame(void) {}
void DG_SleepMs(uint32_t ms) { clock_ms += ms; }
uint32_t DG_GetTicksMs(void) { return clock_ms++; }
int DG_GetKey(int *pressed, unsigned char *key) { return 0; }
void DG_SetWindowTitle(const char *title) {}

int main(int argc, char **argv)
{
    doomgeneric_Create(argc, argv);
    for (int tick = 0; tick < 24; ++tick) doomgeneric_Tick();
    player_t *p = &players[0];
    mobj_t *body = p->mo;
    const fixed_t start_x = body->x, start_y = body->y;
    const angle_t start_angle = body->angle;
    if (gamestate != GS_LEVEL || gameepisode != 1 || gamemap != 1 ||
        viewwidth != 320 || viewheight != 168 ||
        p->psprites[ps_weapon].state != &states[S_PISTOL]) return 2;

    // Retain the normal game loop's initial view for an independent check.
    byte initial[64000];
    memcpy(initial, I_VideoBuffer, sizeof(initial));
    FILE *out = fopen("frames.bin", "wb");
    FILE *masks = fopen("weapon.bin", "wb");
    if (!out || !masks) return 3;
    int x, y, direction, firing, map;
    while (scanf("%d %d %d %d %d", &x, &y, &direction, &firing, &map) == 5) {
        fixed_t tx = start_x + x * 64 * FRACUNIT;
        fixed_t ty = start_y + y * 64 * FRACUNIT;
        if (!P_CheckPosition(body, tx, ty) || !P_TeleportMove(body, tx, ty)) {
            fprintf(stderr, "Obstructed location %d %d\n", x, y);
            return 4;
        }
        body->z = body->floorz;
        p->viewz = body->z + p->viewheight;
        body->angle = start_angle - (angle_t)direction * ANG45;
        // Freeze the world. The flash is a pose, without firing a hitscan
        // into the world that the remaining captures must share.
        p->psprites[ps_weapon].state = &states[firing ? S_PISTOL2 : S_PISTOL];
        p->psprites[ps_flash].state = firing ? &states[S_PISTOLFLASH] : NULL;
        p->extralight = firing;
        p->ammo[am_clip] = firing ? 49 : 50;
        ST_Drawer(false, false);
        if (map) {
            // All first-person captures have run. Every map has the same
            // discovered walls, with the player and camera at the current pose.
            if (!automapactive) {
                AM_Start();
                // Use the built-in zoom so the player's arrow remains readable.
                event_t zoom = {ev_keydown, '=', 0, 0};
                AM_Responder(&zoom);
                for (int tick = 0; tick < 60; ++tick) AM_Ticker();
                zoom.type = ev_keyup;
                AM_Responder(&zoom);
            }
            AM_Ticker();
            AM_Drawer();
            HU_Drawer();
        } else {
            R_RenderPlayerView(p);
            if (!save_weapon_mask(masks)) return 7;
        }
        if (!map && !x && !y && !direction && !firing &&
            memcmp(initial, I_VideoBuffer, sizeof(initial))) {
            fprintf(stderr, "Starting view differs from the game loop.\n");
            return 6;
        }
        if (fwrite(I_VideoBuffer, 1, 64000, out) != 64000) return 5;
    }
    int error = fclose(masks);
    return fclose(out) != 0 || error != 0;
}
