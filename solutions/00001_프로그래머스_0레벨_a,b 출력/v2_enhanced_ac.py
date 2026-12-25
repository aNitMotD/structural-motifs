import string

def validate(x):
    try:
        x = int(x)
        if not -100000 <= x <= 100000:
            raise ValueError()
        return x
    except ValueError:
        return "Error"

values = map(validate, input().split())
data = dict(zip(string.ascii_lowercase, values))

for name, value in data.items():
    print(f"{name} = {value}")
