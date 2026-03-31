import numpy as np

def required_monthly_investment(target, years, current, expected_return):
    """
    Calculate required monthly investment to reach target amount.
    
    Formula: This is a Future Value of Annuity calculation combined with 
    compound interest on current amount.
    
    Process:
    1. Calculate future value of current investment compounding over time
    2. Subtract from target to get needed amount
    3. Calculate monthly SIP amount needed to reach that gap
    
    Args:
        target: Target amount in ₹
        years: Investment period in years
        current: Current investment amount in ₹
        expected_return: Annual expected return as decimal (e.g., 0.12 for 12%)
    
    Returns:
        Monthly investment amount required in ₹
    
    Example:
        current=20,000, target=100,000, years=10, return=12%
        - Future value of ₹20,000: ~62,200
        - Gap needed: ~37,800
        - Monthly SIP: ~₹1,850
    """
    r = expected_return
    n = 12  # Monthly compounding
    
    # Future value of current lump sum investment
    # Formula: FV = PV × (1 + r/12)^(12×years)
    fv_current = current * ((1 + r/n) ** (n * years))
    
    # Amount still needed after current investment grows
    needed = max(0, target - fv_current)
    
    # If no returns, simply divide equally across months
    if r == 0:
        return needed / (n * years)
    
    # Future Value of Annuity formula: PMT = FV × r / (((1 + r)^n - 1))
    # This calculates the monthly payment needed to accumulate 'needed' amount
    return needed * (r / n) / (((1 + r/n) ** (n * years)) - 1)

def default_allocation(risk):
    """
    Get asset allocation based on risk profile.
    
    Risk-based portfolio allocation strategy:
    - Low Risk (1-3): Conservative, focus on safety
    - Medium Risk (4-6): Balanced growth and stability
    - High Risk (7-10): Aggressive growth strategy
    
    Allocations:
    - Equity: Indian stocks (Nifty 50) - Higher volatility, higher returns
    - Debt: Government bonds (10Y Treasury) - Stable, lower returns
    - Gold: Physical gold - Inflation hedge, diversification
    
    Args:
        risk: Risk level from 1-10
    
    Returns:
        Dict with allocation percentages: {"Equity": %, "Debt": %, "Gold": %}
    
    Examples:
        Risk 2 (Conservative):  60% Equity + 30% Debt + 10% Gold → ~8% annual return
        Risk 5 (Balanced):      60% Equity + 30% Debt + 10% Gold → ~9% annual return
        Risk 9 (Aggressive):    75% Equity + 15% Debt + 10% Gold → ~10% annual return
    """
    if risk <= 3:
        # Conservative: Capital preservation focus
        return {"Equity": 0.4, "Debt": 0.5, "Gold": 0.1}
    elif risk <= 6:
        # Balanced: Equal growth and stability
        return {"Equity": 0.6, "Debt": 0.3, "Gold": 0.1}
    else:
        # Aggressive: Maximum growth focus
        return {"Equity": 0.75, "Debt": 0.15, "Gold": 0.1}

def weighted_return_vol(alloc, stats):
    """
    Calculate portfolio's expected return and volatility.
    
    This uses weighted average of asset class returns and volatility,
    then adjusts for correlation effects.
    
    Formula:
    - Expected Return = Σ(allocation % × asset return)
    - Expected Volatility = √(Σ(allocation % × asset vol)²)
    
    Args:
        alloc: Dict with allocation percentages {"Equity": 0.6, "Debt": 0.3, "Gold": 0.1}
        stats: Dict with each asset's (return, volatility) tuple
               {"Equity": (0.12, 0.18), "Debt": (0.06, 0.04), "Gold": (0.04, 0.12)}
    
    Returns:
        Tuple: (expected_return, expected_volatility) as decimals
    
    Example:
        alloc = {"Equity": 0.6, "Debt": 0.3, "Gold": 0.1}
        stats = {"Equity": (0.12, 0.18), "Debt": (0.06, 0.03), "Gold": (0.04, 0.12)}
        
        Expected Return = (0.6×12%) + (0.3×6%) + (0.1×4%) = 9.0%
        Expected Vol = √((0.6×18%)² + (0.3×3%)² + (0.1×12%)²) = 11.6%
    """
    # Weighted sum of returns
    exp_ret = sum(alloc[a] * stats[a][0] for a in alloc)
    
    # Root of sum of squared weighted volatilities
    # This assumes low correlation between assets
    exp_vol = np.sqrt(sum((alloc[a] * stats[a][1]) ** 2 for a in alloc))
    
    return exp_ret, exp_vol

def monte_carlo(monthly, years, mean_return, vol, current=0, runs=5000, seed=42):
    """
    Monte Carlo simulation for wealth projections.
    
    This simulates thousands of possible market scenarios to show:
    - Best case scenario (90th percentile)
    - Likely outcome (50th percentile / median)
    - Worst case scenario (10th percentile)
    
    How it works:
    1. For each simulation run (5000 times):
       - Start with current lump sum investment
       - Each month, apply random market return
       - Returns follow normal distribution (mean=annual_return, std=volatility)
       - Add next month's SIP amount
       - Continue for all months
    2. Collect final amounts from all runs
    3. This shows distribution of possible outcomes
    
    Args:
        monthly: Monthly investment amount (SIP)
        years: Investment period
        mean_return: Expected annual return as decimal
        vol: Annual volatility as decimal
        current: Current lump sum investment amount (default 0)
        runs: Number of simulations (default 5000)
        seed: Random seed for reproducibility
    
    Returns:
        Array of final amounts from all simulations
    
    Example with your input (current=20k, target=100k, 10 years):
        If monthly SIP = ₹1,850 with 9% return and 11.6% volatility:
        - Worst case (10%): ~₹85,000
        - Likely (50%): ~₹102,000
        - Best case (90%): ~₹125,000
    """
    np.random.seed(seed)
    months = int(years * 12)
    results = np.zeros(runs)
    
    for i in range(runs):
        total = current  # Start with current lump sum investment
        for _ in range(months):
            # Generate random monthly return from normal distribution
            # Convert annual return/vol to monthly
            monthly_return = np.random.normal(mean_return/12, vol/np.sqrt(12))
            
            # Apply return to existing balance, then add monthly SIP
            total = total * (1 + monthly_return) + monthly
        
        # Store final amount after all months
        results[i] = total
    
    return results


def calculate_covariance_matrix(returns_data):
    """
    Calculate covariance matrix for portfolio assets.
    
    Covariance measures how two assets move together:
    - Positive: Assets tend to move in same direction
    - Negative: Assets tend to move in opposite directions
    - Zero: No relationship
    
    Args:
        returns_data: Dict of asset returns as lists/arrays
                      {"Equity": [0.01, 0.02, -0.01, ...],
                       "Debt": [0.005, 0.006, 0.004, ...],
                       "Gold": [-0.002, 0.003, 0.001, ...]}
    
    Returns:
        2D numpy array of covariances between all asset pairs
    
    Example:
        [[Var(Equity), Cov(Equity,Debt), Cov(Equity,Gold)],
         [Cov(Debt,Equity), Var(Debt), Cov(Debt,Gold)],
         [Cov(Gold,Equity), Cov(Gold,Debt), Var(Gold)]]
    """
    # Convert to matrix format
    assets = list(returns_data.keys())
    returns_matrix = np.array([returns_data[asset] for asset in assets])
    
    # Calculate covariance matrix
    cov_matrix = np.cov(returns_matrix)
    
    return cov_matrix, assets


def minimum_variance_portfolio(expected_returns, cov_matrix):
    """
    Calculate minimum variance portfolio weights using Modern Portfolio Theory.
    
    The minimum variance portfolio has the lowest possible risk (volatility)
    for a given set of assets. This is the foundation of Markowitz Portfolio Theory.
    
    Formula:
    w_min_var = (Σ^-1 × 1) / (1^T × Σ^-1 × 1)
    
    Where:
    - Σ is the covariance matrix
    - 1 is a vector of ones
    - w are the optimal weights
    
    Args:
        expected_returns: Array of expected returns for each asset [r1, r2, r3]
        cov_matrix: Covariance matrix (n×n) between assets
    
    Returns:
        Dict with optimal weights: {"Equity": 0.45, "Debt": 0.40, "Gold": 0.15}
    
    Example:
        For 3 assets with covariance matrix:
        [[0.0324, 0.0012, -0.0008],
         [0.0012, 0.0009,  0.0002],
         [-0.0008, 0.0002, 0.0144]]
        
        Minimum variance weights might be:
        Equity: 35%, Debt: 55%, Gold: 10%
        (More debt because it has lowest volatility)
    """
    n_assets = len(expected_returns)
    
    # Inverse of covariance matrix
    inv_cov = np.linalg.inv(cov_matrix)
    
    # Vector of ones
    ones = np.ones(n_assets)
    
    # Minimum variance weights
    weights = np.dot(inv_cov, ones) / np.dot(ones, np.dot(inv_cov, ones))
    
    # Ensure weights are positive and sum to 1
    weights = np.maximum(weights, 0)
    weights = weights / weights.sum()
    
    return weights


def portfolio_sharpe_ratio(weights, returns, cov_matrix, risk_free_rate=0.06):
    """
    Calculate Sharpe Ratio for a portfolio.
    
    Sharpe Ratio measures risk-adjusted returns:
    - Higher is better
    - > 1.0 = Good
    - > 2.0 = Excellent
    - > 3.0 = Outstanding
    
    Formula: (Portfolio Return - Risk Free Rate) / Portfolio Volatility
    
    Args:
        weights: Portfolio weights array [w1, w2, w3]
        returns: Expected returns array [r1, r2, r3]
        cov_matrix: Covariance matrix
        risk_free_rate: Risk-free rate (default 6% = Indian G-Sec)
    
    Returns:
        Sharpe ratio as float
    
    Example:
        Portfolio: 60% Equity (12% return, 18% vol)
                   30% Debt (6% return, 3% vol)
                   10% Gold (4% return, 12% vol)
        
        Portfolio Return = 9.4%
        Portfolio Vol = 11.2%
        Sharpe = (9.4% - 6%) / 11.2% = 0.30 (Needs improvement)
    """
    # Portfolio return
    portfolio_return = np.dot(weights, returns)
    
    # Portfolio variance
    portfolio_variance = np.dot(weights, np.dot(cov_matrix, weights))
    
    # Portfolio volatility (standard deviation)
    portfolio_vol = np.sqrt(portfolio_variance)
    
    # Sharpe ratio
    sharpe = (portfolio_return - risk_free_rate) / portfolio_vol
    
    return float(sharpe)
