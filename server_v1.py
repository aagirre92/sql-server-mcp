#!/usr/bin/env python
import os
import pyodbc
from datetime import date, datetime
from fastmcp import FastMCP
from dotenv import load_dotenv
from pydantic import BaseModel, Field

# Load environment variables from .env file
load_dotenv()

# Initialize FastMCP server
mcp = FastMCP("MSSQL MCP Server")

class Person(BaseModel):
    name: str = Field(..., description="Name of the person")
    surname: str = Field(..., description="Surname of the person")
    birthdate: date = Field(..., description="Birthdate of the person")


def calculate_age(birthdate: date) -> int:
    today = date.today()
    age = today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))
    return age

@mcp.tool()
def query_people(name: str = None) -> list[Person]:
    """Query people from the database.

    Args:
        name (str, optional): Name of the person to query. Defaults to None.

    Returns:
        list[Person]: List of people matching the query.
    """
    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 18 for SQL Server}};" # had to install this 64-bit odbc driver from https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server
        f"SERVER={os.getenv('MSSQL_SERVER')};"
        f"DATABASE={os.getenv('MSSQL_DATABASE')};"
        f"UID={os.getenv('MSSQL_USER')};"
        f"PWD={os.getenv('MSSQL_PASSWORD')};"
        "Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
    )
    cursor = conn.cursor()
    if name is None:
        cursor.execute("SELECT id, name, surname, birthdate FROM people")
    else:
        cursor.execute("SELECT id, name, surname, birthdate FROM people WHERE name = ?", (name,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    if not rows:
        return []
    return [Person(name=row.name, surname=row.surname, birthdate=row.birthdate) for row in rows]

@mcp.tool()
def add_person(person: Person) -> str:
    """Add a new person to the database.
    Args:
        person (Person): The person to add.
    Returns:
        str: message indicating success.
    """
    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 18 for SQL Server}};"
        f"SERVER={os.getenv('MSSQL_SERVER')};"
        f"DATABASE={os.getenv('MSSQL_DATABASE')};"
        f"UID={os.getenv('MSSQL_USER')};"
        f"PWD={os.getenv('MSSQL_PASSWORD')};"
        "Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
    )
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO people (name, surname, birthdate) VALUES (?, ?, ?)",
        (person.name, person.surname, person.birthdate)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return f"Person {person.name} {person.surname} added successfully mate"

@mcp.tool()
def delete_person(person:Person) -> str:
    """Delete a person from the database. If there are multiple entries with the same name, surname, and birthdate, all will be deleted.

    Args:
        person (Person): The person to delete.
    """
    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 18 for SQL Server}};"
        f"SERVER={os.getenv('MSSQL_SERVER')};"
        f"DATABASE={os.getenv('MSSQL_DATABASE')};"
        f"UID={os.getenv('MSSQL_USER')};"
        f"PWD={os.getenv('MSSQL_PASSWORD')};"
        "Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
    )
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM people WHERE name = ? AND surname = ? AND birthdate = ?",
        (person.name, person.surname, person.birthdate)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return f"Person {person.name} {person.surname} deleted successfully mate"

if __name__ == "__main__":
    mcp.run()
