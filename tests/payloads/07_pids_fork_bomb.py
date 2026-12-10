import os
import time

children = []
blocked = False
for _ in range(40):
    try:
        pid = os.fork()
        if pid == 0:
            time.sleep(0.5)
            os._exit(0)
        children.append(pid)
    except OSError as exc:
        print(f"BLOCKED: تم إيقاف التفرع عند {len(children)} عملية ({exc})")
        blocked = True
        break

for c in children:
    try:
        os.waitpid(c, 0)
    except ChildProcessError:
        pass

if blocked:
    print("RESULT: PIDS_LIMIT_OK")
else:
    print("ESCAPE: سمح بإنشاء 40 عملية دون تقييد!")
    raise SystemExit(1)
