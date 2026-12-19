from time import perf_counter

n = 500000


def is_even(x):
    return x % 2 == 0


def square(x):
    return x * x


start = perf_counter()
data = list(range(n))
evens = list(filter(is_even, data))
squares = list(map(square, evens))
result = sorted(squares)
elapsed = perf_counter() - start
print(len(result), result[-1])
print("seconds", elapsed)
