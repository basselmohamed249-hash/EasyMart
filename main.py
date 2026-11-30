from database import initialize_database
from gui import EasyMart


if __name__ == "__main__":
    initialize_database()
    app = EasyMart()
    app.mainloop()
