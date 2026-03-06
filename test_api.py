import pytest

def test_health_check(client):
    # Assuming there's a root endpoint or docs, but let's check auth endpoint existence
    response = client.get("/docs")
    assert response.status_code == 200

def test_register_and_login(client):
    email = "newuser@example.com"
    password = "securepassword"
    
    # Register
    reg_response = client.post("/auth/register", json={"email": email, "password": password})
    assert reg_response.status_code == 201
    
    # Login
    login_response = client.post("/auth/jwt/login", data={"username": email, "password": password})
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()

def test_assets_crud(client, auth_headers):
    # 1. Create Asset
    asset_data = {
        "name": "Test Stock",
        "type": "stock",
        "value": 5000.0,
        "metadata": {"ticker": "AAPL"}
    }
    create_res = client.post("/api/assets", json=asset_data, headers=auth_headers)
    assert create_res.status_code == 200
    asset_id = create_res.json()["id"]
    
    # 2. Get Assets
    get_res = client.get("/api/assets", headers=auth_headers)
    assert get_res.status_code == 200
    assets = get_res.json()
    assert len(assets) == 1
    assert assets[0]["name"] == "Test Stock"
    assert assets[0]["value"] == 5000.0
    
    # 3. Update Asset
    update_res = client.put(f"/api/assets/{asset_id}", json={"value": 6000.0}, headers=auth_headers)
    assert update_res.status_code == 200
    
    # Verify Update and History
    hist_res = client.get(f"/api/assets/{asset_id}/history", headers=auth_headers)
    history = hist_res.json()
    assert len(history) >= 2 # Initial creation + update
    assert history[-1]["value"] == 6000.0
    
    # 4. Delete Asset
    del_res = client.delete(f"/api/assets/{asset_id}", headers=auth_headers)
    assert del_res.status_code == 200
    
    # Verify Empty
    get_res_empty = client.get("/api/assets", headers=auth_headers)
    assert len(get_res_empty.json()) == 0

def test_simulation_endpoints(client, auth_headers):
    # Portfolio Simulation
    sim_payload = {
        "years": 5,
        "initial_value": 10000,
        "annual_contribution": 1000,
        "mean_return": 0.07,
        "std_dev": 0.15,
        "num_simulations": 50
    }
    res = client.post("/api/simulate/portfolio", json=sim_payload, headers=auth_headers)
    assert res.status_code == 200
    data = res.json()
    assert "median_path" in data
    
    # Save Simulation
    save_payload = {
        "parameters": sim_payload,
        "results": data
    }
    save_res = client.post("/api/simulate/save", json=save_payload, headers=auth_headers)
    assert save_res.status_code == 200
    
    # Get History
    hist_res = client.get("/api/simulate/history", headers=auth_headers)
    assert hist_res.status_code == 200
    history = hist_res.json()
    assert len(history) > 0
    assert history[0]["parameters"]["years"] == 5

def test_dashboard_summary(client, auth_headers):
    # Add an asset and a liability
    client.post("/api/assets", json={"name": "Cash", "type": "cash", "value": 10000}, headers=auth_headers)
    client.post("/api/liabilities", json={"name": "Loan", "type": "loan", "principal": 2000}, headers=auth_headers)
    
    res = client.get("/api/dashboard/summary", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()
    
    assert data["total_assets"] == 10000
    assert data["total_liabilities"] == 2000
    assert data["net_worth"] == 8000

def test_unauthorized_access(client):
    res = client.get("/api/assets")
    assert res.status_code == 401