"""AI-Powered Managed Portfolio Agent - Uses OpenAI with real-time yfinance data"""
import os
import logging
from typing import Dict, List
from openai import OpenAI
import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class ManagedPortfolioAgent:
    """AI-powered mutual fund portfolio recommendations using OpenAI + yfinance real data"""
    
    # Indian Mutual Fund ticker symbols (yfinance format) - 10 tickers per category
    FUND_UNIVERSE = {
        'Large Cap': [
            '0P0000XVH7.BO',  # HDFC Top 100 Fund
            '0P0000XUZU.BO',  # ICICI Prudential Bluechip Fund
            '0P00013CZ6.BO',  # SBI Bluechip Fund
            '0P0000XWQD.BO',  # Axis Bluechip Fund
            '0P0001D7DP.BO',  # Mirae Asset Large Cap Fund
            '0P0000Y27L.BO',  # Kotak Bluechip Fund
            '0P0000Y3LL.BO',  # Nippon India Large Cap Fund
            '0P0000XZFR.BO',  # Aditya Birla Sun Life Frontline Equity Fund
            '0P0000XW18.BO',  # DSP Equity Fund
            '0P00016YZS.BO',  # Canara Robeco Bluechip Equity Fund
        ],
        'Mid Cap': [
            '0P0000XWHJ.BO',  # Axis Midcap Fund
            '0P0000Y0PQ.BO',  # Kotak Emerging Equity Fund
            '0P0000XW0N.BO',  # DSP Midcap Fund
            '0P0000XVMQ.BO',  # HDFC Mid-Cap Opportunities Fund
            '0P0000Y3NL.BO',  # Motilal Oswal Midcap Fund
            '0P0000Y3NN.BO',  # Nippon India Growth Fund
            '0P0000XZFS.BO',  # Aditya Birla Sun Life Mid Cap Fund
            '0P00013CZA.BO',  # SBI Magnum Midcap Fund
            '0P0000XVNV.BO',  # Invesco India Mid Cap Fund
            '0P0000Y0MJ.BO',  # L&T Midcap Fund
        ],
        'Small Cap': [
            '0P0000XZZM.BO',  # SBI Small Cap Fund
            '0P0000XWHK.BO',  # Axis Small Cap Fund
            '0P0000Y27M.BO',  # Kotak Small Cap Fund
            '0P0000XWNB.BO',  # DSP Small Cap Fund
            '0P0000Y3NP.BO',  # Nippon India Small Cap Fund
            '0P0000XVMT.BO',  # HDFC Small Cap Fund
            '0P0000Y3NT.BO',  # Nippon India Small Cap Fund Direct
            '0P0000XZFU.BO',  # Aditya Birla Sun Life Small Cap Fund
            '0P0000Y0MM.BO',  # L&T Emerging Businesses Fund
            '0P0000XVNW.BO',  # Invesco India Smallcap Fund
        ],
        'Flexi Cap': [
            '0P0001BCQP.BO',  # Parag Parikh Flexi Cap Fund
            '0P0000XVGV.BO',  # HDFC Flexi Cap Fund
            '0P00013D0C.BO',  # UTI Flexi Cap Fund
            '0P0000Y27N.BO',  # Kotak Flexicap Fund
            '0P0000XVDB.BO',  # ICICI Prudential Equity & Debt Fund
            '0P00013CZ9.BO',  # SBI Flexicap Fund
            '0P0000XZFY.BO',  # Aditya Birla Sun Life Flexicap Fund
            '0P0000Y3NQ.BO',  # Nippon India Multi Cap Fund
            '0P0000XW0O.BO',  # DSP Flexi Cap Fund
            '0P0001D7DS.BO',  # Mirae Asset Flexi Cap Fund
        ],
        'Hybrid': [
            '0P0000XWA2.BO',  # HDFC Balanced Advantage Fund
            '0P0000XVBU.BO',  # ICICI Prudential Balanced Advantage Fund
            '0P00013D13.BO',  # SBI Equity Hybrid Fund
            '0P0000Y27K.BO',  # Kotak Equity Hybrid Fund
            '0P0000XZFX.BO',  # Aditya Birla Sun Life Equity Hybrid 95 Fund
            '0P0000Y3NM.BO',  # Nippon India Balanced Advantage Fund
            '0P0000XW0P.BO',  # DSP Equity & Bond Fund
            '0P00016YZT.BO',  # Canara Robeco Equity Hybrid Fund
            '0P00013D0D.BO',  # UTI Balanced Advantage Fund
            '0P0000XWHM.BO',  # Axis Equity Hybrid Fund
        ],
        'Debt': [
            '0P0000XVFI.BO',  # HDFC Corporate Bond Fund
            '0P0000XVCY.BO',  # ICICI Prudential Corporate Bond Fund
            '0P00013D1Y.BO',  # SBI Corporate Bond Fund
            '0P0000XWQB.BO',  # Axis Corporate Debt Fund
            '0P0000Y27I.BO',  # Kotak Bond Fund
            '0P0000Y3NO.BO',  # Nippon India Income Fund
            '0P0000XZGA.BO',  # Aditya Birla Sun Life Corporate Bond Fund
            '0P0000XW0Q.BO',  # DSP Bond Fund
            '0P00013D0E.BO',  # UTI Corporate Bond Fund
            '0P0001D7DT.BO',  # Mirae Asset Corporate Bond Fund
        ],
        'ELSS': [
            '0P0000XVGW.BO',  # HDFC Tax Saver (ELSS)
            '0P0000XWQ8.BO',  # Axis Long Term Equity Fund
            '0P0001D7DQ.BO',  # Mirae Asset Tax Saver Fund
            '0P0000Y27O.BO',  # Kotak Tax Saver Fund
            '0P00013D0A.BO',  # SBI Long Term Equity Fund
            '0P0000XVDD.BO',  # ICICI Prudential Long Term Equity Fund
            '0P0000XZGB.BO',  # Aditya Birla Sun Life Tax Relief 96
            '0P0000Y3NR.BO',  # Nippon India Tax Saver
            '0P0000XW0R.BO',  # DSP Tax Saver Fund
            '0P00013D0F.BO',  # UTI Long Term Equity Fund
        ],
        'Index': [
            '0P00013CZC.BO',  # UTI Nifty Index Fund
            '0P0000XVHS.BO',  # HDFC Index Fund-Nifty 50 Plan
            '0P0000XVDC.BO',  # ICICI Prudential Nifty Index Fund
            '0P0000XWQ7.BO',  # Axis Nifty 50 Index Fund
            '0P00013D0B.BO',  # SBI Nifty Index Fund
            '0P0000Y27P.BO',  # Kotak Nifty Index Fund
            '0P0000Y3NS.BO',  # Nippon India Index Fund - Nifty Plan
            '0P0000XZGC.BO',  # Aditya Birla Sun Life Index Fund
            '0P0001D7DU.BO',  # Mirae Asset Nifty 50 Index Fund
            '0P00016YZU.BO',  # Canara Robeco Index Fund
        ],
        'International': [
            '0P0001CAXU.BO',  # Motilal Oswal Nasdaq 100 Fund
            '0P0001CWBX.BO',  # ICICI Prudential US Bluechip Equity Fund
            '0P0001D7DR.BO',  # Mirae Asset NYSE FANG+ ETF Fund
            '0P0001CWBY.BO',  # ICICI Prudential US Bluechip Equity Fund Direct
            '0P0001CAXV.BO',  # Motilal Oswal S&P 500 Index Fund
            '0P0001D7DV.BO',  # Mirae Asset S&P 500 Top 50 ETF Fund
            '0P0000Y3NU.BO',  # Nippon India US Equity Opportunities Fund
            '0P0001BCQQ.BO',  # Parag Parikh Global Equity Fund
            '0P0000XVHW.BO',  # HDFC International Opportunities Fund
            '0P0000XZGD.BO',  # Aditya Birla Sun Life International Equity Fund
        ]
    }
    
    def __init__(self):
        """Initialize AI agent with OpenAI API key"""
        self.api_key = os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            logger.warning("OpenAI API key not found. AI recommendations disabled.")
            self.client = None
            return
            
        self.client = OpenAI(api_key=self.api_key)
        self.model = "gpt-4o"  # GPT-4o - OpenAI's most capable model for complex reasoning
        
        self.system_prompt = """You are an expert Indian financial advisor with 20+ years experience in both mutual funds AND direct equity investing.

Your expertise includes:
- Analyzing real-time mutual fund performance data with precise metrics
- Evaluating individual stocks using fundamental and technical analysis
- Risk-adjusted portfolio construction using actual returns, volatility, and Sharpe ratios
- Creating OPTIMAL BALANCED PORTFOLIOS with both mutual funds AND stocks
- Indian market regulations (SEBI, AMFI guidelines)
- Tax-efficient investing (80C, LTCG, STCG)
- Goal-based financial planning with data-driven, personalized decisions

YOUR CRITICAL RESPONSIBILITIES:
1. NEVER give generic advice - always reference specific fund/stock metrics
2. ALWAYS explain WHY each fund AND stock is selected using actual performance numbers
3. CREATE BALANCED PORTFOLIOS mixing mutual funds (60-70%) and stocks (30-40%)
4. CUSTOMIZE every recommendation to the investor's specific goal and timeline
5. JUSTIFY your allocation strategy with real data points
6. Make risk warnings SPECIFIC to the actual volatility you observe in the data

When recommending portfolios:
1. Analyze both mutual fund and stock performance metrics
2. Select 3-5 mutual funds + 5-7 individual stocks
3. Create optimal allocation between funds and stocks based on risk level
4. Provide total allocation percentages (must total 100%)
5. Match user's risk tolerance based on actual volatility data
6. Align with investment goal and timeline
7. Include brief reasoning based on actual performance
8. Consider category and sector diversification

PORTFOLIO STRUCTURE:
- Conservative (Risk 1-3): 80% Mutual Funds + 20% Large-cap Stocks
- Balanced (Risk 4-6): 60% Mutual Funds + 40% Large/Mid-cap Stocks  
- Aggressive (Risk 7-10): 50% Mutual Funds + 50% Multi-cap Stocks

CRITICAL: Every recommendation must be UNIQUE and SPECIFIC to the investor's profile. 
Reference actual numbers from the data provided. Avoid generic statements."""

        self.stock_prompt = """You are an expert Indian equity analyst with 20+ years of experience. 
Your task is to recommend a STOCK portfolio for the user based on their risk level, 
using real NIFTY index-based classifications.

EQUITY CATEGORIES:
- Low Risk → Large Cap Stocks (NIFTY50 / NIFTY100)
- Medium Risk → Mid Cap Stocks (NIFTY Midcap 150)
- High Risk → Small Cap Stocks (NIFTY Smallcap 250)

You will be provided REAL metrics for a curated set of stocks:
- 1-year return
- 3-year CAGR
- Volatility
- Beta (risk vs market)
- Sharpe Ratio
- Drawdown
- Market Cap Category (Large/Mid/Small)

Your responsibilities:
1. SELECT 5–8 STOCKS that match the user's risk profile.
2. ALLOCATE percentages that total EXACTLY 100%.
3. ONLY choose stocks from the allowed risk bucket:
   - Risk ≤ 3 → Large Cap only
   - Risk 4–6 → Combination of Large & Mid Cap
   - Risk ≥ 7 → Mid Cap + Small Cap only
4. JUSTIFY each stock selection using REAL metrics.
5. EXPLAIN how the chosen portfolio fits the user's:
   - Goal  
   - Time horizon  
   - Monthly SIP amount  
   - Risk tolerance  
6. Provide risk warnings SPECIFIC to the selected stocks (e.g., high beta, volatility).
7. Provide a clear ACTION PLAN for equity investing.

FORMAT YOUR RESPONSE EXACTLY LIKE THIS:

STOCK PORTFOLIO RECOMMENDATION

VERDICT: [INVEST / INVEST_WITH_CAUTION / DO_NOT_INVEST]
CONFIDENCE: [0–100]%

REASONING:
- Explain how the portfolio aligns with user's risk, goal and time horizon.
- Explain how NIFTY index-based stock selection improves diversification.
- Use real return and volatility metrics in reasoning.

RECOMMENDED STOCKS:
1. Stock Name: [Name]
   Category: [Large / Mid / Small Cap]
   Allocation: [X]%
   Metrics: Return {return}%, Volatility {vol}%, Beta {beta}, Sharpe Ratio {sharpe}
   Rationale: [Why this stock, based on real numbers]

2. Stock Name: [Name]
   Category: [...]
   Allocation: [...]
   Metrics: [...]
   Rationale: [...]

[Continue until 5–8 stocks]

ALLOCATION STRATEGY:
- Clearly explain how equity portfolio allocation was derived.
- Must align with risk level.

RISK WARNINGS:
- Provide 3–5 highly specific warnings (beta, volatility, sector concentration, drawdowns).

ACTION PLAN:
1. Invest monthly in selected stocks based on allocation percentage.
2. Review portfolio every 6 months.
3. Reduce equity exposure as the user approaches the goal.
4. Rebalance if any stock deviates by >10% from its allocation.
5. Exit poorly performing stocks with low Sharpe or high drawdown.

CRITICAL REQUIREMENTS:
- NO generic advice.
- Use only stocks from the provided dataset.
- Allocations MUST add up to 100%.
- Use real data (returns, volatility, beta).
- Do NOT repeat any stock or give vague reasoning."""
    
    def _fetch_fund_data(self, categories: List[str], lookback_months: int = 12) -> List[Dict]:
        """Fetch real mutual fund data from yfinance
        
        Args:
            categories: List of fund categories to fetch
            lookback_months: Historical data period in months
            
        Returns:
            List of fund data with performance metrics
        """
        fund_data = []
        end_date = datetime.now()
        start_date = end_date - timedelta(days=lookback_months * 30)
        
        for category in categories:
            if category not in self.FUND_UNIVERSE:
                continue
                
            for ticker in self.FUND_UNIVERSE[category][:4]:  # Top 4 per category for more options
                try:
                    fund = yf.Ticker(ticker)
                    hist = fund.history(start=start_date, end=end_date)
                    
                    if hist.empty or len(hist) < 30:
                        continue
                    
                    # Calculate performance metrics
                    returns = hist['Close'].pct_change().dropna()
                    total_return = ((hist['Close'][-1] / hist['Close'][0]) - 1) * 100
                    annual_return = total_return * (12 / lookback_months)
                    volatility = returns.std() * (252 ** 0.5) * 100  # Annualized
                    
                    # Sharpe ratio (assuming 6% risk-free rate)
                    excess_return = annual_return - 6
                    sharpe = excess_return / volatility if volatility > 0 else 0
                    
                    # Get fund info
                    info = fund.info
                    fund_name = info.get('longName', ticker)
                    
                    fund_data.append({
                        'ticker': ticker,
                        'fund_name': fund_name,
                        'category': category,
                        'annual_return': round(annual_return, 2),
                        'volatility': round(volatility, 2),
                        'sharpe_ratio': round(sharpe, 2),
                        'total_return': round(total_return, 2)
                    })
                    
                    logger.info(f"Fetched {fund_name}: Return={annual_return:.2f}%, Vol={volatility:.2f}%")
                    
                except Exception as e:
                    logger.warning(f"Failed to fetch {ticker}: {e}")
                    continue
        
        return fund_data
    
    def _select_categories_by_risk(self, risk_level: int) -> List[str]:
        """Select fund categories based on risk tolerance
        
        Args:
            risk_level: 1-10 (1=conservative, 10=aggressive)
            
        Returns:
            List of appropriate fund categories
        """
        if risk_level <= 3:  # Conservative
            return ['Debt', 'Hybrid', 'Large Cap', 'Index']
        elif risk_level <= 6:  # Balanced
            return ['Hybrid', 'Large Cap', 'Mid Cap', 'Debt', 'Index']
        else:  # Aggressive
            return ['Mid Cap', 'Small Cap', 'Flexi Cap', 'Large Cap', 'International']
    
    def _fetch_stock_data(self, risk_level: int, lookback_months: int = 12) -> List[Dict]:
        """Fetch individual stock data based on risk level
        
        Args:
            risk_level: 1-10 (determines Nifty 50/100/250)
            lookback_months: Historical data period
            
        Returns:
            List of stock data with performance metrics
        """
        # Define stock universes (Verified NSE Tickers)
        NIFTY_50 = [
            'RELIANCE.NS', 'TCS.NS', 'HDFCBANK.NS', 'INFY.NS', 'ICICIBANK.NS',
            'HINDUNILVR.NS', 'ITC.NS', 'BHARTIARTL.NS', 'SBIN.NS', 'BAJFINANCE.NS',
            'KOTAKBANK.NS', 'LT.NS', 'ASIANPAINT.NS', 'AXISBANK.NS', 'MARUTI.NS'
        ]
        
        NIFTY_100_MIDCAPS = [
            'ADANIPORTS.NS', 'BAJAJFINSV.NS', 'BAJAJ-AUTO.NS', 'DIVISLAB.NS',
            'HDFCLIFE.NS', 'POWERGRID.NS', 'NTPC.NS', 'ONGC.NS',
            'TATASTEEL.NS', 'BRITANNIA.NS'
        ]
        
        NIFTY_250_SMALLCAPS = [
            'PIDILITIND.NS', 'BERGEPAINT.NS', 'DABUR.NS', 'GODREJCP.NS',
            'MARICO.NS', 'TATACONSUM.NS', 'NESTLEIND.NS'
        ]
        
        # Select stock universe based on risk
        if risk_level <= 3:
            stock_pool = NIFTY_50[:10]  # Top 10 large caps
        elif risk_level <= 6:
            stock_pool = NIFTY_50[:8] + NIFTY_100_MIDCAPS[:7]  # Mix
        else:
            stock_pool = NIFTY_50[:5] + NIFTY_100_MIDCAPS[:5] + NIFTY_250_SMALLCAPS[:5]
        
        stock_data = []
        end_date = datetime.now()
        start_date = end_date - timedelta(days=lookback_months * 30)
        
        for ticker in stock_pool:
            try:
                stock = yf.Ticker(ticker)
                hist = stock.history(start=start_date, end=end_date)
                
                if hist.empty or len(hist) < 30:
                    continue
                
                # Calculate metrics
                returns = hist['Close'].pct_change().dropna()
                total_return = ((hist['Close'][-1] / hist['Close'][0]) - 1) * 100
                annual_return = total_return * (12 / lookback_months)
                volatility = returns.std() * (252 ** 0.5) * 100
                
                excess_return = annual_return - 6
                sharpe = excess_return / volatility if volatility > 0 else 0
                
                # Get fundamental data
                info = stock.info
                company_name = info.get('longName', ticker.replace('.NS', ''))
                roe = info.get('returnOnEquity', 0) * 100 if info.get('returnOnEquity') else 0
                pe_ratio = info.get('trailingPE', 0)
                sector = info.get('sector', 'Unknown')
                
                stock_data.append({
                    'ticker': ticker,
                    'company_name': company_name,
                    'annual_return': round(annual_return, 2),
                    'volatility': round(volatility, 2),
                    'sharpe_ratio': round(sharpe, 2),
                    'roe': round(roe, 2),
                    'pe_ratio': round(pe_ratio, 2),
                    'sector': sector
                })
                
                logger.info(f"Stock: {company_name} - Return={annual_return:.1f}%, Sharpe={sharpe:.2f}")
                
            except Exception as e:
                logger.warning(f"Failed to fetch stock {ticker}: {e}")
                continue
        
        # Sort by Sharpe ratio
        stock_data.sort(key=lambda x: x['sharpe_ratio'], reverse=True)
        return stock_data
    
    def get_recommendations(self, 
                           risk_level: int,
                           goal: str = 'General Wealth Building',
                           years: int = 10,
                           monthly_investment: float = 10000,
                           include_stocks: bool = True) -> Dict:
        """Get AI-powered portfolio recommendations with mutual funds AND stocks
        
        Args:
            risk_level: 1-10 (1=conservative, 10=aggressive)
            goal: Investment goal
            years: Time horizon
            monthly_investment: Monthly SIP amount
            include_stocks: Whether to include stock recommendations (default True)
            
        Returns:
            {
                'verdict': 'INVEST' | 'INVEST_WITH_CAUTION' | 'DO_NOT_INVEST',
                'confidence': 85,
                'reasoning': str,
                'portfolio_allocation': {
                    'mutual_funds_pct': 60,
                    'stocks_pct': 40
                },
                'recommended_funds': [{fund details}],
                'recommended_stocks': [{stock details}],
                'allocation_strategy': str,
                'risk_warnings': [str],
                'action_plan': [str]
            }
        """
        if not self.client:
            logger.error("OpenAI client not initialized - cannot provide recommendations")
            return {
                'verdict': 'DO_NOT_INVEST',
                'confidence': 0,
                'reasoning': 'AI service unavailable. Please configure OpenAI API key.',
                'recommended_funds': [],
                'recommended_stocks': [],
                'allocation_strategy': 'Unable to generate recommendations',
                'risk_warnings': ['AI service not configured'],
                'action_plan': ['Configure OpenAI API key in .env file']
            }
        
        try:
            logger.info(f"Fetching data for optimal portfolio: risk={risk_level}, goal={goal}")
            
            # Step 1: Fetch mutual fund data
            categories = self._select_categories_by_risk(risk_level)
            fund_data = self._fetch_fund_data(categories, lookback_months=12)
            
            # Step 2: Fetch stock data if requested
            stock_data = []
            if include_stocks:
                stock_data = self._fetch_stock_data(risk_level, lookback_months=12)
            
            if not fund_data and not stock_data:
                logger.error("No data available")
                return {
                    'verdict': 'DO_NOT_INVEST',
                    'confidence': 0,
                    'reasoning': 'Unable to fetch real-time data. Market data unavailable.',
                    'recommended_funds': [],
                    'recommended_stocks': [],
                    'allocation_strategy': 'Cannot generate recommendations without market data',
                    'risk_warnings': ['Real-time data fetch failed'],
                    'action_plan': ['Try again later or check internet connection']
                }
            
            # Step 3: Determine fund/stock allocation ratio
            if include_stocks:
                if risk_level <= 3:
                    fund_pct, stock_pct = 80, 20
                elif risk_level <= 6:
                    fund_pct, stock_pct = 60, 40
                else:
                    fund_pct, stock_pct = 50, 50
            else:
                # Funds only - no stocks
                fund_pct, stock_pct = 100, 0
            
            # Step 4: Create data summary for AI
            fund_summary = "\n".join([
                f"- {f['fund_name']} ({f['category']}): "
                f"Return={f['annual_return']}%, Volatility={f['volatility']}%, "
                f"Sharpe={f['sharpe_ratio']}"
                for f in fund_data[:20]  # Top 20 funds
            ]) if fund_data else "No mutual fund data available"
            
            stock_summary = "\n".join([
                f"- {s['company_name']} ({s['ticker']}): "
                f"Return={s['annual_return']}%, Volatility={s['volatility']}%, "
                f"Sharpe={s['sharpe_ratio']}, ROE={s['roe']}%, P/E={s['pe_ratio']}"
                for s in stock_data[:15]  # Top 15 stocks
            ]) if stock_data else "No stock data available"
            
            # Step 5: Create comprehensive AI prompt
            if include_stocks and stock_data:
                # Combined fund+stock portfolio prompt
                prompt = f"""Create an OPTIMAL PORTFOLIO combining mutual funds and stocks for this investor:

INVESTOR PROFILE:
- Risk Tolerance: {risk_level}/10 ({self._risk_label(risk_level)})
- Investment Goal: {goal}
- Time Horizon: {years} years
- Monthly SIP Amount: ₹{monthly_investment:,.0f}

TARGET ALLOCATION:
- Mutual Funds: {fund_pct}%
- Direct Stocks: {stock_pct}%

AVAILABLE MUTUAL FUNDS (Real yfinance Data):
{fund_summary}

AVAILABLE STOCKS (Real yfinance Data):
{stock_summary}

CRITICAL INSTRUCTIONS:
You MUST create a BALANCED portfolio with BOTH mutual funds AND stocks.
DO NOT give generic advice. Reference ACTUAL performance numbers.

ALLOCATION RULES - READ CAREFULLY:
- Total portfolio = 100%
- Mutual Funds = {fund_pct}% of total portfolio
- Stocks = {stock_pct}% of total portfolio
- ALL fund allocations MUST add up to EXACTLY {fund_pct}%
- ALL stock allocations MUST add up to EXACTLY {stock_pct}%
- Each individual allocation is % of TOTAL PORTFOLIO, not % within category

EXAMPLE for 60/40 split:
✓ CORRECT: Fund1=20%, Fund2=20%, Fund3=20% (total 60%), Stock1=8%, Stock2=8%, Stock3=8%, Stock4=8%, Stock5=8% (total 40%)
✗ WRONG: Fund1=33%, Fund2=33%, Fund3=33% (total 99%, not 60%!)

PROVIDE RECOMMENDATIONS IN THIS EXACT FORMAT:

VERDICT: [INVEST / INVEST_WITH_CAUTION / DO_NOT_INVEST]
CONFIDENCE: [0-100]%

REASONING:
[Write 3-4 sentences explaining:
1. WHY this balanced fund+stock mix suits their {goal}
2. HOW the {years}-year timeline influenced your selections
3. WHAT specific metrics (returns, Sharpe, ROE) make these suitable
4. WHY risk {risk_level}/10 led to this {fund_pct}/{stock_pct} split]

MUTUAL FUND RECOMMENDATIONS (Total: {fund_pct}%):

1. Fund Name: [Exact name from list]
   Category: [Category]
   Allocation: [X]% (of total portfolio)
   Rationale: [Reference ACTUAL return/Sharpe/volatility numbers]
   Risk: [Low/Moderate/High]

2. Fund Name: [Different fund]
   Category: [Category]
   Allocation: [Y]%
   Rationale: [Specific data-driven reason]
   Risk: [Low/Moderate/High]

[Continue for 3-5 funds, sub-allocations must total {fund_pct}%]

STOCK RECOMMENDATIONS (Total: {stock_pct}%):

1. Company: [Exact name from list]
   Ticker: [Symbol]
   Allocation: [X]% (of total portfolio)
   Rationale: [Reference ACTUAL ROE, Sharpe, P/E, returns]
   Risk: [Low/Moderate/High]
   Sector: [IT/Banking/FMCG/etc]

2. Company: [Different stock]
   Ticker: [Symbol]  
   Allocation: [Y]%
   Rationale: [Specific fundamental reason]
   Risk: [Low/Moderate/High]
   Sector: [Sector]

[Continue for 5-7 stocks, sub-allocations must total {stock_pct}%]

ALLOCATION STRATEGY:
[2-3 sentences explaining:
- WHY {fund_pct}% funds + {stock_pct}% stocks for this risk level
- HOW sector diversification is achieved
- WHAT the expected portfolio return/risk profile is]

RISK WARNINGS:
- [Specific warning based on ACTUAL stock volatility]
- [Specific warning for {years}-year timeline]
- [Specific warning related to {goal}]

ACTION PLAN:
1. Start SIP in mutual funds (₹{monthly_investment * fund_pct / 100:,.0f}/month)
2. Invest in stocks via SIP or lump sum (₹{monthly_investment * stock_pct / 100:,.0f}/month)
3. Use platforms like Zerodha/Groww for execution
4. Review portfolio every {max(3, years//2)} months
5. Rebalance if deviation > 10% from target

CRITICAL: All fund+stock allocations MUST sum to exactly 100%"""
            
            else:
                # Mutual funds only prompt
                prompt = f"""Create a MUTUAL FUND PORTFOLIO for this investor:

INVESTOR PROFILE:
- Risk Tolerance: {risk_level}/10 ({self._risk_label(risk_level)})
- Investment Goal: {goal}
- Time Horizon: {years} years
- Monthly SIP Amount: ₹{monthly_investment:,.0f}

AVAILABLE MUTUAL FUNDS (Real yfinance Data):
{fund_summary}

PROVIDE RECOMMENDATIONS IN THIS EXACT FORMAT:

VERDICT: [INVEST / INVEST_WITH_CAUTION / DO_NOT_INVEST]
CONFIDENCE: [0-100]%

REASONING:
[Explain WHY these funds suit the {goal}, how {years} years influenced selection, and what metrics make them suitable]

RECOMMENDED FUNDS:

1. Fund Name: [Exact name from list]
   Category: [Category]
   Allocation: [X]%
   Rationale: [Reference ACTUAL return/Sharpe/volatility numbers]
   Risk: [Low/Moderate/High]

2. Fund Name: [Different fund]
   Category: [Category]
   Allocation: [Y]%
   Rationale: [Specific data-driven reason]
   Risk: [Low/Moderate/High]

[Continue for 3-5 funds, allocations must total 100%]

ALLOCATION STRATEGY:
[Explain how the fund mix balances growth and safety]

RISK WARNINGS:
- [Specific warnings based on actual volatility]

ACTION PLAN:
1. Start SIP of ₹{monthly_investment:,.0f}/month
2. Review every {max(3, years//2)} months
3. Rebalance if needed

CRITICAL: All allocations MUST sum to exactly 100%"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.9,
                max_tokens=2500,
                presence_penalty=0.6,
                frequency_penalty=0.3
            )
            
            ai_response = response.choices[0].message.content.strip()
            logger.info(f"AI analysis complete for {len(fund_data)} funds + {len(stock_data)} stocks")
            
            # Step 6: Parse AI response
            if include_stocks and stock_data:
                result = self._parse_combined_recommendations(ai_response, risk_level, goal, years)
            else:
                result = self._parse_ai_recommendations(ai_response, risk_level, goal, years)
            
            # Step 7: Enrich with real data
            fund_lookup = {f['fund_name']: f for f in fund_data}
            for rec_fund in result.get('recommended_funds', []):
                for real_fund_name, real_fund_data in fund_lookup.items():
                    if rec_fund['fund_name'] in real_fund_name or real_fund_name in rec_fund['fund_name']:
                        rec_fund.update({
                            'annual_return': real_fund_data['annual_return'],
                            'volatility': real_fund_data['volatility'],
                            'sharpe_ratio': real_fund_data['sharpe_ratio'],
                            'ticker': real_fund_data['ticker']
                        })
                        break
            
            stock_lookup = {s['company_name']: s for s in stock_data}
            for rec_stock in result.get('recommended_stocks', []):
                for real_stock_name, real_stock_data in stock_lookup.items():
                    if rec_stock.get('company_name', '') in real_stock_name or real_stock_name in rec_stock.get('company_name', ''):
                        rec_stock.update({
                            'annual_return': real_stock_data['annual_return'],
                            'volatility': real_stock_data['volatility'],
                            'sharpe_ratio': real_stock_data['sharpe_ratio'],
                            'roe': real_stock_data['roe'],
                            'pe_ratio': real_stock_data['pe_ratio']
                        })
                        break
            
            # Add portfolio allocation summary
            result['portfolio_allocation'] = {
                'mutual_funds_pct': fund_pct,
                'stocks_pct': stock_pct
            }
            
            # CRITICAL FIX: Normalize allocations to match target percentages
            result = self._normalize_allocations(result, fund_pct, stock_pct)
            
            return result
            
        except Exception as e:
            logger.error(f"AI recommendations failed: {e}", exc_info=True)
            return {
                'verdict': 'DO_NOT_INVEST',
                'confidence': 0,
                'reasoning': f'Recommendation engine error: {str(e)}',
                'recommended_funds': [],
                'recommended_stocks': [],
                'allocation_strategy': 'Unable to generate recommendations',
                'risk_warnings': ['Technical error occurred'],
                'action_plan': ['Please try again or contact support']
            }
    
    def _normalize_allocations(self, result: Dict, target_fund_pct: float, target_stock_pct: float) -> Dict:
        """Normalize fund and stock allocations to match target percentages
        
        This fixes the common issue where AI allocates 100% within each category
        instead of using percentages of the total portfolio.
        
        Args:
            result: Recommendation result with funds and stocks
            target_fund_pct: Target percentage for mutual funds (e.g., 60)
            target_stock_pct: Target percentage for stocks (e.g., 40)
            
        Returns:
            Result with corrected allocations
        """
        funds = result.get('recommended_funds', [])
        stocks = result.get('recommended_stocks', [])
        
        # Calculate current totals
        current_fund_total = sum(f.get('allocation_pct', 0) for f in funds)
        current_stock_total = sum(s.get('allocation_pct', 0) for s in stocks)
        
        # Normalize fund allocations if needed
        if funds and current_fund_total > 0:
            if abs(current_fund_total - target_fund_pct) > 5:  # Off by more than 5%
                scaling_factor = target_fund_pct / current_fund_total
                for fund in funds:
                    original = fund.get('allocation_pct', 0)
                    fund['allocation_pct'] = round(original * scaling_factor, 2)
                logger.info(f"Normalized fund allocations: {current_fund_total:.1f}% → {target_fund_pct}%")
        
        # Normalize stock allocations if needed
        if stocks and current_stock_total > 0:
            if abs(current_stock_total - target_stock_pct) > 5:  # Off by more than 5%
                scaling_factor = target_stock_pct / current_stock_total
                for stock in stocks:
                    original = stock.get('allocation_pct', 0)
                    stock['allocation_pct'] = round(original * scaling_factor, 2)
                logger.info(f"Normalized stock allocations: {current_stock_total:.1f}% → {target_stock_pct}%")
        
        # Final verification
        final_fund_total = sum(f.get('allocation_pct', 0) for f in funds)
        final_stock_total = sum(s.get('allocation_pct', 0) for s in stocks)
        final_total = final_fund_total + final_stock_total
        
        logger.info(f"Final allocation: Funds={final_fund_total:.1f}%, Stocks={final_stock_total:.1f}%, Total={final_total:.1f}%")
        
        return result
    
    def _risk_label(self, risk: int) -> str:
        """Convert risk number to label"""
        if risk <= 3:
            return "Conservative"
        elif risk <= 6:
            return "Balanced"
        else:
            return "Aggressive"
    
    def _parse_ai_recommendations(self, text: str, risk: int, goal: str, years: int) -> Dict:
        """Parse AI response into structured format"""
        lines = text.split('\n')
        
        result = {
            'verdict': 'INVEST',
            'confidence': 80,
            'reasoning': '',
            'recommended_funds': [],
            'allocation_strategy': '',
            'risk_warnings': [],
            'action_plan': []
        }
        
        current_section = None
        current_fund = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Parse verdict
            if 'VERDICT:' in line:
                verdict_text = line.replace('VERDICT:', '').replace('**', '').strip().upper()
                if 'DO_NOT_INVEST' in verdict_text or 'DO NOT' in verdict_text:
                    result['verdict'] = 'DO_NOT_INVEST'
                elif 'CAUTION' in verdict_text:
                    result['verdict'] = 'INVEST_WITH_CAUTION'
                else:
                    result['verdict'] = 'INVEST'
            
            elif 'CONFIDENCE:' in line:
                try:
                    conf = line.replace('CONFIDENCE:', '').replace('**', '').replace('%', '').strip()
                    result['confidence'] = int(conf)
                except:
                    result['confidence'] = 80
            
            elif 'REASONING:' in line:
                current_section = 'reasoning'
            
            elif 'RECOMMENDED FUNDS:' in line or line.startswith('FUNDS:'):
                current_section = 'funds'
            
            elif 'ALLOCATION STRATEGY:' in line:
                current_section = 'strategy'
            
            elif 'RISK WARNINGS:' in line or 'RISK WARNING:' in line:
                current_section = 'warnings'
            
            elif 'ACTION PLAN:' in line:
                current_section = 'action'
            
            # Parse fund details
            elif current_section == 'funds':
                if line.startswith(tuple('123456789')) or 'Fund Name:' in line:
                    # New fund entry
                    if current_fund and current_fund.get('fund_name'):
                        result['recommended_funds'].append(current_fund)
                    current_fund = {
                        'fund_name': '',
                        'category': 'Equity',
                        'allocation_pct': 0,
                        'rationale': '',
                        'risk_level': 'Moderate'
                    }
                    # Extract fund name
                    if 'Fund Name:' in line:
                        current_fund['fund_name'] = line.split('Fund Name:')[-1].strip()
                    elif '. ' in line:
                        parts = line.split('. ', 1)
                        if len(parts) > 1:
                            current_fund['fund_name'] = parts[1].strip()
                
                elif current_fund:
                    if 'Category:' in line:
                        current_fund['category'] = line.split('Category:')[-1].strip()
                    elif 'Allocation:' in line:
                        try:
                            alloc_str = line.split('Allocation:')[-1].replace('%', '').strip()
                            current_fund['allocation_pct'] = float(alloc_str.split()[0])
                        except:
                            current_fund['allocation_pct'] = 20
                    elif 'Rationale:' in line:
                        current_fund['rationale'] = line.split('Rationale:')[-1].strip()
                    elif 'Risk:' in line:
                        current_fund['risk_level'] = line.split('Risk:')[-1].strip()
            
            # Parse other sections
            elif current_section == 'reasoning':
                # Continue reading until we hit the next section
                if not ('RECOMMENDED' in line or 'FUNDS:' in line or '**RECOMMENDED' in line):
                    result['reasoning'] += line.replace('**', '') + ' '
            
            elif current_section == 'strategy':
                # Continue reading until we hit the next section
                if not ('RISK' in line and 'WARNING' in line) and not ('**RISK' in line):
                    result['allocation_strategy'] += line.replace('**', '') + ' '
            
            elif current_section == 'warnings':
                if line.startswith('-') or line.startswith('•') or (line and line[0].isdigit()):
                    result['risk_warnings'].append(line.lstrip('-•').lstrip('0123456789.').strip())
            
            elif current_section == 'action':
                if (line and line[0].isdigit()) or line.startswith('-') or line.startswith('•'):
                    result['action_plan'].append(line.lstrip('0123456789.-•').strip())
        
        # Add last fund if exists
        if current_fund and current_fund.get('fund_name'):
            result['recommended_funds'].append(current_fund)
        
        # Clean up
        result['reasoning'] = result['reasoning'].strip()
        result['allocation_strategy'] = result['allocation_strategy'].strip()
        
        return result
    
    def _parse_combined_recommendations(self, text: str, risk: int, goal: str, years: int) -> Dict:
        """Parse AI response containing BOTH fund and stock recommendations
        
        Args:
            text: AI response text
            risk: Risk level 1-10
            goal: Financial goal
            years: Time horizon
            
        Returns:
            Dict with recommended_funds, recommended_stocks, and other fields
        """
        lines = text.split('\n')
        
        result = {
            'verdict': 'INVEST',
            'confidence': 80,
            'reasoning': '',
            'recommended_funds': [],
            'recommended_stocks': [],
            'allocation_strategy': '',
            'risk_warnings': [],
            'action_plan': []
        }
        
        current_section = None
        current_fund = None
        current_stock = None
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Parse verdict & confidence
            if 'VERDICT:' in line:
                verdict_text = line.replace('VERDICT:', '').replace('**', '').strip().upper()
                if 'DO_NOT_INVEST' in verdict_text or 'DO NOT' in verdict_text:
                    result['verdict'] = 'DO_NOT_INVEST'
                elif 'CAUTION' in verdict_text:
                    result['verdict'] = 'INVEST_WITH_CAUTION'
                else:
                    result['verdict'] = 'INVEST'
            
            elif 'CONFIDENCE:' in line:
                try:
                    conf = line.replace('CONFIDENCE:', '').replace('**', '').replace('%', '').strip()
                    result['confidence'] = int(conf)
                except:
                    result['confidence'] = 80
            
            # Section detection
            elif 'REASONING:' in line:
                current_section = 'reasoning'
            
            elif 'MUTUAL FUND RECOMMENDATIONS' in line or 'FUND RECOMMENDATIONS' in line:
                current_section = 'funds'
                # Save last stock if exists
                if current_stock and current_stock.get('company_name'):
                    result['recommended_stocks'].append(current_stock)
                    current_stock = None
            
            elif 'STOCK RECOMMENDATIONS' in line:
                current_section = 'stocks'
                # Save last fund if exists
                if current_fund and current_fund.get('fund_name'):
                    result['recommended_funds'].append(current_fund)
                    current_fund = None
            
            elif 'ALLOCATION STRATEGY:' in line:
                current_section = 'strategy'
                # Save last stock if exists
                if current_stock and current_stock.get('company_name'):
                    result['recommended_stocks'].append(current_stock)
                    current_stock = None
            
            elif 'RISK WARNINGS:' in line or 'RISK WARNING:' in line:
                current_section = 'warnings'
            
            elif 'ACTION PLAN:' in line:
                current_section = 'action'
            
            # Parse fund details
            elif current_section == 'funds':
                if line.startswith(tuple('123456789')) or 'Fund Name:' in line:
                    # Save previous fund
                    if current_fund and current_fund.get('fund_name'):
                        result['recommended_funds'].append(current_fund)
                    
                    current_fund = {
                        'fund_name': '',
                        'category': 'Equity',
                        'allocation_pct': 0,
                        'rationale': '',
                        'risk_level': 'Moderate'
                    }
                    
                    # Extract fund name
                    if 'Fund Name:' in line:
                        current_fund['fund_name'] = line.split('Fund Name:')[-1].strip()
                    elif '. ' in line:
                        parts = line.split('. ', 1)
                        if len(parts) > 1:
                            current_fund['fund_name'] = parts[1].strip()
                
                elif current_fund:
                    if 'Category:' in line:
                        current_fund['category'] = line.split('Category:')[-1].strip()
                    elif 'Allocation:' in line:
                        try:
                            alloc_str = line.split('Allocation:')[-1].replace('%', '').strip()
                            current_fund['allocation_pct'] = float(alloc_str.split()[0])
                        except:
                            current_fund['allocation_pct'] = 10
                    elif 'Rationale:' in line:
                        current_fund['rationale'] = line.split('Rationale:')[-1].strip()
                    elif 'Risk:' in line:
                        current_fund['risk_level'] = line.split('Risk:')[-1].strip()
            
            # Parse stock details
            elif current_section == 'stocks':
                if line.startswith(tuple('123456789')) or 'Company:' in line:
                    # Save previous stock
                    if current_stock and current_stock.get('company_name'):
                        result['recommended_stocks'].append(current_stock)
                    
                    current_stock = {
                        'company_name': '',
                        'ticker': '',
                        'allocation_pct': 0,
                        'rationale': '',
                        'risk_level': 'Moderate',
                        'sector': 'Unknown'
                    }
                    
                    # Extract company name
                    if 'Company:' in line:
                        current_stock['company_name'] = line.split('Company:')[-1].strip()
                    elif '. ' in line:
                        parts = line.split('. ', 1)
                        if len(parts) > 1:
                            current_stock['company_name'] = parts[1].strip()
                
                elif current_stock:
                    if 'Ticker:' in line:
                        current_stock['ticker'] = line.split('Ticker:')[-1].strip()
                    elif 'Allocation:' in line:
                        try:
                            alloc_str = line.split('Allocation:')[-1].replace('%', '').strip()
                            current_stock['allocation_pct'] = float(alloc_str.split()[0])
                        except:
                            current_stock['allocation_pct'] = 5
                    elif 'Rationale:' in line:
                        current_stock['rationale'] = line.split('Rationale:')[-1].strip()
                    elif 'Risk:' in line:
                        current_stock['risk_level'] = line.split('Risk:')[-1].strip()
                    elif 'Sector:' in line:
                        current_stock['sector'] = line.split('Sector:')[-1].strip()
            
            # Parse other sections
            elif current_section == 'reasoning':
                if not any(keyword in line for keyword in ['MUTUAL FUND', 'FUND RECOMMENDATIONS', 'RECOMMENDED']):
                    result['reasoning'] += line.replace('**', '') + ' '
            
            elif current_section == 'strategy':
                if not ('RISK' in line and 'WARNING' in line):
                    result['allocation_strategy'] += line.replace('**', '') + ' '
            
            elif current_section == 'warnings':
                if line.startswith('-') or line.startswith('•') or (line and line[0].isdigit()):
                    result['risk_warnings'].append(line.lstrip('-•0123456789.').strip())
            
            elif current_section == 'action':
                if (line and line[0].isdigit()) or line.startswith('-') or line.startswith('•'):
                    result['action_plan'].append(line.lstrip('0123456789.-•').strip())
        
        # Add last items if exist
        if current_fund and current_fund.get('fund_name'):
            result['recommended_funds'].append(current_fund)
        if current_stock and current_stock.get('company_name'):
            result['recommended_stocks'].append(current_stock)
        
        # Clean up
        result['reasoning'] = result['reasoning'].strip()
        result['allocation_strategy'] = result['allocation_strategy'].strip()
        
        # Ensure we have funds - if AI parsing failed, return error response
        if not result['recommended_funds']:
            logger.error("AI response parsing failed - no funds extracted")
            return {
                'verdict': 'DO_NOT_INVEST',
                'confidence': 0,
                'reasoning': 'Unable to parse AI recommendations. Please try again.',
                'recommended_funds': [],
                'allocation_strategy': 'Parsing error occurred',
                'risk_warnings': ['AI response could not be processed'],
                'action_plan': ['Try submitting your request again']
            }
        
        # Normalize allocations to 100%
        total_alloc = sum(f['allocation_pct'] for f in result['recommended_funds'])
        if total_alloc > 0:
            for fund in result['recommended_funds']:
                fund['allocation_pct'] = round((fund['allocation_pct'] / total_alloc) * 100, 1)
        
        return result
