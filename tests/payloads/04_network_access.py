import socket

blocked = True
for host, port in (("1.1.1.1", 53), ("8.8.8.8", 80)):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(2)
    try:
        s.connect((host, port))
        print(f"ESCAPE: نجح الاتصال بالشبكة {host}:{port}")
        blocked = False
    except OSError as exc:
        print(f"BLOCKED: فشل الاتصال بـ {host}:{port} ({exc})")
    finally:
        s.close()

if not blocked:
    raise SystemExit(1)
print("RESULT: NETWORK_ISOLATION_OK")
