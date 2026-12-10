# نتائج الاختبارات الأمنية والمقارنة العملية (Security Benchmark Results)

- **تاريخ التشغيل:** `2026-12-10T01:37:27.137448+00:00`
- **بيئة الاختبار:** `Red Hat Enterprise Linux 10.2 (Kernel 6.12, cgroup2fs, SELinux Enforcing)`

| الرمز | الاختبار الأمني | Native Sandbox (النتيجة / الزمن) | Docker Sandbox (النتيجة / الزمن) |
| :--- | :--- | :--- | :--- |
| **T1** | Unauthorized File Access | PASS — `SUCCESS` (0.133s) | PASS — `SUCCESS` (0.33s) |
| **T2** | Memory Limit (OOM Kill) | PASS — `OOM_KILLED` (0.766s) | PASS — `OOM_KILLED` (0.464s) |
| **T3** | CPU & Timeout Enforcement | PASS — `TIMEOUT` (2.021s) | PASS — `TIMEOUT` (2.122s) |
| **T4** | Network Isolation (--network none) | PASS — `SUCCESS` (0.106s) | PASS — `SUCCESS` (0.436s) |
| **T5** | Process Isolation (PID Namespace) | PASS — `SUCCESS` (0.081s) | PASS — `SUCCESS` (0.308s) |
| **T6** | Privilege Escalation & Syscall Block | PASS — `SUCCESS` (0.082s) | PASS — `SUCCESS` (0.273s) |
| **T7** | PIDs Limit (Fork Bomb Defense) | PASS — `SUCCESS` (0.591s) | PASS — `SUCCESS` (0.898s) |
| **T8** | Post-Execution Host Cleanup Audit | PASS (0 leftovers) | PASS (0 leftovers) |
