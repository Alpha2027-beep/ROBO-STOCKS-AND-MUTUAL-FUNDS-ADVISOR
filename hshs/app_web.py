"""
DreamWealth Planner – Web Interface
A beautiful Flask web app for financial planning with AI agents
"""
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from datetime import datetime, timezone
from bson import ObjectId
import numpy as np
import os
from dotenv import load_dotenv
from agents.financial_agent import FinancialAssetAgent
from agents.managed_portfolio_agent import ManagedPortfolioAgent
from agents.insights_agent import FinancialInsightsAgent
from calculations import required_monthly_investment, default_allocation, weighted_return_vol, monte_carlo
from db import users, user_plans
import logging

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize agents
fin_agent = FinancialAssetAgent()
mf_agent = ManagedPortfolioAgent()  # AI-powered mutual fund agent
insights_agent = FinancialInsightsAgent()  # AI-powered insights agent

def get_or_create_user(name, email):
    """Get existing user or create new one"""
    if users is None:
        # Return mock user when DB unavailable
        return {"name": name, "email": email, "created_at": datetime.now(timezone.utc), "_id": None}
    try:
        user = users.find_one({"email": email}) if email else users.find_one({"name": name})
        if user:
            return user
        doc = {"name": name, "email": email, "created_at": datetime.now(timezone.utc)}
        result = users.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc
    except Exception as e:
        logger.warning(f"Failed to get/create user: {e}")
        return {"name": name, "email": email, "created_at": datetime.now(timezone.utc), "_id": None}

def get_financial_snapshot():
    """Get latest financial market snapshot"""
    try:
        snapshot = fin_agent.latest_snapshot()
        if not snapshot:
            snapshot = fin_agent.refresh_all()
        return snapshot
    except Exception as e:
        logger.error(f"Error getting financial snapshot: {e}")
        return None

def generate_calculation_suggestions(current, target, years, monthly, expected_return, success_pct, median, p5, p90):
    """Generate personalized calculation suggestions based on plan details"""
    suggestions = {
        "investment_analysis": [],
        "risk_adjustments": [],
        "optimization_tips": [],
        "scenarios": {}
    }
    
    # Investment Analysis
    total_sip = monthly * 12 * years
    fv_current = current * ((1 + expected_return/12) ** (12 * years))
    wealth_created = median - (current + total_sip)
    
    suggestions["investment_analysis"].append({
        "title": "Current Amount Growth",
        "value": f"₹{fv_current:,.0f}",
        "description": f"Your ₹{current:,.0f} will grow to ~₹{fv_current:,.0f} at {expected_return*100:.1f}% annual return"
    })
    
    suggestions["investment_analysis"].append({
        "title": "Total SIP Contribution",
        "value": f"₹{total_sip:,.0f}",
        "description": f"Investing ₹{monthly:.0f}/month × {years} years"
    })
    
    suggestions["investment_analysis"].append({
        "title": "Wealth Created (Returns)",
        "value": f"₹{wealth_created:,.0f}",
        "description": f"Profit from compounding and market returns"
    })
    
    suggestions["investment_analysis"].append({
        "title": "Success Probability",
        "value": f"{success_pct:.1f}%",
        "description": f"Probability of reaching ₹{target:,.0f} target"
    })
    
    # Risk Adjustments
    if success_pct < 70:
        suggestions["risk_adjustments"].append({
            "type": "increase_sip",
            "title": "Increase Monthly SIP",
            "current": f"₹{monthly:.0f}",
            "recommended": f"₹{monthly * 1.4:.0f}",
            "impact": f"Increases success rate to ~85%",
            "cost": f"₹{monthly * 0.4:.0f} extra per month"
        })
    
    if success_pct < 70:
        suggestions["risk_adjustments"].append({
            "type": "increase_lump_sum",
            "title": "Increase Current Investment",
            "current": f"₹{current:,.0f}",
            "recommended": f"₹{current * 1.5:.0f}",
            "impact": f"Reduces required monthly SIP",
            "benefit": "Less pressure on monthly budget"
        })
    
    # Optimization Tips
    suggestions["optimization_tips"].append({
        "title": "Tax Optimization",
        "tips": [
            f"Use ELSS funds for tax deduction under 80C (up to ₹1.5L/year)",
            f"Gain of ₹{wealth_created * 0.1:.0f} might be tax-exempt with proper planning",
            f"SIPs are more tax-efficient than lump sum investments"
        ]
    })
    
    suggestions["optimization_tips"].append({
        "title": "Dollar-Cost Averaging",
        "tips": [
            f"Your monthly ₹{monthly:.0f} SIP automatically buys more units in downturns",
            f"Historically outperforms timing-based investments",
            f"Reduces emotional decision-making during market volatility"
        ]
    })
    
    suggestions["optimization_tips"].append({
        "title": "Rebalancing Strategy",
        "tips": [
            f"Review allocation every 6-12 months",
            f"Shift to safer assets as you approach your goal",
            f"Suggest: Gliding strategy (60% Equity → 40% as you near year {years})"
        ]
    })
    
    # Scenario Analysis
    suggestions["scenarios"]["conservative"] = {
        "name": "Conservative (95% Success)",
        "required_monthly": f"₹{monthly * 1.6:.0f}",
        "lower_equity_allocation": "40%",
        "median_outcome": f"₹{median * 1.05:.0f}",
        "worst_case": f"₹{p5 * 1.08:.0f}"
    }
    
    suggestions["scenarios"]["recommended"] = {
        "name": "Recommended (Your Current Plan)",
        "required_monthly": f"₹{monthly:.0f}",
        "equity_allocation": "60%",
        "median_outcome": f"₹{median:.0f}",
        "success_rate": f"{success_pct:.1f}%",
        "best_case": f"₹{p90:.0f}",
        "worst_case": f"₹{p5:.0f}"
    }
    
    suggestions["scenarios"]["aggressive"] = {
        "name": "Aggressive (Lower Cost)",
        "required_monthly": f"₹{monthly * 0.6:.0f}",
        "higher_equity_allocation": "75%",
        "median_outcome": f"₹{median * 0.95:.0f}",
        "best_case": f"₹{p90 * 1.1:.0f}"
    }
    
    # Emergency suggestions
    if target / (current + total_sip) > 1.5:
        suggestions["risk_adjustments"].append({
            "type": "warning",
            "title": "High Target-to-Investment Ratio",
            "description": f"Target is {target / (current + total_sip):.1f}x your investment",
            "suggestion": "Consider realistic goal or increase investment capacity"
        })
    
    return suggestions

@app.route('/')
def index():
    """Home page"""
    return render_template('index.html')

@app.route('/test')
def test():
    """Test page for debugging"""
    return render_template('test.html')

@app.route('/api/market-data', methods=['GET'])
def api_market_data():
    """Get current market data"""
    try:
        snapshot = get_financial_snapshot()
        if snapshot:
            # Convert ObjectId to string for JSON serialization
            if "_id" in snapshot:
                snapshot["_id"] = str(snapshot["_id"])
            snapshot["as_of"] = snapshot["as_of"].isoformat()
            return jsonify({
                "success": True,
                "data": snapshot
            })
        return jsonify({"success": False, "error": "Failed to fetch market data"}), 500
    except Exception as e:
        logger.error(f"Error in market data: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/plan', methods=['POST'])
def api_create_plan():
    """Create investment plan based on user inputs"""
    try:
        data = request.json
        
        # Validate inputs
        name = data.get('name', 'Guest').strip()
        email = data.get('email', '').strip() or None
        goal = data.get('goal', 'General Wealth Building').strip()
        target = float(data.get('target', 1000000))
        years = int(data.get('years', 10))
        risk = int(data.get('risk', 5))
        current = float(data.get('current', 0))
        
        if years <= 0 or target <= 0 or not (1 <= risk <= 10):
            return jsonify({"success": False, "error": "Invalid input values"}), 400
        
        # Get or create user (gracefully handle DB errors)
        user = get_or_create_user(name, email)
        
        # Get financial snapshot
        snapshot = get_financial_snapshot()
        if not snapshot:
            return jsonify({"success": False, "error": "Failed to fetch market data. Please try again."}), 500
        
        # Calculate asset allocation
        stats = {
            "Equity": (snapshot["equity"]["return"], snapshot["equity"]["vol"]),
            "Debt": (snapshot["debt"]["return"], snapshot["debt"]["vol"]),
            "Gold": (snapshot["gold"]["return"], snapshot["gold"]["vol"]),
        }
        
        alloc = default_allocation(risk)
        exp_r, exp_v = weighted_return_vol(alloc, stats)
        
        # Calculate required monthly investment
        monthly = required_monthly_investment(target, years, current, exp_r)
        
        # Run Monte Carlo simulations with current lump sum
        sims = monte_carlo(monthly, years, exp_r, exp_v, current=current, runs=4000)
        success_pct = (sims >= target).mean() * 100
        
        # Calculate percentiles
        median = float(np.median(sims))
        p10 = float(np.percentile(sims, 10))
        p90 = float(np.percentile(sims, 90))
        p5 = float(np.percentile(sims, 5))
        p25 = float(np.percentile(sims, 25))
        p75 = float(np.percentile(sims, 75))
        
        # Generate calculation suggestions
        suggestions = generate_calculation_suggestions(
            current, target, years, monthly, exp_r, success_pct, median, p5, p90
        )
        
        # Prepare plan data
        plan = {
            "user_id": user["_id"],
            "created_at": datetime.now(timezone.utc),
            "goal": goal,
            "target": target,
            "years": years,
            "risk": risk,
            "current": current,
            "allocation": alloc,
            "expected_return": exp_r,
            "expected_vol": exp_v,
            "monthly_investment": monthly,
            "sim": {
                "success_pct": success_pct,
                "median": median,
                "p5": p5,
                "p10": p10,
                "p25": p25,
                "p75": p75,
                "p90": p90,
                "samples": sims.tolist()[:100]  # Return sample for visualization
            },
            "source_snapshot_asof": snapshot["as_of"],
            "suggestions": suggestions,
        }
        
        # Try to save to database, but don't fail if DB is unavailable
        plan_id = None
        if user_plans is not None:
            try:
                result = user_plans.insert_one(plan)
                plan_id = str(result.inserted_id)
            except Exception as e:
                logger.warning(f"Failed to save plan to DB: {e}")
                # Generate a local ID if DB save fails
                plan_id = f"local_{datetime.now(timezone.utc).timestamp()}"
        else:
            # Generate a local ID when DB is unavailable
            plan_id = f"local_{datetime.now(timezone.utc).timestamp()}"
        
        # Format response
        plan["_id"] = plan_id
        plan["user_id"] = str(plan["user_id"]) if plan["user_id"] else "guest"
        plan["created_at"] = plan["created_at"].isoformat()
        plan["source_snapshot_asof"] = plan["source_snapshot_asof"].isoformat()
        
        return jsonify({
            "success": True,
            "plan": plan,
            "message": "Investment plan created successfully!"
        })
    
    except ValueError as e:
        logger.error(f"Validation error: {e}")
        return jsonify({"success": False, "error": f"Invalid input: {str(e)}"}), 400
    except Exception as e:
        logger.error(f"Error creating plan: {e}", exc_info=True)
        return jsonify({"success": False, "error": f"Server error: {str(e)}"}), 500

@app.route('/api/recommendations', methods=['POST'])
def api_recommendations():
    """Get AI-powered fund recommendations"""
    try:
        data = request.json
        risk = int(data.get('risk', 5))
        goal = data.get('goal', 'General Wealth Building')
        years = int(data.get('years', 10))
        monthly = float(data.get('monthly_investment', 10000))
        current = float(data.get('current', 0))
        
        logger.info(f"Getting AI recommendations: risk={risk}, goal={goal}, years={years}, monthly={monthly}, current={current}")
        
        # Get AI-powered mutual fund recommendations (funds only, no stocks)
        result = mf_agent.get_recommendations(
            risk_level=risk,
            goal=goal,
            years=years,
            monthly_investment=monthly,
            include_stocks=False  # Mutual funds only
        )
        
        # Determine risk category
        if risk <= 3:
            category = "Conservative (Low Risk)"
            category_desc = "Focus on capital preservation with debt and hybrid funds"
        elif risk <= 6:
            category = "Balanced (Medium Risk)"
            category_desc = "Mix of equity and debt for growth + stability"
        else:
            category = "Aggressive (High Risk)"
            category_desc = "Equity-focused for maximum long-term growth"
        
        # Format response
        recommendations_data = {
            "category": category,
            "category_desc": category_desc,
            "verdict": result['verdict'],
            "confidence": result['confidence'],
            "reasoning": result['reasoning'],
            "recommended_funds": result['recommended_funds'],
            "allocation_strategy": result['allocation_strategy'],
            "risk_warnings": result['risk_warnings'],
            "action_plan": result['action_plan']
        }
        
        return jsonify({
            "success": True,
            "data": recommendations_data
        })
    except Exception as e:
        logger.error(f"Error in recommendations: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/stock-recommendations', methods=['POST'])
def api_stock_recommendations():
    """Get stock recommendations with ROE, Sharpe Ratio, and portfolio metrics"""
    try:
        data = request.json
        risk = int(data.get('risk', 5))
        investment_amount = float(data.get('investment_amount', 100000))
        
        logger.info(f"Getting stock recommendations: risk={risk}, amount={investment_amount}")
        
        # Get stock recommendations from financial agent
        result = fin_agent.get_stock_recommendations(
            risk_level=risk,
            investment_amount=investment_amount
        )
        
        if 'error' in result:
            return jsonify({"success": False, "error": result['error']}), 500
        
        return jsonify({
            "success": True,
            "data": result
        })
    except Exception as e:
        logger.error(f"Error in stock recommendations: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/optimal-portfolio', methods=['POST'])
def api_optimal_portfolio():
    """Get optimal portfolio combining mutual funds AND stocks"""
    try:
        data = request.json
        risk = int(data.get('risk', 5))
        goal = data.get('goal', 'General Wealth Building')
        years = int(data.get('years', 10))
        monthly = float(data.get('monthly_investment', 10000))
        
        logger.info(f"Getting optimal portfolio: risk={risk}, goal={goal}, years={years}, monthly={monthly}")
        
        # Get combined fund+stock recommendations
        result = mf_agent.get_recommendations(
            risk_level=risk,
            goal=goal,
            years=years,
            monthly_investment=monthly,
            include_stocks=True  # This triggers combined portfolio
        )
        
        # Determine allocation based on risk
        if risk <= 3:
            fund_pct, stock_pct = 80, 20
            strategy_type = "Conservative"
        elif risk <= 6:
            fund_pct, stock_pct = 60, 40
            strategy_type = "Balanced"
        else:
            fund_pct, stock_pct = 50, 50
            strategy_type = "Aggressive"
        
        # Format response
        portfolio_data = {
            "strategy_type": strategy_type,
            "allocation": {
                "mutual_funds_pct": fund_pct,
                "stocks_pct": stock_pct
            },
            "verdict": result.get('verdict'),
            "confidence": result.get('confidence'),
            "reasoning": result.get('reasoning'),
            "mutual_funds": result.get('recommended_funds', []),
            "stocks": result.get('recommended_stocks', []),
            "allocation_strategy": result.get('allocation_strategy'),
            "risk_warnings": result.get('risk_warnings', []),
            "action_plan": result.get('action_plan', [])
        }
        
        return jsonify({
            "success": True,
            "data": portfolio_data
        })
    except Exception as e:
        logger.error(f"Error in optimal portfolio: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/insights', methods=['POST'])
def api_insights():
    """Get AI-powered educational insights about the investment plan"""
    try:
        data = request.json
        risk = int(data.get('risk', 5))
        goal = data.get('goal', 'General Wealth Building')
        years = int(data.get('years', 10))
        monthly = float(data.get('monthly_investment', 10000))
        current = float(data.get('current_savings', 0))
        target = float(data.get('target_amount', monthly * years * 12))
        
        logger.info(f"Getting AI insights: risk={risk}, goal={goal}, years={years}")
        
        # Get insights from AI agent (in Hinglish - Hindi + English)
        from agents.insights_agent import FinancialInsightsAgent
        insights_agent = FinancialInsightsAgent()
        
        result = insights_agent.generate_insights(
            risk_level=risk,
            goal=goal,
            years=years,
            monthly_investment=monthly,
            current_savings=current,
            target_amount=target
        )
        
        return jsonify({
            "success": True,
            "data": result
        })
    except Exception as e:
        logger.error(f"Error in insights: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/user-plans/<email>', methods=['GET'])
def api_user_plans(email):
    """Get all plans for a user"""
    try:
        user = users.find_one({"email": email})
        if not user:
            return jsonify({"success": False, "error": "User not found"}), 404
        
        plans = list(user_plans.find({"user_id": user["_id"]}).sort("created_at", -1))
        
        # Format plans for frontend
        formatted_plans = []
        for plan in plans:
            plan["_id"] = str(plan["_id"])
            plan["user_id"] = str(plan["user_id"])
            plan["created_at"] = plan["created_at"].isoformat()
            plan["source_snapshot_asof"] = plan["source_snapshot_asof"].isoformat()
            formatted_plans.append(plan)
        
        return jsonify({
            "success": True,
            "data": formatted_plans
        })
    except Exception as e:
        logger.error(f"Error fetching user plans: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "services": {
            "database": "connected" if users is not None else "unavailable",
            "ai_recommendations": "active" if mf_agent.client else "unavailable",
            "ai_insights": "active" if insights_agent.client else "unavailable"
        }
    })

@app.route('/api/ai/explain', methods=['POST'])
def api_ai_explain():
    """AI explains financial concept in simple terms"""
    try:
        data = request.json
        concept = data.get('concept', '')
        user_context = data.get('context', {})
        
        if not concept:
            return jsonify({"success": False, "error": "Concept required"}), 400
        
        logger.info(f"AI explaining concept: {concept}")
        
        explanation = insights_agent.explain_concept(concept, user_context)
        
        return jsonify({
            "success": True,
            "data": {
                "concept": concept,
                "explanation": explanation
            }
        })
    except Exception as e:
        logger.error(f"Error in AI explain: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/ai/suggest-goals', methods=['POST'])
def api_ai_suggest_goals():
    """AI suggests financial goals based on user profile"""
    try:
        data = request.json
        income = float(data.get('income', 50000))
        age = int(data.get('age', 30))
        savings = float(data.get('savings', 0))
        
        logger.info(f"AI suggesting goals for: income={income}, age={age}, savings={savings}")
        
        suggestions = insights_agent.generate_goal_suggestions(income, age, savings)
        
        return jsonify({
            "success": True,
            "data": suggestions
        })
    except Exception as e:
        logger.error(f"Error in AI goal suggestions: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/ai/explain-results', methods=['POST'])
def api_ai_explain_results():
    """AI explains portfolio results in simple language"""
    try:
        data = request.json
        
        required_fields = ['target', 'years', 'monthly_investment', 'current', 
                          'success_pct', 'expected_return', 'expected_vol',
                          'median', 'p90', 'p10', 'allocation']
        
        for field in required_fields:
            if field not in data:
                return jsonify({"success": False, "error": f"Missing field: {field}"}), 400
        
        logger.info("AI explaining portfolio results")
        
        explanation = insights_agent.explain_portfolio_result(data)
        
        return jsonify({
            "success": True,
            "data": {
                "explanation": explanation
            }
        })
    except Exception as e:
        logger.error(f"Error in AI result explanation: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/ai/motivation', methods=['POST'])
def api_ai_motivation():
    """AI generates motivational message for user's goal"""
    try:
        data = request.json
        goal = data.get('goal', 'Financial Independence')
        progress = float(data.get('progress', 0))
        
        logger.info(f"AI generating motivation for: {goal} ({progress}%)")
        
        message = insights_agent.generate_motivational_message(goal, progress)
        
        return jsonify({
            "success": True,
            "data": {
                "message": message,
                "goal": goal,
                "progress": progress
            }
        })
    except Exception as e:
        logger.error(f"Error in AI motivation: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == '__main__':
    logger.info("Starting DreamWealth Planner...")
    logger.info("AI Agents:")
    logger.info(f"  - Financial Asset Agent: ✓")
    logger.info(f"  - Managed Portfolio Agent (GPT-4o): {'✓' if mf_agent.client else '✗'}")
    logger.info(f"  - Financial Insights Agent (GPT-4o): {'✓' if insights_agent.client else '✗'}")
    app.run(debug=False, use_reloader=False, host='0.0.0.0', port=5000)
