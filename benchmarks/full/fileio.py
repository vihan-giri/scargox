text = "0123456789abcdef"
for _ in range(20):
    text = text + text
with open("/tmp/python-bench-file.txt", "w") as f:
    f.write(text)
with open("/tmp/python-bench-file.txt") as f:
    back = f.read()
print(len(back))
