import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timezone, timedelta
from pymongo import UpdateOne
from db import financial_assets_snapshots, equity_prices, gold_prices, debt_prices
import logging
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)

def _annual_stats(series: pd.Series):
    daily = series.pct_change().dropna()
    return float(daily.mean() * 252), float(daily.std() * np.sqrt(252))

class FinancialAssetAgent:
    """Enhanced Financial Agent with stock recommendations and portfolio metrics"""
    
    # Indian Stock Indices with verified NSE tickers
    NIFTY_50_STOCKS = [
        'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'INFY.NS', 'ICICIBANK.NS',
        'HINDUNILVR.NS', 'ITC.NS', 'BHARTIARTL.NS', 'SBIN.NS', 'BAJFINANCE.NS',
        'KOTAKBANK.NS', 'LT.NS', 'ASIANPAINT.NS', 'AXISBANK.NS', 'MARUTI.NS'
    ]
    
    NIFTY_100_STOCKS = NIFTY_50_STOCKS + [
        'ADANIPORTS.NS', 'BAJAJFINSV.NS', 'BAJAJ-AUTO.NS', 'BPCL.NS',
        'CIPLA.NS', 'COALINDIA.NS', 'DIVISLAB.NS', 'HDFCLIFE.NS',
        'POWERGRID.NS', 'NTPC.NS', 'ONGC.NS', 'TATASTEEL.NS', 'BRITANNIA.NS'
    ]
    
    NIFTY_250_MIDCAPS = [
        'PIDILITIND.NS', 'BERGEPAINT.NS', 'DABUR.NS', 'GODREJCP.NS',
        'MARICO.NS', 'TATACONSUM.NS', 'NESTLEIND.NS', 'TITAN.NS',
        'ULTRACEMCO.NS', 'INDUSINDBK.NS'
    ]
    def _download(self, symbol: str, start="2015-01-01"):
        df = yf.download(symbol, start=start, progress=False)
        if df.empty:
            raise RuntimeError(f"Empty data for {symbol}")
        if "Adj Close" not in df.columns and "Close" in df.columns:
            df["Adj Close"] = df["Close"]
        s = df["Adj Close"].dropna().copy()
        s.index = pd.to_datetime(s.index)
        return s

    def _upsert_series(self, series: pd.Series, collection):
        if collection is None:
            # Skip DB writes when MongoDB is unavailable
            return
        ops = []
        for dt, val in series.items():
            ops.append(UpdateOne(
                {"date": dt.to_pydatetime()},
                {"$set": {"date": dt.to_pydatetime(), "adj_close": float(val)}},
                upsert=True,
            ))
        if ops:
            try:
                collection.bulk_write(ops, ordered=False)
            except Exception as e:
                logger.warning(f"Failed to write time series to DB: {e}")

    def refresh_all(self):
        """Download latest series for equity, gold and debt (10y) and store snapshots.

        Debt is calculated from the 10-year treasury yield ticker '^TNX' (global benchmark).
        This removes any hard-coded/static debt proxy values and makes the snapshot fully dynamic.
        """
        eq = self._download("^NSEI")
        au = self._download("GC=F")
        dn = self._download("^TNX")

        eq_r, eq_v = _annual_stats(eq)
        au_r, au_v = _annual_stats(au)
        de_r, de_v = _annual_stats(dn)

        # persist time series
        self._upsert_series(eq, equity_prices)
        self._upsert_series(au, gold_prices)
        self._upsert_series(dn, debt_prices)

        snapshot = {
            "as_of": datetime.now(timezone.utc),
            "equity": {"symbol": "^NSEI", "return": eq_r, "vol": eq_v},
            "gold": {"symbol": "GC=F", "return": au_r, "vol": au_v},
            "debt": {"symbol": "^TNX", "return": de_r, "vol": de_v},
        }
        
        # Try to store in DB if available
        if financial_assets_snapshots is not None:
            try:
                financial_assets_snapshots.insert_one(snapshot)
            except Exception as e:
                logger.warning(f"Failed to store snapshot in DB: {e}")
        
        return snapshot

    def latest_snapshot(self):
        doc = None
        if financial_assets_snapshots is not None:
            try:
                doc = financial_assets_snapshots.find_one(sort=[("as_of", -1)])
            except Exception as e:
                logger.warning(f"Failed to fetch snapshot from DB: {e}")
        
        if doc:
            return doc
        return self.refresh_all()
    
    def get_stock_recommendations(self, risk_level: int, investment_amount: float) -> Dict:
        """Get stock recommendations based on risk level using ROE, Sharpe Ratio, etc.
        
        Args:
            risk_level: 1-10 (1=conservative/large cap, 10=aggressive/small cap)
            investment_amount: Total amount to invest
            
        Returns:
            Dictionary with recommended stocks and allocation
        """
        try:
            # Select stock universe based on risk
            if risk_level <= 3:
                # Conservative: Nifty 50 (Large Cap)
                stock_pool = self.NIFTY_50_STOCKS
                category = "Large Cap (Nifty 50)"
            elif risk_level <= 6:
                # Balanced: Nifty 100 (Large + Mid Cap)
                stock_pool = self.NIFTY_100_STOCKS
                category = "Large-Mid Cap (Nifty 100)"
            else:
                # Aggressive: Include Nifty 250 midcaps
                stock_pool = self.NIFTY_100_STOCKS + self.NIFTY_250_MIDCAPS
                category = "Multi Cap (Nifty 250)"
            
            logger.info(f"Analyzing {len(stock_pool)} stocks for {category}")
            
            # Fetch stock data and calculate metrics
            stock_data = []
            end_date = datetime.now()
            start_date = end_date - timedelta(days=365)  # 1 year data
            
            for ticker in stock_pool[:10]:  # Top 10 for performance
                try:
                    stock = yf.Ticker(ticker)
                    hist = stock.history(start=start_date, end=end_date)
                    
                    if hist.empty or len(hist) < 200:
                        continue
                    
                    # Calculate metrics
                    returns = hist['Close'].pct_change().dropna()
                    annual_return = returns.mean() * 252 * 100
                    volatility = returns.std() * np.sqrt(252) * 100
                    
                    # Sharpe Ratio (6% risk-free rate)
                    sharpe = (annual_return - 6) / volatility if volatility > 0 else 0
                    
                    # Get fundamental data
                    info = stock.info
                    company_name = info.get('longName', ticker.replace('.NS', ''))
                    
                    # ROE (Return on Equity) - if available
                    roe = info.get('returnOnEquity', 0) * 100 if info.get('returnOnEquity') else None
                    
                    # P/E Ratio
                    pe_ratio = info.get('trailingPE', 0)
                    
                    # Market Cap (in crores)
                    market_cap = info.get('marketCap', 0) / 10000000  # Convert to crores
                    
                    stock_data.append({
                        'ticker': ticker,
                        'company_name': company_name,
                        'annual_return': round(annual_return, 2),
                        'volatility': round(volatility, 2),
                        'sharpe_ratio': round(sharpe, 2),
                        'roe': round(roe, 2) if roe else 0,
                        'pe_ratio': round(pe_ratio, 2) if pe_ratio else 0,
                        'market_cap_cr': round(market_cap, 0)
                    })
                    
                    logger.info(f"{company_name}: Return={annual_return:.1f}%, Sharpe={sharpe:.2f}, ROE={roe}")
                    
                except Exception as e:
                    logger.warning(f"Failed to fetch {ticker}: {e}")
                    continue
            
            if not stock_data:
                return {
                    'category': category,
                    'stocks': [],
                    'total_stocks': 0,
                    'error': 'Unable to fetch stock data'
                }
            
            # Sort by Sharpe Ratio (risk-adjusted returns)
            stock_data.sort(key=lambda x: x['sharpe_ratio'], reverse=True)
            
            # Select top 5-7 stocks
            num_stocks = min(7, len(stock_data))
            recommended_stocks = stock_data[:num_stocks]
            
            # Equal weight allocation for simplicity
            allocation_pct = round(100 / num_stocks, 1)
            
            for stock in recommended_stocks:
                stock['allocation_pct'] = allocation_pct
                stock['investment_amount'] = round(investment_amount * (allocation_pct / 100), 0)
                
                # Risk classification based on volatility
                if stock['volatility'] < 20:
                    stock['risk_category'] = 'Low'
                elif stock['volatility'] < 35:
                    stock['risk_category'] = 'Moderate'
                else:
                    stock['risk_category'] = 'High'
            
            # Calculate portfolio metrics
            portfolio_metrics = self._calculate_portfolio_metrics(recommended_stocks)
            
            return {
                'category': category,
                'stocks': recommended_stocks,
                'total_stocks': num_stocks,
                'portfolio_metrics': portfolio_metrics,
                'total_investment': investment_amount
            }
            
        except Exception as e:
            logger.error(f"Stock recommendation failed: {e}", exc_info=True)
            return {
                'category': 'Error',
                'stocks': [],
                'total_stocks': 0,
                'error': str(e)
            }
    
    def _calculate_portfolio_metrics(self, stocks: List[Dict]) -> Dict:
        """Calculate advanced portfolio metrics
        
        Includes:
        - Portfolio Return (weighted average)
        - Portfolio Volatility (with minimum variance)
        - Portfolio Sharpe Ratio
        - Covariance/Correlation (if multiple stocks)
        """
        if not stocks:
            return {}
        
        try:
            # Weighted portfolio return
            weights = np.array([s['allocation_pct'] / 100 for s in stocks])
            returns = np.array([s['annual_return'] for s in stocks])
            volatilities = np.array([s['volatility'] for s in stocks])
            
            portfolio_return = np.sum(weights * returns)
            
            # For simplicity, assume 0.5 correlation between stocks
            # In a full implementation, you'd calculate actual correlation matrix
            avg_correlation = 0.5
            
            # Portfolio volatility with correlation
            portfolio_variance = 0
            for i, w_i in enumerate(weights):
                for j, w_j in enumerate(weights):
                    if i == j:
                        portfolio_variance += (w_i ** 2) * (volatilities[i] ** 2)
                    else:
                        portfolio_variance += w_i * w_j * volatilities[i] * volatilities[j] * avg_correlation
            
            portfolio_volatility = np.sqrt(portfolio_variance)
            
            # Portfolio Sharpe Ratio
            portfolio_sharpe = (portfolio_return - 6) / portfolio_volatility if portfolio_volatility > 0 else 0
            
            # Minimum variance calculation (theoretical optimal weights)
            # Simplified: inverse volatility weighting
            inv_vol = 1 / volatilities
            min_var_weights = inv_vol / np.sum(inv_vol)
            
            return {
                'expected_return': round(portfolio_return, 2),
                'portfolio_volatility': round(portfolio_volatility, 2),
                'sharpe_ratio': round(portfolio_sharpe, 2),
                'avg_correlation': avg_correlation,
                'min_variance_possible': round(np.min(volatilities), 2),
                'diversification_benefit': round(np.mean(volatilities) - portfolio_volatility, 2)
            }
            
        except Exception as e:
            logger.warning(f"Portfolio metrics calculation failed: {e}")
            return {}
