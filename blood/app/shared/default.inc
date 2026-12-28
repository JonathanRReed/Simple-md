// Simulate the default-app button only for an isolated headless drive.
// The host supplies offscreen and request_default(). Never change a registration.
static unsigned default_state;
void sm_default_button(uint32_t state) { default_state = state; }
uint32_t sm_default_action(uint32_t action) {
    if (!offscreen) return 0;
    if (action != 4) return action == default_state;
    if (default_state != 2) return 0;
    request_default();
    return 1;
}
