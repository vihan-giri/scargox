text = "0123456789abcdef"
for _ in range(23):
    text = text + text
print(len(text))
