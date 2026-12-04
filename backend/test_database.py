
from backend.database import test_connection


if __name__ == "__main__":
    try:
        result = test_connection()

        print("DATABASE CONNECTION SUCCESSFUL!")
        print("Database:", result["database"])
        print("User:", result["user"])
        print("PostgreSQL version:", result["version"])

    except Exception as error:
        print("DATABASE CONNECTION FAILED!")
        print("Error:", error)
