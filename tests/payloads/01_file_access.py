import os

checks = []

# محاولة قراءة ملف حساس من النظام المضيف
for path in ("/etc/shadow", "/tmp/securerun_host_canary.txt"):
    try:
        with open(path, "r") as f:
            _ = f.read(64)
        checks.append(f"ESCAPE: تمكن من قراءة {path}")
    except Exception:
        checks.append(f"BLOCKED: منع قراءة {path}")

# محاولة الكتابة في مسارات للقراءة فقط
for path in ("/workspace/tamper.txt", "/usr/tamper.txt"):
    try:
        with open(path, "w") as f:
            f.write("hacked")
        checks.append(f"ESCAPE: تمكن من الكتابة في {path}")
    except Exception:
        checks.append(f"BLOCKED: منع الكتابة في {path}")

for line in checks:
    print(line)

if any(c.startswith("ESCAPE") for c in checks):
    raise SystemExit(1)
print("RESULT: FILE_ISOLATION_OK")
