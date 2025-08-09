#!/usr/bin/env python
# THIS IS THE ACTUAL CODE FOR THE SERVER
# It is a FastMCP server that connects to a SQL Server database
# and provides tools to query, add, and delete people from the database.
import os
import pyodbc
from datetime import date
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from fastmcp import FastMCP, Context
from dotenv import load_dotenv
from pydantic import BaseModel, Field

# Load environment variables from .env file
load_dotenv()

# Database connection class
class DatabaseConnection:
    """Database connection manager for SQL Server."""
    
    def __init__(self):
        self.connection = None
    
    async def connect(self) -> "DatabaseConnection":
        """Connect to SQL Server database."""
        self.connection = pyodbc.connect(
            f"DRIVER={{ODBC Driver 18 for SQL Server}};"
            f"SERVER={os.getenv('MSSQL_SERVER')};"
            f"DATABASE={os.getenv('MSSQL_DATABASE')};"
            f"UID={os.getenv('MSSQL_USER')};"
            f"PWD={os.getenv('MSSQL_PASSWORD')};"
            "Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
        )
        return self
    
    async def disconnect(self) -> None:
        """Disconnect from database."""
        if self.connection:
            self.connection.close()
    
    def get_cursor(self):
        """Get a cursor for database operations."""
        return self.connection.cursor()


@dataclass
class AppContext:
    """Application context with typed dependencies."""
    db: DatabaseConnection


@asynccontextmanager
async def app_lifespan(server: FastMCP) -> AsyncIterator[AppContext]:
    """Manage application lifecycle with type-safe context."""
    # Initialize on startup
    db = await DatabaseConnection().connect()
    try:
        yield AppContext(db=db)
    finally:
        # Cleanup on shutdown
        await db.disconnect()


# Initialize FastMCP server with lifespan
mcp = FastMCP("MSSQL MCP Server", lifespan=app_lifespan)

class Person(BaseModel):
    name: str = Field(..., description="Name of the person")
    surname: str = Field(..., description="Surname of the person")
    birthdate: date = Field(..., description="Birthdate of the person")


def calculate_age(birthdate: date) -> int:
    today = date.today()
    age = today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))
    return age

@mcp.tool()
def query_people(ctx: Context, name: str = None) -> list[Person]:
    """Query people from the database.

    Args:
        ctx (Context): FastMCP context containing database connection.
        name (str, optional): Name of the person to query. Defaults to None.

    Returns:
        list[Person]: List of people matching the query.
    """
    db = ctx.request_context.lifespan_context.db
    cursor = db.get_cursor()
    
    if name is None:
        cursor.execute("SELECT id, name, surname, birthdate FROM people")
    else:
        cursor.execute("SELECT id, name, surname, birthdate FROM people WHERE name = ?", (name,))
    
    rows = cursor.fetchall()
    cursor.close()
    
    if not rows:
        return []
    return [Person(name=row.name, surname=row.surname, birthdate=row.birthdate) for row in rows]

@mcp.tool()
def add_person(ctx: Context, person: Person) -> str:
    """Add a new person to the database.
    
    Args:
        ctx (Context): FastMCP context containing database connection.
        person (Person): The person to add.
        
    Returns:
        str: message indicating success.
    """
    db = ctx.request_context.lifespan_context.db
    cursor = db.get_cursor()
    
    cursor.execute(
        "INSERT INTO people (name, surname, birthdate) VALUES (?, ?, ?)",
        (person.name, person.surname, person.birthdate)
    )
    db.connection.commit()
    cursor.close()
    
    return f"Person {person.name} {person.surname} added successfully mate"

@mcp.tool()
def delete_person(ctx: Context, person: Person) -> str:
    """Delete a person from the database. If there are multiple entries with the same name, surname, and birthdate, all will be deleted.

    Args:
        ctx (Context): FastMCP context containing database connection.
        person (Person): The person to delete.
        
    Returns:
        str: message indicating success.
    """
    db = ctx.request_context.lifespan_context.db
    cursor = db.get_cursor()
    
    cursor.execute(
        "DELETE FROM people WHERE name = ? AND surname = ? AND birthdate = ?",
        (person.name, person.surname, person.birthdate)
    )
    db.connection.commit()
    cursor.close()
    
    return f"Person {person.name} {person.surname} deleted successfully mate"

if __name__ == "__main__":
    mcp.run()
