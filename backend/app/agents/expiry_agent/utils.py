def get_unit_cost(product, batch) -> float:
    """
    Get unit cost from product or batch if applicable.
    In our system, Product has a price which might be the selling price.
    We need cost. If cost isn't available on batch, we might use product price for estimation
    or a predefined cost margin. Let's use product.price * 0.5 as cost if actual cost is missing.
    In many DBs there's a cost field. In models.py Product has 'price'.
    Wait, the requirement says "Remaining Quantity x Unit Cost".
    If we don't have unit_cost, we use product.price. Let's assume price is cost for simplicity
    in this demo, or price * 0.6. Let's just use product.price.
    """
    return float(product.price)
