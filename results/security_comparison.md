# نتائج الاختبارات الأمنية والمقارنة العملية (Security Benchmark Results)

- **تاريخ التشغيل:** `2026-12-10T21:41:04.055510+00:00`
- **بيئة الاختبار:** `Red Hat Enterprise Linux 10.2 (Kernel 6.12, cgroup2fs, SELinux Enforcing)`

| الرمز | الاختبار الأمني | Native Sandbox (النتيجة / الزمن) | Docker Sandbox (النتيجة / الزمن) |
| :--- | :--- | :--- | :--- |
| **T1** | Unauthorized File Access | PASS — `SUCCESS` (0.125s) | PASS — `SUCCESS` (0.684s) |
| **T2** | Memory Limit (OOM Kill) | PASS — `OOM_KILLED` (0.556s) | PASS — `OOM_KILLED` (0.749s) |
| **T3** | CPU & Timeout Enforcement | PASS — `TIMEOUT` (2.016s) | PASS — `TIMEOUT` (2.124s) |
| **T4** | Network Isolation (--network none) | PASS — `SUCCESS` (0.107s) | PASS — `SUCCESS` (0.459s) |
| **T5** | Process Isolation (PID Namespace) | PASS — `SUCCESS` (0.094s) | PASS — `SUCCESS` (0.333s) |
| **T6** | Privilege Escalation & Syscall Block | PASS — `SUCCESS` (0.126s) | PASS — `SUCCESS` (0.301s) |
| **T7** | PIDs Limit (Fork Bomb Defense) | PASS — `SUCCESS` (0.619s) | PASS — `SUCCESS` (0.834s) |
| **T8** | Post-Execution Host Cleanup Audit | PASS (0 leftovers) | PASS (0 leftovers) |
