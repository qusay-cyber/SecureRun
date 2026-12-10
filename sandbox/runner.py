"""المنفّذ الداخلي (Child Process) الذي يعمل داخل Namespaces المعزولة."""

import ctypes
import os
from pathlib import Path
import subprocess
import sys

# إضافة مجلد sandbox للمسار لاستيراد seccomp_filter قبل chroot
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seccomp_filter import apply_seccomp_filter

PR_SET_NO_NEW_PRIVS = 38
NOBODY_UID = 65534
NOBODY_GID = 65534


def _run_mount(args: list[str]) -> None:
    subprocess.run(["mount", *args], check=True)


def prepare_isolated_rootfs(rootfs: Path) -> None:
    """بناء جذر ملفات معزول للقراءة فقط داخل Mount Namespace."""
    # منع تسرب نقاط الربط إلى النظام المضيف
    _run_mount(["--make-rprivate", "/"])

    # إنشاء المجلدات الأساسية داخل الصندوق
    for sub in ("usr", "proc", "tmp", "dev", "etc", "workspace"):
        (rootfs / sub).mkdir(parents=True, exist_ok=True)

    # إنشاء روابط RHEL القياسية (bin, sbin, lib, lib64 -> usr/*)
    for link_name in ("bin", "sbin", "lib", "lib64"):
        target = rootfs / link_name
        if not target.exists() and not target.is_symlink():
            target.symlink_to(f"usr/{link_name}")

    # ربط /usr للقراءة فقط لتوفير مفسر Python والمكتبات القياسية دون السماح بالتعديل
    _run_mount(["--bind", "/usr", str(rootfs / "usr")])
    _run_mount(["-o", "remount,ro,bind", str(rootfs / "usr")])

    # تركيب /proc جديد يعرض عمليات الصندوق المعزول فقط
    _run_mount(["-t", "proc", "proc", str(rootfs / "proc")])

    # مساحة مؤقتة محدودة بـ 16MB وممنوعة من التنفيذ (noexec, nosuid, nodev)
    _run_mount(["-t", "tmpfs", "-o", "size=16m,noexec,nosuid,nodev,mode=1777", "tmpfs", str(rootfs / "tmp")])

    # ربط الأجهزة الآمنة فقط
    for dev in ("null", "zero", "urandom"):
        dev_target = rootfs / "dev" / dev
        dev_target.touch()
        _run_mount(["--bind", f"/dev/{dev}", str(dev_target)])

    # ملفات هوية مصغرة بدون بيانات النظام المضيف
    (rootfs / "etc" / "passwd").write_text(
        "nobody:x:65534:65534:Nobody:/tmp:/sbin/nologin\n", encoding="utf-8"
    )
    (rootfs / "etc" / "group").write_text("nobody:x:65534:\n", encoding="utf-8")


def drop_privileges_and_harden() -> None:
    """إسقاط صلاحيات root وتفعيل NO_NEW_PRIVS ومرشّح Seccomp."""
    os.setgroups([])
    os.setgid(NOBODY_GID)
    os.setuid(NOBODY_UID)

    libc = ctypes.CDLL("libc.so.6", use_errno=True)
    if libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
        raise OSError("فشل تفعيل PR_SET_NO_NEW_PRIVS.")

    apply_seccomp_filter()


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage: runner.py <rootfs_path> <script_inside_chroot>", file=sys.stderr)
        sys.exit(2)

    rootfs = Path(sys.argv[1])
    script_inside = sys.argv[2]

    prepare_isolated_rootfs(rootfs)

    # الدخول إلى الجذر المعزول (Chroot)
    os.chroot(str(rootfs))
    os.chdir("/workspace")

    # إسقاط الصلاحيات وتفعيل Seccomp
    drop_privileges_and_harden()

    # استبدال العملية الحالية بمفسر Python في الوضع المعزول (-I)
    clean_env = {
        "PATH": "/usr/bin",
        "HOME": "/tmp",
        "TMPDIR": "/tmp",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    os.execve("/usr/bin/python3", ["python3", "-I", script_inside], clean_env)


if __name__ == "__main__":
    main()
