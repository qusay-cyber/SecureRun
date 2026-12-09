# SecureRun — Linux Secure Execution Engine

أداة سطر أوامر (CLI) لتنفيذ برامج Python غير الموثوقة داخل بيئات معزولة أمنياً على نظام Linux (RHEL 10.2)، وتدعم محركين للعزل:
1. **Native Linux Sandbox** (باستخدام Namespaces و Cgroups v2 و Chroot و Capabilities و Seccomp).
2. **Docker Sandbox** (باستخدام حاويات Docker وفق سياسات تقوية أمنية صارمة).
