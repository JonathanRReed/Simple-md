#pragma once
#include <stdint.h>

typedef struct { uint64_t stamp; int32_t win, tag; float x, y; } MenuEvent;
int32_t sm_menu_start(const char *name);
void sm_menu_attach(uint64_t a, uint64_t b, int32_t testing);
int32_t sm_menu_key(void);
MenuEvent sm_menu_take(void);
void sm_menu_begin(int32_t parent, int32_t id, const char *title, int32_t index);
void sm_menu_item(int32_t parent, int32_t tag, const char *title, const char *key, int32_t state);
void sm_menu_popup(const MenuEvent *event);
void sm_menu_stop(void);

void sm_menu_report(const MenuEvent *event, int32_t ticks);
void sm_menu_drive(int32_t step);
