def normalize_value(value, min_val=0, max_val=100):
    """Normaliza un valor en un rango 0-1"""
    return (value - min_val) / (max_val - min_val)
