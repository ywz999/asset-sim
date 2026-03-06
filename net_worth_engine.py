import numpy as np
import json
from finance_sim import ProjectionEngine

class NetWorthProjector:
    def __init__(self):
        self.engine = ProjectionEngine()

    def project(self, assets, liabilities, params):
        """
        assets: list of asset dicts from DB
        liabilities: list of liability dicts from DB
        params: object with attributes (years, mean_return, std_dev, annual_contribution, real_estate_growth_rate)
        """
        
        # 1. Aggregate Initial Values
        total_investable = 0.0
        total_real_estate = 0.0
        
        for a in assets:
            val = a['value']
            if a['type'] in ['stock', 'cash', 'rsu']:
                total_investable += val
            elif a['type'] == 'real_estate':
                total_real_estate += val
        
        # 2. Run Portfolio Simulation (Monte Carlo) for Investable Assets
        # We use the existing engine for the complex stochastic part
        portfolio_results = self.engine.run_monte_carlo_simulation(
            initial_portfolio_value=total_investable,
            annual_contribution=params.annual_contribution,
            mean_return=params.mean_return,
            std_dev=params.std_dev,
            years=params.years,
            num_simulations=params.num_simulations,
            distribution=getattr(params, 'distribution', 'normal')
        )
        
        months = portfolio_results['months']
        num_months = len(months)

        # 3. Real Estate Projection (Deterministic)
        # Default to 3% growth if not specified
        re_growth_rate = getattr(params, 'real_estate_growth_rate', 0.03)
        monthly_re_growth = (1 + re_growth_rate) ** (1/12) - 1
        
        re_values = [total_real_estate * ((1 + monthly_re_growth) ** m) for m in months]
        
        # 4. Liabilities Projection (Amortization)
        # We sum the remaining balance of all loans for each month
        total_liability_balances = np.zeros(num_months)
        
        for l in liabilities:
            # Parse metadata for specific loan terms
            meta = l.get('metadata', {})
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except:
                    meta = {}
            
            rate = float(meta.get('rate', 0.04)) # Default 4% interest
            term_years = int(meta.get('years', 30))
            
            # Calculate schedule
            schedule = self.engine.calculate_mortgage_schedule(
                principal=l['principal'],
                annual_rate=rate,
                years=term_years
            )
            
            # Map schedule to the simulation timeline
            # We assume the simulation starts "now" and the loan is current
            for i in range(num_months):
                if i < len(schedule):
                    total_liability_balances[i] += schedule[i]['balance']
                else:
                    # Loan is paid off
                    total_liability_balances[i] += 0

        # 5. One-time Events (Inheritance, Large Expenses)
        # We assume these are invested/withdrawn from the portfolio at the mean return rate
        events_impact = np.zeros(num_months)
        monthly_return = (1 + params.mean_return) ** (1/12) - 1

        if hasattr(params, 'events') and params.events:
            for event in params.events:
                event_month = int(event.year * 12)
                if event_month < num_months:
                    # Calculate future value of this event for all subsequent months
                    # For t >= event_month: Value = Amount * (1 + r)^(t - event_month)
                    time_steps = np.arange(num_months - event_month)
                    growth_factors = (1 + monthly_return) ** time_steps
                    impact = event.amount * growth_factors
                    
                    events_impact[event_month:] += impact

        # 6. Combine into Net Worth
        # Net Worth = (Portfolio + Real Estate) - Liabilities + Events
        nw_median = np.array(portfolio_results['median_path']) + np.array(re_values) - total_liability_balances + events_impact
        nw_p10 = np.array(portfolio_results['p10_path']) + np.array(re_values) - total_liability_balances + events_impact
        nw_p90 = np.array(portfolio_results['p90_path']) + np.array(re_values) - total_liability_balances + events_impact

        return {
            "months": months,
            "median_path": nw_median.tolist(),
            "p10_path": nw_p10.tolist(),
            "p90_path": nw_p90.tolist(),
        }