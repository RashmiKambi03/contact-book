"""
Contact Book (Dictionary + JSON storage)
Features:
 - Add contact
 - Update contact
 - Delete contact
 - Search contacts (by name, phone, email)
 - List all contacts
 - Save / Load contacts to JSON file

This version adds robust exception handling, uses context managers, and provides
clear error messages while preserving the original console-driven UX.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, Any, List

FILENAME = Path("contacts.json")


# -------------------- HELPERS --------------------

def _safe_read_text(path: Path) -> str:
    """Return file text or empty string on recoverable errors."""
    try:
        with path.open("r", encoding="utf-8") as fh:
            return fh.read()
    except FileNotFoundError:
        # No file yet — that's fine.
        return ""
    except PermissionError:
        print(f"Error: Permission denied reading {path}")
        return ""
    except OSError as exc:
        print(f"Error reading {path}: {exc}")
        return ""


def _safe_write_json(path: Path, data: Dict[str, Dict[str, str]]) -> bool:
    """Write JSON to disk safely. Returns True on success."""
    try:
        # Write to a temporary file then replace to avoid truncation issues
        temp = path.with_suffix(path.suffix + ".tmp")
        with temp.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        temp.replace(path)
        return True
    except PermissionError:
        print(f"Error: Permission denied writing {path}")
        return False
    except OSError as exc:
        print(f"Error writing {path}: {exc}")
        return False


def generate_id(contacts: Dict[str, Dict[str, str]]) -> str:
    if not contacts:
        return "1"
    numeric = [int(k) for k in contacts.keys() if k.isdigit()]
    if not numeric:
        return "1"
    return str(max(numeric) + 1)


def is_valid_email(email: str) -> bool:
    return bool(re.match(r"^[\w\.-]+@[\w\.-]+\.\w{2,}$", email))


def is_valid_phone(phone: str) -> bool:
    digits = re.sub(r"\D", "", phone)
    return len(digits) >= 6


# -------------------- LOAD / SAVE --------------------

def load_contacts(filename: Path = FILENAME) -> Dict[str, Dict[str, str]]:
    """Load contacts from JSON file with error handling.

    Returns an empty dict when file missing/invalid — but prints helpful messages.
    """
    text = _safe_read_text(filename)
    if not text.strip():
        return {}

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        print(f"Error: JSON decode failed for {filename}: {exc}")
        # Option: backup the invalid file for manual recovery
        try:
            backup = filename.with_suffix(filename.suffix + ".broken")
            filename.replace(backup)
            print(f"Invalid JSON moved to: {backup}")
        except OSError:
            # If backup fails, ignore and continue with empty data
            pass
        return {}

    if isinstance(data, dict):
        # Ensure every value is a dict with string fields
        out: Dict[str, Dict[str, str]] = {}
        for k, v in data.items():
            if isinstance(v, dict):
                out[str(k)] = {str(kk): str(vv) for kk, vv in v.items()}
        return out

    print(f"Warning: {filename} does not contain a JSON object at top-level. Starting fresh.")
    return {}


def save_contacts(contacts: Dict[str, Dict[str, str]], filename: Path = FILENAME) -> bool:
    """Save contacts to JSON file. Returns True on success."""
    return _safe_write_json(filename, contacts)


# -------------------- UI ACTIONS --------------------

def add_contact(contacts: Dict[str, Dict[str, str]]) -> None:
    try:
        name = input("Enter name: ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nInput cancelled.")
        return

    if name == "":
        print("Name cannot be empty.")
        return

    try:
        phone = input("Enter phone number: ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nInput cancelled.")
        return

    if phone != "" and not is_valid_phone(phone):
        print("Invalid phone number.")
        return

    try:
        email = input("Enter email (optional): ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nInput cancelled.")
        return

    if email != "" and not is_valid_email(email):
        print("Invalid email.")
        return

    cid = generate_id(contacts)
    contacts[cid] = {"name": name, "phone": phone, "email": email}

    if save_contacts(contacts):
        print(f"Contact added with id {cid}.")
    else:
        print("Failed to save contact. Your contact is stored in memory for this session only.")


def update_contact(contacts: Dict[str, Dict[str, str]]) -> None:
    try:
        cid = input("Enter contact id to update: ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nInput cancelled.")
        return

    if cid not in contacts:
        print("Contact id not found.")
        return

    contact = contacts[cid]

    print(f"Current name: {contact.get('name','')}")
    try:
        new_name = input("New name (leave empty to keep): ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nInput cancelled.")
        return

    if new_name:
        contact['name'] = new_name

    print(f"Current phone: {contact.get('phone','')}")
    try:
        new_phone = input("New phone (leave empty to keep): ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nInput cancelled.")
        return

    if new_phone:
        if not is_valid_phone(new_phone):
            print("Invalid phone number.")
            return
        contact['phone'] = new_phone

    print(f"Current email: {contact.get('email','')}")
    try:
        new_email = input("New email (leave empty to keep): ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nInput cancelled.")
        return

    if new_email:
        if not is_valid_email(new_email):
            print("Invalid email.")
            return
        contact['email'] = new_email

    contacts[cid] = contact
    if save_contacts(contacts):
        print("Contact updated.")
    else:
        print("Contact updated in memory but failed to persist to disk.")


def delete_contact(contacts: Dict[str, Dict[str, str]]) -> None:
    try:
        cid = input("Enter contact id to delete: ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nInput cancelled.")
        return

    if cid not in contacts:
        print("Contact id not found.")
        return

    try:
        confirm = input(f"Delete contact '{contacts[cid]['name']}'? (y/N): ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        print("\nInput cancelled.")
        return

    if confirm == "y":
        del contacts[cid]
        if save_contacts(contacts):
            print("Contact deleted.")
        else:
            print("Contact deleted from memory but failed to persist change to disk.")
    else:
        print("Deletion cancelled.")


def search_contacts(contacts: Dict[str, Dict[str, str]]) -> None:
    try:
        query = input("Search by name/phone/email: ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        print("\nInput cancelled.")
        return

    if query == "":
        print("Search query cannot be empty.")
        return

    results: List[tuple] = []
    for cid, c in contacts.items():
        name = c.get("name", "").lower()
        phone = c.get("phone", "").lower()
        email = c.get("email", "").lower()
        if query in name or query in phone or query in email:
            results.append((cid, c))

    if not results:
        print("No contacts found.")
        return

    print_results(results)


def list_contacts(contacts: Dict[str, Dict[str, str]]) -> None:
    if not contacts:
        print("No contacts found.")
        return

    items = sorted(contacts.items(), key=lambda x: x[1].get('name','').lower())
    print_results(items)


def print_results(results: List[tuple]) -> None:
    print("\n--- Contacts ---")
    for cid, c in results:
        print(f"ID: {cid}\tName: {c.get('name','')}\tPhone: {c.get('phone','')}\tEmail: {c.get('email','')}")
    print("----------------\n")


# -------------------- MAIN MENU --------------------

def main(filename: Path = FILENAME) -> None:
    contacts = load_contacts(filename)

    while True:
        print(
            "\nContact Book - Choose an option:\n"
            "1. Add contact\n"
            "2. Update contact\n"
            "3. Delete contact\n"
            "4. Search contacts\n"
            "5. List all contacts\n"
            "6. Export contacts to JSON file\n"
            "7. Exit\n"
        )

        try:
            choice = input("Enter choice (1–7): ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break

        if choice == "1":
            add_contact(contacts)
        elif choice == "2":
            update_contact(contacts)
        elif choice == "3":
            delete_contact(contacts)
        elif choice == "4":
            search_contacts(contacts)
        elif choice == "5":
            list_contacts(contacts)
        elif choice == "6":
            out = input("Filename to export (leave empty for contacts.json): ").strip()
            outpath = Path(out) if out else filename
            ok = save_contacts(contacts, outpath)
            print("Export saved." if ok else "Failed to export.")
        elif choice == "7":
            print("Goodbye — contacts saved (if possible).")
            break
        else:
            print("Invalid choice! Enter 1–7.")


if __name__ == "__main__":
    main()

