import string

values = map(int, input().strip().split(' '))
data = dict(zip(string.ascii_lowercase, values))

for name, value in data.items():
    print(f"{name} = {value}")
