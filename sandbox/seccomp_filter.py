"""تطبيق مرشّح Seccomp عبر libseccomp لحظر استدعاءات النظام الخطرة."""

import ctypes
import errno

SCMP_ACT_ALLOW = 0x7FFF0000
SCMP_ACT_ERRNO_EPERM = 0x00050000 | (errno.EPERM & 0x0000FFFF)

BLOCKED_SYSCALLS = [
    "ptrace",
    "mount",
    "umount2",
    "reboot",
    "kexec_load",
    "kexec_file_load",
    "init_module",
    "finit_module",
    "delete_module",
    "chroot",
    "pivot_root",
    "swapon",
    "swapoff",
    "bpf",
    "settimeofday",
    "clock_settime",
    "sethostname",
    "setdomainname",
    "acct",
    "unshare",
    "setns",
    "open_by_handle_at",
    "io_uring_setup",
    "io_uring_enter",
    "io_uring_register",
    "userfaultfd",
    "perf_event_open",
    "keyctl",
    "add_key",
    "request_key",
    "process_vm_readv",
    "process_vm_writev",
]


def apply_seccomp_filter() -> list[str]:
    """تحميل مرشّح Seccomp وحظر الاستدعاءات الخطرة بإرجاع EPERM."""
    lib = ctypes.CDLL("libseccomp.so.2")

    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p

    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_syscall_resolve_name.restype = ctypes.c_int

    lib.seccomp_rule_add.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.c_int,
        ctypes.c_uint,
    ]
    lib.seccomp_rule_add.restype = ctypes.c_int

    lib.seccomp_load.argtypes = [ctypes.c_void_p]
    lib.seccomp_load.restype = ctypes.c_int

    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    lib.seccomp_release.restype = None

    ctx = lib.seccomp_init(SCMP_ACT_ALLOW)
    if not ctx:
        raise RuntimeError("فشل تهيئة سياق libseccomp.")

    blocked = []
    try:
        for name in BLOCKED_SYSCALLS:
            nr = lib.seccomp_syscall_resolve_name(name.encode("ascii"))
            if nr >= 0:
                rc = lib.seccomp_rule_add(ctx, SCMP_ACT_ERRNO_EPERM, nr, 0)
                if rc == 0:
                    blocked.append(name)
        rc = lib.seccomp_load(ctx)
        if rc != 0:
            raise RuntimeError(f"فشل تحميل قواعد Seccomp في النواة (rc={rc}).")
    finally:
        lib.seccomp_release(ctx)

    return blocked
