"""Fictional Chennai quick-commerce data for the development seed."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CatalogItem:
    sku: str
    name: str
    category: str
    price: int
    supplier: str
    rack: str
    stock: int
    reorder_point: int
    daily_sales: int
    expiry_days: int
    next_expiry: int | None = None
    next_expiry_units: int = 0
    reserved: int = 0


SUPPLIERS = {
    "dairy": ("Marina Dairy Distribution", "Ambattur, Chennai"),
    "produce": ("Koyambedu Fresh Produce Partners", "Koyambedu, Chennai"),
    "staples": ("Cauvery Staples Supply", "Thanjavur, Tamil Nadu"),
    "snacks": ("Coromandel Foods Distribution", "Guindy, Chennai"),
    "beverages": ("Bay City Beverages", "Perungudi, Chennai"),
    "home": ("Madras Household Wholesale", "Madhavaram, Chennai"),
    "frozen": ("Ice Bay Cold Chain", "Poonamallee, Chennai"),
}

STORES = (
    ("Adyar Dark Store", "Adyar, Chennai", 13.0063, 80.2574),
    ("Velachery Dark Store", "Velachery, Chennai", 12.9815, 80.2180),
    ("Anna Nagar Dark Store", "Anna Nagar, Chennai", 13.0850, 80.2101),
)

# Store index, zone type, and rack capacity. Rack codes match the workspace map.
RACKS = {
    "A1": (0, "FAST_MOVING", 200), "A2": (0, "FAST_MOVING", 240),
    "A3": (0, "FAST_MOVING", 420), "A4": (0, "FAST_MOVING", 150),
    "B1": (0, "SLOW_MOVING", 160), "B2": (0, "SLOW_MOVING", 170),
    "B3": (0, "EXPIRY", 140), "B4": (0, "EXPIRY", 160),
    "C1": (1, "PROMOTION", 160), "C2": (1, "PROMOTION", 220),
    "C3": (1, "RECEIVING", 240), "C4": (1, "RECEIVING", 240),
    "D1": (2, "DISPATCH", 240), "D2": (2, "DISPATCH", 170),
    "D3": (2, "DISPATCH", 220), "D4": (2, "DISPATCH", 180),
}

CATALOG = (
    CatalogItem("DAI-MILK-500", "Toned Milk (500 ml)", "Dairy & Eggs", 30, "dairy", "A1", 14, 30, 25, 6, 1, 8, 4),
    CatalogItem("DAI-EGGS-6", "Farm Eggs (6 Pack)", "Dairy & Eggs", 52, "dairy", "A2", 0, 16, 12, 21),
    CatalogItem("DAI-CURD-400", "Set Curd (400 g)", "Dairy & Eggs", 52, "dairy", "B3", 28, 15, 9, 12, -1, 6, 6),
    CatalogItem("DAI-PANEER-200", "Fresh Paneer (200 g)", "Dairy & Eggs", 95, "dairy", "A1", 45, 15, 7, 17, 4, 15),
    CatalogItem("DAI-BUTTER-100", "Salted Butter (100 g)", "Dairy & Eggs", 61, "dairy", "A1", 58, 18, 6, 95),
    CatalogItem("BAK-BREAD-400", "Whole Wheat Bread (400 g)", "Bakery", 52, "snacks", "B3", 37, 20, 14, 8, 1, 13),
    CatalogItem("BAK-BUN-4", "Pav Buns (4 Pack)", "Bakery", 36, "snacks", "A2", 49, 14, 7, 9, 4, 12),
    CatalogItem("BIS-JIMJAM-100", "Jim Jam Sandwich Biscuits (100 g)", "Snacks & Biscuits", 35, "snacks", "B4", 48, 25, 9, 88, 3, 12, 6),
    CatalogItem("BIS-MARIE-200", "Marie Biscuits (200 g)", "Snacks & Biscuits", 38, "snacks", "A3", 118, 30, 13, 130),
    CatalogItem("BIS-OREO-120", "Oreo Chocolate Cookies (120 g)", "Snacks & Biscuits", 45, "snacks", "A3", 95, 25, 10, 105),
    CatalogItem("SNK-LAYS-50", "Lay’s Classic Salted Chips (50 g)", "Snacks & Biscuits", 20, "snacks", "A3", 130, 45, 18, 90),
    CatalogItem("SNK-MIX-200", "Madras Mixture (200 g)", "Snacks & Biscuits", 79, "snacks", "C2", 78, 15, 6, 63),
    CatalogItem("SNK-CHOC-180", "Assorted Chocolate Gift Box (180 g)", "Snacks & Biscuits", 349, "snacks", "C2", 106, 8, 2, 102),
    CatalogItem("GRN-PONNI-5K", "Ponni Raw Rice (5 kg Bag)", "Staples", 329, "staples", "B1", 24, 30, 6, 190),
    CatalogItem("GRN-ATTA-5K", "Whole Wheat Atta (5 kg)", "Staples", 265, "staples", "B1", 88, 22, 8, 140),
    CatalogItem("GRN-TOOR-1K", "Toor Dal (1 kg)", "Staples", 162, "staples", "B2", 67, 21, 8, 182),
    CatalogItem("GRN-OIL-1L", "Sunflower Oil (1 L)", "Staples", 149, "staples", "B2", 96, 28, 11, 190),
    CatalogItem("GRN-SUGAR-1K", "White Sugar (1 kg)", "Staples", 53, "staples", "C3", 105, 28, 9, 300),
    CatalogItem("GRN-SALT-1K", "Iodised Salt (1 kg)", "Staples", 26, "staples", "C3", 120, 26, 8, 330),
    CatalogItem("GRN-RAVA-500", "Roasted Rava (500 g)", "Staples", 48, "staples", "C3", 78, 18, 4, 134),
    CatalogItem("PRO-BAN-6", "Robusta Bananas (6 Pack)", "Fresh Produce", 45, "produce", "A2", 58, 32, 19, 6, 2, 20),
    CatalogItem("PRO-TOM-500", "Tomato (500 g)", "Fresh Produce", 34, "produce", "C1", 74, 25, 16, 7, 1, 25),
    CatalogItem("PRO-ONION-1K", "Red Onion (1 kg)", "Fresh Produce", 54, "produce", "C4", 108, 35, 15, 19),
    CatalogItem("PRO-POTATO-1K", "Potato (1 kg)", "Fresh Produce", 48, "produce", "C4", 95, 27, 12, 16),
    CatalogItem("PRO-CORI-100", "Coriander Leaves (100 g)", "Fresh Produce", 21, "produce", "B3", 24, 12, 8, 4, 1, 12),
    CatalogItem("PRO-APPLE-500", "Royal Gala Apples (500 g)", "Fresh Produce", 139, "produce", "C1", 71, 19, 8, 15),
    CatalogItem("BEV-COCO-200", "Tender Coconut Water (200 ml)", "Beverages", 49, "beverages", "D1", 54, 26, 13, 100),
    CatalogItem("BEV-LIME-750", "Lime Soda (750 ml)", "Beverages", 42, "beverages", "D1", 72, 28, 16, 105),
    CatalogItem("BEV-TEA-250", "Dust Tea (250 g)", "Beverages", 132, "beverages", "D2", 61, 13, 5, 190),
    CatalogItem("BEV-COFF-200", "Filter Coffee Powder (200 g)", "Beverages", 168, "beverages", "D2", 45, 15, 5, 165),
    CatalogItem("FRZ-PEAS-500", "Frozen Green Peas (500 g)", "Frozen", 105, "frozen", "A4", 60, 16, 6, 142),
    CatalogItem("FRZ-IDLI-400", "Frozen Mini Idli (400 g)", "Frozen", 119, "frozen", "A4", 42, 14, 4, 165),
    CatalogItem("HOM-DISH-500", "Lemon Dishwash Gel (500 ml)", "Home Care", 99, "home", "D3", 76, 18, 6, 280),
    CatalogItem("HOM-DETG-1K", "Detergent Powder (1 kg)", "Home Care", 139, "home", "D3", 64, 19, 7, 320),
    CatalogItem("HOM-SOAP-4", "Bath Soap (4 Pack)", "Personal Care", 118, "home", "D4", 83, 23, 6, 330),
    CatalogItem("HOM-PASTE-150", "Toothpaste (150 g)", "Personal Care", 105, "home", "D4", 62, 20, 5, 310),
)
