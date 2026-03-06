from datetime import date
import sqlite3
import os
import json

class AccountDbConnector:
    HOLDING_TABLE = 'sa_growth_stocks'
    HOLDING_TABLE_SCHEMA =  f"""
      CREATE TABLE IF NOT EXISTS {HOLDING_TABLE} (
      date TEXT PRIMARY KEY,
      holdings TEXT NOT NULL
    )
    """

    def __init__(self, db_file):
        self.db_file = db_file
        self.connect()

    def connect(self):
        self.conn = sqlite3.connect(self.db_file)
        self.cursor = self.conn.cursor()
        self.cursor.execute(self.HOLDING_TABLE_SCHEMA)
        self.conn.commit()
       
    def close(self):
        self.conn.close()

    def store_holdings(self, date_str, holdings):
        self.cursor.execute(f"REPLACE INTO {self.HOLDING_TABLE} (date, holdings) VALUES (?, ?)", (date_str, holdings))
        self.conn.commit()
     
    def retrieve_holdings(self, date_str):
        self.cursor.execute(f"SELECT holdings FROM {self.HOLDING_TABLE} WHERE date = ?", (date_str,))
        result = self.cursor.fetchone()
        return self.parse_holdings(result[0]) if result else None

    def retrieve_latest_holdings(self):
        self.cursor.execute(f"SELECT holdings FROM {self.HOLDING_TABLE} ORDER BY date DESC LIMIT 1")
        result = self.cursor.fetchone()
        return self.parse_holdings(result[0]) if result else None

    def retrieve_all(self):
        self.cursor.execute(f"SELECT date, holdings FROM {self.HOLDING_TABLE}")
        results = self.cursor.fetchall()
        all_holdings = {}
        for result in results:
            all_holdings[result[0]] = self.parse_holdings(result[1])   
        return all_holdings 

    def parse_holdings(self, holdings_str):
        try:
          holdings_obj = json.loads(holdings_str)
          return holdings_obj
        except json.JSONDecodeError as e:
          print(f"Error parsing JSON string: {e}")
          return None

class FinanceDbConnector:
    """
    Handles storage for the personal finance app: Assets, Liabilities, and Settings.
    """
    def __init__(self, db_file):
        self.db_file = db_file
        self.connect()

    def connect(self):
        self.conn = sqlite3.connect(self.db_file)
        self.conn.row_factory = sqlite3.Row
        self.cursor = self.conn.cursor()
        self.create_tables()
        self._migrate_schema()

    def create_tables(self):
        # Assets: Stocks, Cash, RSUs
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                user_id TEXT,
                type TEXT NOT NULL, -- 'stock', 'cash', 'rsu', 'real_estate'
                value REAL,
                metadata TEXT -- JSON for vesting schedules, tickers, etc.
            )
        """)
        
        # Liabilities: Mortgages, Loans
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS liabilities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                user_id TEXT,
                type TEXT NOT NULL, -- 'mortgage', 'loan'
                principal REAL,
                metadata TEXT -- JSON for interest_rate, term, start_date
            )
        """)
        
        # Simulations: History of runs
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS simulations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                user_id TEXT,
                parameters TEXT, -- JSON
                results TEXT     -- JSON
            )
        """)

        # Asset History: Track value changes over time
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS asset_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id INTEGER,
                user_id TEXT,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                asset_type TEXT,
                value REAL
            )
        """)
        self.conn.commit()

    def _migrate_schema(self):
        """Helper to add user_id column to existing tables if missing"""
        tables = ['assets', 'liabilities', 'simulations']
        for table in tables:
            self.cursor.execute(f"PRAGMA table_info({table})")
            columns = [row['name'] for row in self.cursor.fetchall()]
            if columns and 'user_id' not in columns:
                print(f"Migrating table {table}: Adding user_id column")
                self.cursor.execute(f"ALTER TABLE {table} ADD COLUMN user_id TEXT")
        
        # Specific migration for asset_history
        self.cursor.execute("PRAGMA table_info(asset_history)")
        history_cols = [row['name'] for row in self.cursor.fetchall()]
        if 'user_id' not in history_cols:
            self.cursor.execute("ALTER TABLE asset_history ADD COLUMN user_id TEXT")
        if 'asset_type' not in history_cols:
            self.cursor.execute("ALTER TABLE asset_history ADD COLUMN asset_type TEXT")
            
        # Attempt to backfill history for existing assets
        self.cursor.execute("""
            UPDATE asset_history 
            SET user_id = (SELECT user_id FROM assets WHERE assets.id = asset_history.asset_id),
                asset_type = (SELECT type FROM assets WHERE assets.id = asset_history.asset_id)
            WHERE user_id IS NULL
        """)
        self.conn.commit()

    def add_asset(self, user_id, name, asset_type, value, metadata=None):
        meta_str = json.dumps(metadata) if metadata else "{}"
        self.cursor.execute(
            "INSERT INTO assets (user_id, name, type, value, metadata) VALUES (?, ?, ?, ?, ?)",
            (user_id, name, asset_type, value, meta_str)
        )
        self.conn.commit()
        asset_id = self.cursor.lastrowid
        
        # Record initial history
        self.cursor.execute(
            "INSERT INTO asset_history (asset_id, user_id, asset_type, value) VALUES (?, ?, ?, ?)",
            (asset_id, user_id, asset_type, value)
        )
        self.conn.commit()
        return asset_id

    def get_assets(self, user_id):
        self.cursor.execute("SELECT * FROM assets WHERE user_id = ?", (user_id,))
        return [dict(row) for row in self.cursor.fetchall()]

    def add_liability(self, user_id, name, liab_type, principal, metadata=None):
        meta_str = json.dumps(metadata) if metadata else "{}"
        self.cursor.execute(
            "INSERT INTO liabilities (user_id, name, type, principal, metadata) VALUES (?, ?, ?, ?, ?)",
            (user_id, name, liab_type, principal, meta_str)
        )
        self.conn.commit()

    def get_liabilities(self, user_id):
        self.cursor.execute("SELECT * FROM liabilities WHERE user_id = ?", (user_id,))
        return [dict(row) for row in self.cursor.fetchall()]

    def update_asset_value(self, user_id, asset_id, new_value):
        # Verify ownership
        self.cursor.execute("SELECT id, type FROM assets WHERE id = ? AND user_id = ?", (asset_id, user_id))
        row = self.cursor.fetchone()
        if not row:
            return False
        asset_type = row['type']
            
        self.cursor.execute("UPDATE assets SET value = ? WHERE id = ?", (new_value, asset_id))
        
        # Log history
        self.cursor.execute(
            "INSERT INTO asset_history (asset_id, user_id, asset_type, value) VALUES (?, ?, ?, ?)",
            (asset_id, user_id, asset_type, new_value)
        )
        self.conn.commit()
        return True

    def get_asset_history(self, user_id, asset_id):
        # Verify ownership implicitly by joining or checking first. 
        # Simple check:
        self.cursor.execute("SELECT id FROM assets WHERE id = ? AND user_id = ?", (asset_id, user_id))
        if not self.cursor.fetchone():
            return []
            
        self.cursor.execute("SELECT date, value FROM asset_history WHERE asset_id = ? ORDER BY date ASC", (asset_id,))
        return [dict(row) for row in self.cursor.fetchall()]

    def get_net_worth_history(self, user_id):
        # Aggregate by date and type to handle assets updated at different frequencies
        self.cursor.execute("""
            SELECT date(date) as day, asset_type, SUM(value) as total_value 
            FROM asset_history 
            WHERE user_id = ? 
            GROUP BY day, asset_type 
            ORDER BY day ASC
        """, (user_id,))
        rows = self.cursor.fetchall()
        
        history = []
        current_values = {} # type -> value
        
        # Group rows by date
        data_by_date = {}
        for r in rows:
            d = r['day']
            if d not in data_by_date: data_by_date[d] = {}
            data_by_date[d][r['asset_type']] = r['total_value']
            
        sorted_dates = sorted(data_by_date.keys())
        
        for d in sorted_dates:
            day_updates = data_by_date[d]
            # Update known values for types present on this day
            for t, v in day_updates.items():
                current_values[t] = v
            
            total = sum(current_values.values())
            history.append({"date": d, "net_worth": total})
            
        return history

    def delete_asset(self, user_id, asset_id):
        self.cursor.execute("DELETE FROM assets WHERE id = ? AND user_id = ?", (asset_id, user_id))
        self.cursor.execute("DELETE FROM asset_history WHERE asset_id = ?", (asset_id,))
        self.conn.commit()

    def delete_liability(self, user_id, liability_id):
        self.cursor.execute("DELETE FROM liabilities WHERE id = ? AND user_id = ?", (liability_id, user_id))
        self.conn.commit()

    def delete_assets_by_type(self, user_id, asset_type):
        self.cursor.execute(
            "DELETE FROM assets WHERE user_id = ? AND type = ?",
            (user_id, asset_type)
        )
        self.conn.commit()

    def save_simulation(self, user_id, params, results):
        p_str = json.dumps(params)
        r_str = json.dumps(results)
        self.cursor.execute(
            "INSERT INTO simulations (user_id, parameters, results) VALUES (?, ?, ?)",
            (user_id, p_str, r_str)
        )
        self.conn.commit()
        return self.cursor.lastrowid

    def get_simulations(self, user_id):
        self.cursor.execute(
            "SELECT * FROM simulations WHERE user_id = ? ORDER BY created_at DESC", 
            (user_id,)
        )
        return [dict(row) for row in self.cursor.fetchall()]

    def close(self):
        self.conn.close()

# --- Main Execution ---
if __name__ == "__main__":
    # 1. Setup the database
    db = AccountDbConnector("sa_growth_stocks.db")

    init_holdings = {
      "holdings": [
          {
            "symbol": "SBIL",
            "shares": 9971.0,
            "price": 100.29,
          }
        ], 
        "cash": 8.41
    }
    init_holding_str = json.dumps(init_holdings)

    # 2. Store some small data points
    db.store_holdings('2025-12-12', init_holding_str)
    # 4. Close the connection
    db.close()
    
    db.connect()
    
    all_holdings = db.retrieve_all()
    sorted_keys = sorted(all_holdings.keys())
    for k in sorted_keys:
      h = all_holdings[k]
      total_value = h['cash']
      for item in h['holdings']:
        total_value += item['shares'] * item['price']
      print(f"  {k} -->  total value: {total_value:.2f}")
      print(f"  Holdings: ")
      hmap = {}
      for i in h['holdings']:
         hmap[i['symbol']] = (i['shares'], i['price'])
      sorted_tickers = sorted(hmap.keys())
      for t in sorted_tickers:
        print(f"     {t}: {hmap[t][0]} shares at {hmap[t][1]}")
   
    # 4. Close the connection
    db.close()
