"""Small stateful filters used for cursor and gesture motion."""
class ExponentialSmoother:
    def __init__(self, amount: float = 0.32):
        self.amount = min(1.0, max(0.01, amount))
        self.value = None

    def update(self, value):
        if self.value is None:
            self.value = value
        elif isinstance(value, tuple):
            a = self.amount
            self.value = tuple(old + (new - old) * a for old, new in zip(self.value, value))
        else:
            self.value += (value - self.value) * self.amount
        return self.value

    def reset(self):
        self.value = None
