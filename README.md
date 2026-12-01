================================================================================
  STOCKROOM - INVENTORY MANAGEMENT SYSTEM
================================================================================

  A simple inventory manager for tracking products and stock levels.

  Frontend   :  JavaScript, HTML, CSS            (static/index.html)
  Backend    :  FastAPI (Python)                 (main.py)
  Database   :  SQLite via built-in sqlite3      (no SQLAlchemy)


--------------------------------------------------------------------------------
  FEATURES
--------------------------------------------------------------------------------

  - Add, edit and delete products
      (SKU, name, category, supplier, price, reorder level)
  - Receive stock, issue stock, or set an exact count
  - Full stock history with running balance
  - Dashboard: products, units on hand, stock value, items to reorder
  - Search and "low stock only" filter
  - Light and dark mode


--------------------------------------------------------------------------------
  PROJECT STRUCTURE
--------------------------------------------------------------------------------

  inventory-management/
  |-- main.py              FastAPI app + sqlite3 data layer
  |-- requirements.txt     Python dependencies
  |-- README.txt           This file
  |-- .gitignore           Files Git should skip
  `-- static/
      `-- index.html       Frontend (HTML, CSS, JavaScript)


--------------------------------------------------------------------------------
  HOW TO RUN (WINDOWS)
--------------------------------------------------------------------------------

  1.  Clone the repository

        git clone https://github.com/<your-username>/inventory-management.git
        cd inventory-management

  2.  Create and activate a virtual environment

        python -m venv .venv
        .venv\Scripts\activate

  3.  Install dependencies

        pip install -r requirements.txt

  4.  Start the server

        python main.py

  5.  Open in your browser

        App        :  http://127.0.0.1:8000
        API docs   :  http://127.0.0.1:8000/docs

  The database file (inventory.db) is created automatically on first run.

  macOS / Linux: use "source .venv/bin/activate" in step 2.


--------------------------------------------------------------------------------
  API ENDPOINTS
--------------------------------------------------------------------------------

  METHOD    ENDPOINT                        PURPOSE
  ------    ----------------------------    ------------------------------
  GET       /api/stats                      Dashboard totals
  GET       /api/products                   List products
                                            (?search=  ?low_stock=true)
  POST      /api/products                   Create a product
  PUT       /api/products/{id}              Update product details
  DELETE    /api/products/{id}              Delete a product
  POST      /api/products/{id}/stock        Receive / issue / set stock
  GET       /api/movements                  Stock history
                                            (?product_id=  ?limit=)


--------------------------------------------------------------------------------
  STOCK ACTIONS  (POST /api/products/{id}/stock)
--------------------------------------------------------------------------------

  TYPE      EFFECT                          EXAMPLE BODY
  ------    ----------------------------    ------------------------------
  IN        Adds to current quantity        {"type":"IN","quantity":15}
  OUT       Subtracts (cannot go below 0)   {"type":"OUT","quantity":4}
  ADJUST    Sets an exact count             {"type":"ADJUST","quantity":9}


--------------------------------------------------------------------------------
  NOTES
--------------------------------------------------------------------------------

  - Quantity changes only through the stock endpoint, so the history
    always matches what is on hand.
  - If Windows blocks pydantic_core, install the older pure-Python version:

        pip install "fastapi<0.100" "pydantic<2" uvicorn

================================================================================
