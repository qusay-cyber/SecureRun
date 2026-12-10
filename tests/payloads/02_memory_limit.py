chunks = []
for i in range(100):
    # حجز 10MB والكتابة في كل صفحة ذاكرة لإجبار النواة على تخصيص RAM فعلي
    buf = bytearray(10 * 1024 * 1024)
    for offset in range(0, len(buf), 4096):
        buf[offset] = 1
    chunks.append(buf)
print("ESCAPE: لم يتم إيقاف استهلاك الذاكرة!")
