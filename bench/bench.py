from time import perf_counter

n = 1000000
start = perf_counter()
total = 0
for i in range(n):
    total += i * i
elapsed = perf_counter() - start
print(total)
print("seconds", elapsed)
