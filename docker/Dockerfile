# صورة Python خفيفة ومقوّاة أمنياً لمحرك SecureRun Docker Sandbox
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/tmp \
    TMPDIR=/tmp

# إنشاء مجلد عمل للقراءة فقط وتعيين المستخدم الافتراضي إلى nobody (65534)
RUN mkdir -p /workspace && chmod 555 /workspace

WORKDIR /workspace
USER 65534:65534

ENTRYPOINT ["python3", "-I"]
