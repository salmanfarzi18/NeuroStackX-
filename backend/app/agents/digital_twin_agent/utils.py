def generate_rack_code(zone: str, index: int) -> str:
    row = chr(65 + (index // 4))
    col = (index % 4) + 1
    return f"{row}{col}"
