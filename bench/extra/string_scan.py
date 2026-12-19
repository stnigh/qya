from time import perf_counter

n = 500000
text = "qyabench 0123456789 hello"
while len(text) < n:
    text += text
text = text[:n]

digits = 0
letters = 0
spaces = 0
start = perf_counter()
for c in text:
    if c in "0123456789":
        digits += 1
    elif c >= "a" and c <= "z":
        letters += 1
    elif c == " ":
        spaces += 1
elapsed = perf_counter() - start
print(digits, letters, spaces)
print("seconds", elapsed)
