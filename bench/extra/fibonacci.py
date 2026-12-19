from time import perf_counter

n = 25


def fib(x):
    if x <= 1:
        return x
    return fib(x - 1) + fib(x - 2)


start = perf_counter()
result = fib(n)
elapsed = perf_counter() - start
print(result)
print("seconds", elapsed)
