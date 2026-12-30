#include "../shared/find_input.h"
#include "pattern.h"
#include <atomic>
#include <memory>
#include <thread>
#include <system_error>

struct FindJob {
    FindInput input{};
    std::atomic<bool> cancelled{false}, done{false};
    bool exact=false, regex=false, words=false, scoped=false;
    u64 at=0,len=0;
    wstring query, issue;
    vector<u64> hits;
    ~FindJob() { free_input(&input); }
};

struct FindPanel {
    bool open=false, replace=false, all=false, ready=false, exact=false;
    bool regex=false, words=false, available=false, scoped=false;
    wstring query, replacement;
    std::shared_ptr<FindJob> scan;
    vector<u64> hits;
    int match=0;
    wstring issue;

    void reset() {
        if (scan) scan->cancelled=true;
        scan.reset();
        hits.clear();
        match=0;
        ready=false;
        issue.clear();
    }
    ~FindPanel() { if (scan) scan->cancelled=true; }
};
