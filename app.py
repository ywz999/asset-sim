"""
app.py
FastAPI backend for the Personal Finance App.
Run with: uvicorn app:app --reload
"""
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import json
import os
import contextlib

from database import FinanceDbConnector
from finance_sim import ProjectionEngine
from net_worth_engine import NetWorthProjector
from auth import auth_backend, fastapi_users, UserRead, UserCreate, current_active_user, engine, Base, User

@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables for users (SQLAlchemy)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

app = FastAPI(title="Personal Finance Simulator", lifespan=lifespan)
DB_FILE = "sa_growth_stocks.db"

# --- Auth Routes ---
app.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/auth/jwt",
    tags=["auth"],
)
app.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
    prefix="/auth",
    tags=["auth"],
)

# --- Data Models ---
class SimulationRequest(BaseModel):
    years: int
    initial_value: float
    annual_contribution: float
    mean_return: float # e.g. 0.08 for 8%
    std_dev: float     # e.g. 0.15 for 15%
    num_simulations: int = 500
    goal_amount: Optional[float] = None
    distribution: str = "normal"

class OneTimeEvent(BaseModel):
    name: str
    amount: float
    year: int

class NetWorthSimulationRequest(BaseModel):
    years: int
    annual_contribution: float
    mean_return: float
    std_dev: float
    num_simulations: int = 500
    real_estate_growth_rate: float = 0.03
    events: List[OneTimeEvent] = []
    distribution: str = "normal"

class MortgageRequest(BaseModel):
    principal: float
    rate: float
    years: int
    start_date: Optional[str] = None

class SaveSimulationRequest(BaseModel):
    parameters: Dict[str, Any]
    results: Dict[str, Any]

class AssetCreate(BaseModel):
    name: str
    type: str
    value: float
    metadata: Optional[Dict[str, Any]] = None

class AssetUpdate(BaseModel):
    value: float

class LiabilityCreate(BaseModel):
    name: str
    type: str
    principal: float
    metadata: Optional[Dict[str, Any]] = None

# --- Endpoints ---

@app.get("/api/assets")
def get_assets(user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    assets = db.get_assets(str(user.id))
    for a in assets:
        if a['metadata']:
            a['metadata'] = json.loads(a['metadata'])
    db.close()
    return assets

@app.post("/api/assets")
def create_asset(asset: AssetCreate, user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    asset_id = db.add_asset(str(user.id), asset.name, asset.type, asset.value, asset.metadata)
    db.close()
    return {"id": asset_id, "status": "created"}

@app.put("/api/assets/{asset_id}")
def update_asset(asset_id: int, update: AssetUpdate, user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    success = db.update_asset_value(str(user.id), asset_id, update.value)
    db.close()
    if not success:
        raise HTTPException(status_code=404, detail="Asset not found")
    return {"status": "updated"}

@app.get("/api/assets/{asset_id}/history")
def get_asset_history(asset_id: int, user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    history = db.get_asset_history(str(user.id), asset_id)
    db.close()
    return history

@app.delete("/api/assets/{asset_id}")
def delete_asset(asset_id: int, user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    db.delete_asset(str(user.id), asset_id)
    db.close()
    return {"status": "deleted"}

@app.get("/api/liabilities")
def get_liabilities(user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    liabilities = db.get_liabilities(str(user.id))
    for l in liabilities:
        if l['metadata']:
            l['metadata'] = json.loads(l['metadata'])
    db.close()
    return liabilities

@app.post("/api/liabilities")
def create_liability(liab: LiabilityCreate, user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    db.add_liability(str(user.id), liab.name, liab.type, liab.principal, liab.metadata)
    db.close()
    return {"status": "created"}

@app.delete("/api/liabilities/{liability_id}")
def delete_liability(liability_id: int, user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    db.delete_liability(str(user.id), liability_id)
    db.close()
    return {"status": "deleted"}

@app.post("/api/simulate/portfolio")
def simulate_portfolio(req: SimulationRequest, user: User = Depends(current_active_user)):
    engine = ProjectionEngine()
    results = engine.run_monte_carlo_simulation(
        req.initial_value,
        req.annual_contribution,
        req.mean_return,
        req.std_dev,
        req.years,
        req.num_simulations,
        req.goal_amount,
        distribution=req.distribution
    )
    return results

@app.post("/api/simulate/networth")
def simulate_net_worth(req: NetWorthSimulationRequest, user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    assets = db.get_assets(str(user.id))
    liabilities = db.get_liabilities(str(user.id))
    db.close()

    projector = NetWorthProjector()
    # The projector handles the aggregation of DB assets + simulation params
    results = projector.project(assets, liabilities, req)
    
    return results

@app.post("/api/simulate/mortgage")
def simulate_mortgage(req: MortgageRequest, user: User = Depends(current_active_user)):
    engine = ProjectionEngine()
    schedule = engine.calculate_mortgage_schedule(
        req.principal,
        req.rate,
        req.years,
        req.start_date
    )
    return schedule

@app.post("/api/simulate/save")
def save_simulation(req: SaveSimulationRequest, user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    sim_id = db.save_simulation(str(user.id), req.parameters, req.results)
    db.close()
    return {"id": sim_id, "status": "saved"}

@app.get("/api/simulate/history")
def get_simulation_history(user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    history = db.get_simulations(str(user.id))
    for h in history:
        if h['parameters']:
            h['parameters'] = json.loads(h['parameters'])
        if h['results']:
            h['results'] = json.loads(h['results'])
    db.close()
    return history

@app.get("/api/dashboard/summary")
def get_dashboard_summary(user: User = Depends(current_active_user)):
    """Aggregates current Net Worth"""
    db = FinanceDbConnector(DB_FILE)
    assets = db.get_assets(str(user.id))
    liabilities = db.get_liabilities(str(user.id))
    db.close()
    
    total_assets = sum(a['value'] for a in assets)
    total_liabilities = sum(l['principal'] for l in liabilities)
    
    return {
        "net_worth": total_assets - total_liabilities,
        "total_assets": total_assets,
        "total_liabilities": total_liabilities,
        "asset_count": len(assets),
        "liability_count": len(liabilities)
    }

@app.get("/api/dashboard/history")
def get_net_worth_history(user: User = Depends(current_active_user)):
    db = FinanceDbConnector(DB_FILE)
    history = db.get_net_worth_history(str(user.id))
    db.close()
    return history

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)