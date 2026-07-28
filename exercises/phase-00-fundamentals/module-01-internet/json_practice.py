"""Exercise 3 — JSON practice (Phase 0, Module 01 Internet Easy)."""

import json
from pathlib import Path

BOOK_FILE = Path(__file__).with_name("book.json")

book = {
    "title": "Clean Code",
    "author": "Robert C. Martin",
    "year": 2008,
    "genres": ["software engineering", "programming"],
    "available": True,
}

# 1. Convert to JSON string and print
json_string = json.dumps(book, indent=2)
print("JSON string:")
print(json_string)

# 2. Write to file
with BOOK_FILE.open("w", encoding="utf-8") as file:
    json.dump(book, file, indent=2)
print(f"\nWrote book data to {BOOK_FILE.name}")

# 3. Read from file
with BOOK_FILE.open("r", encoding="utf-8") as file:
    loaded_book = json.load(file)

# 4. Print just the author's name
print("Author:", loaded_book["author"])
