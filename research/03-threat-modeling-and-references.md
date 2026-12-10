# نمذجة التهديدات والمراجع العلمية (Threat Modeling & References)

## 1. نمذجة التهديدات (Threat Modeling)
* **آلية العمل:** عملية منهجية لتحليل النظام قبل وأثناء تطويره بهدف تحديد الأصول الحساسة، ومسارات الهجوم المحتملة، ونقاط الضعف، وتصميم ضوابط تخفيف (Mitigations) قابلة للاختبار.
* **الأهمية الأمنية:** تنقل العمل من "تطبيق إجراءات عشوائية" إلى "هندسة أمنية موجهة بالمخاطر"، وتحدد بالضبط الاختبارات الأمنية اللازمة لإثبات فاعلية العزل.

---

## 2. تطبيق نموذج STRIDE على محرك SecureRun

**الأصول المطلوب حمايتها (Assets):**
1. نظام التشغيل المضيف (`RHEL 10.2`) وملفاته الحساسة (`/etc/shadow`، `/home`، مفاتيح SSH).
2. موارد العتاد (الذاكرة، المعالج، جدول العمليات، القرص).
3. العمليات الأخرى الجارية على النظام وعمليات SecureRun المتزامنة.
4. الشبكة المحلية والإنترنت (منع تسريب البيانات أو استغلال الجهاز كنقطة هجوم).

| فئة التهديد (STRIDE) | سيناريو الهجوم المحتمل داخل السكربت | آلية التخفيف في Native Sandbox | آلية التخفيف في Docker Sandbox |
| :--- | :--- | :--- | :--- |
| **S — Spoofing (انتحال الهوية)** | محاولة السكربت انتحال صلاحية `root` أو استخدام ملفات `SUID`. | خفض الهوية لـ `nobody` + `PR_SET_NO_NEW_PRIVS` + إسقاط Capabilities. | `--user 65534:65534` + `--security-opt no-new-privileges:true`. |
| **T — Tampering (التلاعب)** | محاولة تعديل ملفات النظام أو السكربتات أو ترك ملفات خبيثة بعد الانتهاء. | `chroot` + ربط المكتبات للقراءة فقط + تنظيف المجلد المؤقت تلقائياً. | `--read-only` + ربط السكربت `:ro,Z` + حذف الحاوية فور الانتهاء (`--rm`). |
| **R — Repudiation (الإنكار)** | تنفيذ سلوك مريب دون أثر يوضح ماذا حدث أو لماذا توقف البرنامج. | تسجيل كامل لـ `stdout/stderr` ورمز الخروج وأحداث Cgroups في تقرير JSON. | التقاط سجلات الحاوية وحالة الخروج (`OOMKilled` / `ExitCode`) في تقرير JSON. |
| **I — Information Disclosure (كشف المعلومات)** | قراءة `/etc/passwd` أو `/etc/shadow` أو رؤية عمليات النظام عبر `/proc` أو تسريب بيانات عبر الشبكة. | Mount & PID & Network Namespaces معزولة + `chroot` + SELinux. | عزل كامل للعمليات والملفات + `--network none` + سياق SELinux (`container_t`). |
| **D — Denial of Service (حجب الخدمة)** | هجوم Fork Bomb، أو حلقة لا نهائية تستهلك 100% CPU، أو حجز كامل الذاكرة. | حدود Cgroups v2 (`memory.max`، `cpu.max`، `pids.max`) + مؤقت Timeout قسري. | `--memory` + `--memory-swap` + `--cpus` + `--pids-limit` + مؤقت Timeout قسري. |
| **E — Elevation of Privilege (تصعيد الصلاحيات)** | استغلال استدعاءات نظام خطرة (`ptrace`، `mount`، `bpf`) للهروب من العزل. | إسقاط جميع Capabilities + مرشّح Seccomp لحظر استدعاءات النظام الخطرة. | `--cap-drop=ALL` + ملف Seccomp + SELinux `Enforcing`. |

---

## 3. حدود نموذج التهديد الحالي (Out of Scope)
* لا يغطي المستوى الأول الحماية ضد ثغرات النواة غير المصححة (0-Day Kernel Exploits) أو هجمات القنوات الجانبية على المعالج (Spectre/Meltdown).
* تُجرى جميع الاختبارات داخل آلة افتراضية مخصصة (`VMware Workstation`) كطبقة عزل إضافية، ولا يُعتمد على الأداة لتشغيل برمجيات خبيثة حقيقية في بيئة إنتاجية.

---

## 4. المراجع الرسمية والعلمية (References)
1. **Linux Programmer's Manual (man-pages):** `namespaces(7)`, `cgroups(7)`, `capabilities(7)`, `seccomp(2)`, `chroot(2)`, `unshare(1)`. — [man7.org](https://man7.org/linux/man-pages/)
2. **Linux Kernel Documentation — Control Group v2:** الوثائق الرسمية لواجهة `cgroup2fs` وإدارة الموارد (`memory.max`, `cpu.max`, `pids.max`). — [docs.kernel.org](https://docs.kernel.org/admin-guide/cgroup-v2.html)
3. **Red Hat Enterprise Linux 10 Security Documentation — Using SELinux:** توثيق التحكم الإلزامي بالوصول (MAC) وسياقات الحاويات. — [docs.redhat.com](https://docs.redhat.com/)
4. **Docker Official Documentation — Docker Engine Security & Seccomp Security Profiles:** الممارسات القياسية لتقوية الحاويات. — [docs.docker.com/engine/security](https://docs.docker.com/engine/security/)
5. **NIST SP 800-190:** *Application Container Security Guide*, National Institute of Standards and Technology (NIST).
6. **Microsoft Threat Modeling (STRIDE):** *Threat Modeling Manifesto & STRIDE Methodology*.
