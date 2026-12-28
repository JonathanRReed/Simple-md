uint32_t sm_output_proof(void) {
    return offscreen && getenv("SIMPLEMD_BLOOD_EDIT_ONLY") && getenv("SIMPLEMD_BLOOD_OUTPUT_TEST");
}
static int64_t started, print_deadline;
static bool printing, shown;
uint32_t sm_progress(uint32_t action) {
    if (action == 1 || action == 2) {
        printing = action == 2;
        shown = false;
        started = output_time();
        print_deadline = started + 15000000;
        return 0;
    }
    if (!started)
        return 0;
    int64_t elapsed = output_time() - started;
    const char *clock = sm_output_proof() ? getenv("SIMPLEMD_BLOOD_OUTPUT_TEST") : NULL;
    if (clock && *clock>='0' && *clock<='9')
        elapsed = strtoll(clock, NULL, 10) * 1000;
    if (action == 3)
        started = 0;
    if (action == 4 && elapsed >= 2000000)
        return 2;
    if (elapsed >= 15000000)
        return 1;
    if (!shown && elapsed >= 300000) {
        shown = true;
        fprintf(stderr, "progress: %s\n", printing ? "Preparing to print…" : "Preparing export…");
    }
    return 0;
}
bool late_print(void) {
    bool late = output_time() >= print_deadline;
    if (sm_output_proof()) {
        static int attempts;
        const char *mode = getenv("SIMPLEMD_BLOOD_OUTPUT_TEST");
        if (!strcmp(mode, "late-print") || (!strcmp(mode, "retry") && !attempts++))
            late = true;
    }
    return late;
}
