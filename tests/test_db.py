import os
import sys

# Ensure project root is in sys.path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from src.database import init_db, is_checked, mark_checked

def test_db_operations():
    # Remove existing test DB if any
    db_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "search_state.db")
    if os.path.exists(db_file):
        os.remove(db_file)
        
    init_db()
    assert not is_checked("test_source", "123")
    mark_checked("test_source", "123", "http://example.com", False, "NONE", "test reason")
    assert is_checked("test_source", "123")
    print("Database verification tests passed successfully!")

if __name__ == "__main__":
    test_db_operations()
