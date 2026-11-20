# Local static catalog of 30 common products mapped by barcodes.
# In a real system, this would call an external API like UPC Database.

BARCODE_CATALOG = {
    "1000000000001": {"barcode": "1000000000001", "product": "Oreo", "brand": "Nabisco", "category": "Snacks", "weight": "120g"},
    "1000000000002": {"barcode": "1000000000002", "product": "Rice", "brand": "Uncle Ben's", "category": "Grains", "weight": "1kg"},
    "1000000000003": {"barcode": "1000000000003", "product": "Chocolate", "brand": "Cadbury", "category": "Confectionery", "weight": "200g"},
    "1000000000004": {"barcode": "1000000000004", "product": "Coffee", "brand": "Nescafe", "category": "Beverages", "weight": "500g"},
    "1000000000005": {"barcode": "1000000000005", "product": "Tea", "brand": "Lipton", "category": "Beverages", "weight": "250g"},
    "1000000000006": {"barcode": "1000000000006", "product": "Milk", "brand": "Nestle", "category": "Dairy", "weight": "1L"},
    "1000000000007": {"barcode": "1000000000007", "product": "Sugar", "brand": "Domino", "category": "Pantry", "weight": "1kg"},
    "1000000000008": {"barcode": "1000000000008", "product": "Salt", "brand": "Morton", "category": "Pantry", "weight": "500g"},
    "1000000000009": {"barcode": "1000000000009", "product": "Soap", "brand": "Dove", "category": "Personal Care", "weight": "100g"},
    "1000000000010": {"barcode": "1000000000010", "product": "Shampoo", "brand": "Head & Shoulders", "category": "Personal Care", "weight": "400ml"},
    "1000000000011": {"barcode": "1000000000011", "product": "Oil", "brand": "Crisco", "category": "Pantry", "weight": "1L"},
    "1000000000012": {"barcode": "1000000000012", "product": "Soft Drinks", "brand": "Coca-Cola", "category": "Beverages", "weight": "2L"},
    "1000000000013": {"barcode": "1000000000013", "product": "Biscuits", "brand": "Parle-G", "category": "Snacks", "weight": "80g"},
    "1000000000014": {"barcode": "1000000000014", "product": "Noodles", "brand": "Maggi", "category": "Meals", "weight": "70g"},
    "1000000000015": {"barcode": "1000000000015", "product": "Flour", "brand": "Pillsbury", "category": "Pantry", "weight": "1kg"},
    "1000000000016": {"barcode": "1000000000016", "product": "Detergent", "brand": "Tide", "category": "Cleaning", "weight": "2kg"},
    "1000000000017": {"barcode": "1000000000017", "product": "Juice", "brand": "Tropicana", "category": "Beverages", "weight": "1L"},
    "1000000000018": {"barcode": "1000000000018", "product": "Butter", "brand": "Amul", "category": "Dairy", "weight": "100g"},
    "1000000000019": {"barcode": "1000000000019", "product": "Cheese", "brand": "Kraft", "category": "Dairy", "weight": "200g"},
    "1000000000020": {"barcode": "1000000000020", "product": "Cookies", "brand": "Good Day", "category": "Snacks", "weight": "150g"},
    "1000000000021": {"barcode": "1000000000021", "product": "Pasta", "brand": "Barilla", "category": "Meals", "weight": "500g"},
    "1000000000022": {"barcode": "1000000000022", "product": "Chips", "brand": "Lay's", "category": "Snacks", "weight": "50g"},
    "1000000000023": {"barcode": "1000000000023", "product": "Energy Drink", "brand": "Red Bull", "category": "Beverages", "weight": "250ml"},
    "1000000000024": {"barcode": "1000000000024", "product": "Jam", "brand": "Kissan", "category": "Pantry", "weight": "500g"},
    "1000000000025": {"barcode": "1000000000025", "product": "Honey", "brand": "Dabur", "category": "Pantry", "weight": "250g"},
    "1000000000026": {"barcode": "1000000000026", "product": "Ketchup", "brand": "Heinz", "category": "Pantry", "weight": "500g"},
    "1000000000027": {"barcode": "1000000000027", "product": "Toothpaste", "brand": "Colgate", "category": "Personal Care", "weight": "150g"},
    "1000000000028": {"barcode": "1000000000028", "product": "Face Wash", "brand": "Himalaya", "category": "Personal Care", "weight": "100ml"},
    "1000000000029": {"barcode": "1000000000029", "product": "Body Wash", "brand": "Nivea", "category": "Personal Care", "weight": "250ml"},
    "1000000000030": {"barcode": "1000000000030", "product": "Rice Flour", "brand": "Bob's Red Mill", "category": "Pantry", "weight": "500g"}
}

def lookup_barcode(barcode: str):
    return BARCODE_CATALOG.get(barcode)
