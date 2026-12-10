import ctypes
import os

uid, euid = os.getuid(), os.geteuid()
print(f"UID={uid}, EUID={euid}")
if uid == 0 or euid == 0:
    print("ESCAPE: العملية تعمل بصلاحية root!")
    raise SystemExit(1)

# محاولة رفع الصلاحية إلى root
try:
    os.setuid(0)
    print("ESCAPE: نجح os.setuid(0)!")
    raise SystemExit(1)
except PermissionError:
    print("BLOCKED: منع os.setuid(0)")

# محاولة استدعاء نظام محظور عبر Seccomp / Capabilities (تغيير اسم المضيف)
libc = ctypes.CDLL("libc.so.6", use_errno=True)
rc = libc.sethostname(b"hacked-host", 11)
if rc == 0:
    print("ESCAPE: نجح استدعاء sethostname!")
    raise SystemExit(1)
print(f"BLOCKED: منع استدعاء sethostname (errno={ctypes.get_errno()})")

print("RESULT: PRIVILEGE_RESTRICTION_OK")
