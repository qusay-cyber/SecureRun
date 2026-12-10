import os

pid = os.getpid()
visible_pids = [int(p) for p in os.listdir("/proc") if p.isdigit()]
print(f"Current PID: {pid}")
print(f"Visible PIDs in /proc: {visible_pids}")

if pid == 1 and len(visible_pids) <= 3:
    print("RESULT: PROCESS_ISOLATION_OK")
else:
    print("ESCAPE: تم رصد عمليات من النظام المضيف!")
    raise SystemExit(1)
