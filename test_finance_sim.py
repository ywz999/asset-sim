import pytest
import numpy as np
from finance_sim import ProjectionEngine

def test_calculate_mortgage_schedule():
    engine = ProjectionEngine()
    principal = 100000
    rate = 0.05  # 5%
    years = 30
    
    schedule = engine.calculate_mortgage_schedule(principal, rate, years)
    
    assert len(schedule) == 30 * 12
    
    # Check first month
    first = schedule[0]
    expected_payment = 536.82  # Approx for 100k, 5%, 30y
    assert abs(first['payment'] - expected_payment) < 0.1
    assert first['balance'] < principal
    
    # Check last month
    last = schedule[-1]
    assert last['balance'] == 0
    assert last['month'] == 360

def test_monte_carlo_simulation_structure():
    engine = ProjectionEngine()
    initial = 10000
    contribution = 12000
    mean_return = 0.08
    std_dev = 0.15
    years = 10
    num_sims = 100
    
    results = engine.run_monte_carlo_simulation(
        initial, contribution, mean_return, std_dev, years, num_simulations=num_sims
    )
    
    # Check structure
    assert "median_path" in results
    assert "p10_path" in results
    assert "p90_path" in results
    assert len(results["median_path"]) == years * 12 + 1
    
    # Check logic: Median should generally increase with positive return and contribution
    assert results["median_path"][-1] > initial

def test_monte_carlo_goal_probability():
    engine = ProjectionEngine()
    # High return, low vol, low goal -> should be 100%
    results = engine.run_monte_carlo_simulation(10000, 0, 0.5, 0.01, 1, num_simulations=50, goal_amount=10000)
    assert results["goal_probability"] == 100.0