from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class Item:
    item_id: int
    report_type: str
    title: str
    category: str
    description: str
    location: str
    report_date: str
    contact_name: str
    contact_info: str
    status: str = "Open"

    def display_details(self):
        return (f"{self.report_type.title()} #{self.item_id}: {self.title} "
                f"({self.category}) at {self.location} — {self.status}")

    def __str__(self):
        return self.display_details()

@dataclass
class LostItem(Item):
    def generate_report(self):
        return f"LOST: {self.display_details()}"

@dataclass
class FoundItem(Item):
    def generate_report(self):
        return f"FOUND: {self.display_details()}"
