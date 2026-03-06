"""
finance_sim.py
Core logic for financial projections and Monte Carlo simulations.
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

class ProjectionEngine:
    def __init__(self):
        pass

    def calculate_mortgage_schedule(self, principal, annual_rate, years, start_date_str=None):
        """
        Calculates the amortization schedule for a fixed-rate mortgage.
        Returns a list of dicts with date, payment, principal_paid, interest_paid, remaining_balance.
        """
        if start_date_str:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
        else:
            start_date = datetime.now()

        monthly_rate = annual_rate / 12.0
        num_payments = int(years * 12)
        
        # Standard amortization formula
        if monthly_rate > 0:
            monthly_payment = principal * (monthly_rate * (1 + monthly_rate)**num_payments) / ((1 + monthly_rate)**num_payments - 1)
        else:
            monthly_payment = principal / num_payments

        schedule = []
        balance = principal
        
        for i in range(1, num_payments + 1):
            interest = balance * monthly_rate
            principal_paid = monthly_payment - interest
            balance -= principal_paid
            
            current_date = start_date + timedelta(days=30*i) # Approx month
            
            schedule.append({
                "month": i,
                "date": current_date.strftime("%Y-%m-%d"),
                "payment": monthly_payment,
                "interest": interest,
                "principal": principal_paid,
                "balance": max(0, balance)
            })
            
        return schedule

    def run_monte_carlo_simulation(self, initial_portfolio_value, annual_contribution, 
                                   mean_return, std_dev, years, num_simulations=1000, 
                                   goal_amount=None, distribution="normal"):
        """
        Simulates portfolio growth using Geometric Brownian Motion.
        """
        dt = 1/12 # Monthly steps
        num_steps = int(years * 12)
        
        # Simulation matrix: rows=simulations, cols=time_steps
        paths = np.zeros((num_simulations, num_steps + 1))
        paths[:, 0] = initial_portfolio_value
        
        monthly_mean = mean_return / 12
        monthly_vol = std_dev / np.sqrt(12)
        
        for t in range(1, num_steps + 1):
            # Random shock based on distribution setting
            z = np.random.normal(0, 1, num_simulations)
            
            # Market return factor
            market_factor = np.exp((monthly_mean - 0.5 * monthly_vol**2) + monthly_vol * z)
            
            # Update value: Previous Value * Market + Monthly Contribution
            paths[:, t] = paths[:, t-1] * market_factor + (annual_contribution / 12)

        final_values = paths[:, -1]

        # Calculate goal probability if a goal is set
        goal_probability = None
        if goal_amount is not None and goal_amount > 0:
            success_count = np.sum(final_values >= goal_amount)
            goal_probability = (success_count / num_simulations) * 100

        results = {
            "months": list(range(num_steps + 1)),
            "median_path": np.median(paths, axis=0).tolist(),
            "p10_path": np.percentile(paths, 10, axis=0).tolist(),
            "p90_path": np.percentile(paths, 90, axis=0).tolist(),
            "final_distribution": final_values.tolist(),
            "goal_probability": goal_probability,
            "goal_amount": goal_amount
        }
        
        return results