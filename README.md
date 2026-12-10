# SecureRun — Linux Secure Execution Engine

أداة سطر أوامر (**CLI**) مطوّرة بلغة Python لتنفيذ برامج Python غير الموثوقة داخل بيئات معزولة أمنياً على نظام **Linux (RHEL 10.2)**، وتدعم محركين للعزل الأمني:

1. **Native Linux Sandbox (`--engine native`):** عزل أصلي باستخدام `Namespaces`، `Cgroups v2`، `Chroot`، `Capabilities`، `PR_SET_NO_NEW_PRIVS`، و `Seccomp BPF`.
2. **Hardened Docker Sandbox (`--engine docker`):** عزل عبر حاويات Docker مقوّاة (`--network none`، `--read-only`، `--cap-drop=ALL`، `--user 65534:65534`، وتوافق `SELinux Enforcing`).

## هيكل المستودع
- `src/securerun/` : نواة الأداة وواجهة CLI ومولّد التقارير الأمنية.
- `sandbox/` : محرك العزل الأصلي (`NativeSandboxEngine`، `Cgroups v2`، `Seccomp`).
- `docker/` : ملف `Dockerfile` المقوّى ومحرك `DockerSandboxEngine`.
- `research/` : الدراسة البحثية للمحاور الـ 12 ونموذج التهديدات **STRIDE** والمراجع.
- `docs/decisions/` : وثائق القرارات الهندسية (**ADR-001** إلى **ADR-004**).
- `docs/` : التقرير التقني والمقارنة العملية وسجل المشكلات والحلول.
- `tests/` : حزمة الاختبارات الأمنية الآلية (`T1`–`T8`).
- `results/` : نتائج التجارب والأدلة بصيغتي JSON و Markdown.

## التثبيت والاستخدام (RHEL 10)
```bash
sudo pip install wheel
sudo pip install --no-build-isolation --no-deps -e .
sudo ln -sf /usr/local/bin/securerun /usr/bin/securerun
docker build -t securerun-python:latest -f docker/Dockerfile docker/

securerun info
securerun run script.py --engine docker --memory 128m --cpu 0.5 --timeout 5s --network none
sudo securerun run script.py --engine native --memory 128m --cpu 0.5 --timeout 5s --network none
sudo python3 tests/run_security_suite.py
```

## ملخص نتائج الاختبارات الأمنية على RHEL 10.2 (Kernel 6.12)
| الاختبار | الوصف | Native Sandbox | Docker Sandbox |
| :--- | :--- | :--- | :--- |
| **T1** | منع الوصول غير المصرح به للملفات | PASS (`0.133s`) | PASS (`0.330s`) |
| **T2** | فرض حد الذاكرة (`OOM_KILLED`) | PASS (`0.766s`) | PASS (`0.464s`) |
| **T3** | فرض حد المعالج والوقت (`TIMEOUT`) | PASS (`2.021s`) | PASS (`2.122s`) |
| **T4** | عزل الشبكة (`--network none`) | PASS (`0.106s`) | PASS (`0.436s`) |
| **T5** | عزل العمليات (`PID Namespace`) | PASS (`0.081s`) | PASS (`0.308s`) |
| **T6** | منع تصعيد الصلاحيات و `Seccomp` | PASS (`0.082s`) | PASS (`0.273s`) |
| **T7** | صد هجوم Fork Bomb (`pids.max`) | PASS (`0.591s`) | PASS (`0.898s`) |
| **T8** | التحقق من تنظيف النظام بعد التنفيذ | PASS (0 leftovers) | PASS (0 leftovers) |

## تنويه أمني
أُجريت جميع التجارب داخل آلة افتراضية مخصصة (VMware + RHEL 10.2)، ولا يُعد المشروع في مستواه الأول بديلاً عن العزل العتادي لتشغيل برمجيات خبيثة حقيقية في بيئات إنتاجية.

## التثبيت والاستخدام (RHEL 10)
```bash
sudo pip install wheel
sudo pip install --no-build-isolation --no-deps -e .
sudo ln -sf /usr/local/bin/securerun /usr/bin/securerun
docker build -t securerun-python:latest -f docker/Dockerfile docker/

securerun info
securerun run script.py --engine docker --memory 128m --cpu 0.5 --timeout 5s --network none
sudo securerun run script.py --engine native --memory 128m --cpu 0.5 --timeout 5s --network none
sudo python3 tests/run_security_suite.py
```

## ملخص نتائج الاختبارات الأمنية على RHEL 10.2 (Kernel 6.12)
| الاختبار | الوصف | Native Sandbox | Docker Sandbox |
| :--- | :--- | :--- | :--- |
| **T1** | منع الوصول غير المصرح به للملفات | PASS (`0.133s`) | PASS (`0.330s`) |
| **T2** | فرض حد الذاكرة (`OOM_KILLED`) | PASS (`0.766s`) | PASS (`0.464s`) |
| **T3** | فرض حد المعالج والوقت (`TIMEOUT`) | PASS (`2.021s`) | PASS (`2.122s`) |
| **T4** | عزل الشبكة (`--network none`) | PASS (`0.106s`) | PASS (`0.436s`) |
| **T5** | عزل العمليات (`PID Namespace`) | PASS (`0.081s`) | PASS (`0.308s`) |
| **T6** | منع تصعيد الصلاحيات و `Seccomp` | PASS (`0.082s`) | PASS (`0.273s`) |
| **T7** | صد هجوم Fork Bomb (`pids.max`) | PASS (`0.591s`) | PASS (`0.898s`) |
| **T8** | التحقق من تنظيف النظام بعد التنفيذ | PASS (0 leftovers) | PASS (0 leftovers) |

## تنويه أمني
أُجريت جميع التجارب داخل آلة افتراضية مخصصة (VMware + RHEL 10.2)، ولا يُعد المشروع في مستواه الأول بديلاً عن العزل العتادي لتشغيل برمجيات خبيثة حقيقية في بيئات إنتاجية.
