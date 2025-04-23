class Shield1:
    def __init__(self):
        self.name = "Shield 1"
        self.description = "A basic shield that provides minimal protection."
        self.defense = 5
        self.weight = 10
        self.durability = 100

    def block(self, damage):
        if damage > self.defense:
            damage_taken = damage - self.defense
            self.durability -= damage_taken
            return f"Blocked {self.defense} damage, took {damage_taken} damage. Durability: {self.durability}"
        else:
            return f"Blocked all damage. Durability: {self.durability}"
