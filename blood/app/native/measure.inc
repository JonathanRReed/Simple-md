#include <mach/mach.h>
#include <mach/mach_time.h>
#include <sys/resource.h>
extern uint64_t blood_ui_now_ns(void);
void sm_until(uint64_t deadline) {
    // Same epoch as blood_ui_now_ns. A relative usleep adds timer slack
    // and roundoff to every frame, especially in the low priority queue.
    mach_timebase_info_data_t tb;
    mach_timebase_info(&tb);
    mach_wait_until((uint64_t)(((__uint128_t)deadline*tb.denom+tb.numer-1)/tb.numer));
}
void sm_mark(uint32_t stage) {
    if (stage == 20 || stage == 21) {
        thread_act_array_t threads = NULL;
        mach_msg_type_number_t count = 0;
        if (task_threads(mach_task_self(), &threads, &count) == KERN_SUCCESS) {
            fprintf(stderr,"threads %u %u\n",stage,count);
            for (unsigned i=0; i<count; ++i) mach_port_deallocate(mach_task_self(), threads[i]);
            vm_deallocate(mach_task_self(), (vm_address_t)threads, count * sizeof(*threads));
        }
    }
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
