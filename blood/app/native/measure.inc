#include <mach/mach.h>
#include <sys/resource.h>
extern uint64_t blood_ui_now_ns(void);
void sm_until(uint64_t deadline) {
    uint64_t now = blood_ui_now_ns();
    if (deadline > now) usleep((useconds_t)((deadline-now)/1000));
}
void sm_mark(uint32_t stage) {
    static uint64_t start;
    uint64_t now = blood_ui_now_ns();
    if (!stage) start = now;
    struct rusage usage;
    getrusage(RUSAGE_SELF,&usage);
    task_vm_info_data_t info = {0};
    mach_msg_type_number_t n = TASK_VM_INFO_COUNT;
    task_info(mach_task_self(),TASK_VM_INFO,(task_info_t)&info,&n);
    fprintf(stderr,"mark %u %.3f %.2f %.2f %.3f\n",stage,(now-start)/1e6,info.phys_footprint/1048576.,
        info.ledger_tag_graphics_footprint/1048576., (usage.ru_utime.tv_sec+usage.ru_stime.tv_sec)*1000.+
        (usage.ru_utime.tv_usec+usage.ru_stime.tv_usec)/1000.);
}
