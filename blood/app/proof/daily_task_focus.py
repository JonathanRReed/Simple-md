"""Send accessibility actions to two tasks. Check identity and the recorded edit."""
from drive_cases import prove, source

before="- [ ] North\n- [x] South"
prove([("focus-tasks",[before],["task-count 2","press-task North","in-read","focused-task North",
    source("- [x] North\n- [x] South"),"press-task South","in-read","focused-task South",
    source("- [x] North\n- [ ] South"),"menu 51","menu 54",source("- [x] North\n- [x] South")])])
