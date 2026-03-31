"""AI-Powered Financial Insights Agent - Generates personalized financial tips and explanations"""
import os
import logging
from openai import OpenAI
from typing import Dict

logger = logging.getLogger(__name__)


class FinancialInsightsAgent:
    """AI agent that generates financial insights, explanations, and educational content"""
    
    def __init__(self):
        """Initialize AI agent with OpenAI API key"""
        self.api_key = os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            logger.warning("OpenAI API key not found. Insights disabled.")
            self.client = None
            return
            
        self.client = OpenAI(api_key=self.api_key)
        self.model = "gpt-4o"
        
        self.system_prompt = """You are a friendly Indian financial literacy expert who makes complex concepts simple.

Your role:
- Explain financial concepts in simple, conversational Hindi-English (Hinglish when appropriate)
- Use Indian examples (₹, Indian markets, SEBI, GST, etc.)
- Be encouraging and motivating
- Break down complex topics into digestible points
- Use analogies and real-life examples
- Always be accurate and fact-based

Communication style:
- Warm and approachable
- No jargon without explanation
- Use bullet points for clarity
- Include practical action items
- Encourage questions"""
    
    def explain_concept(self, concept: str, user_context: Dict = None) -> str:
        """Generate explanation of financial concept tailored to user
        
        Args:
            concept: Financial concept to explain (e.g., "Sharpe Ratio", "SIP vs Lump Sum")
            user_context: Optional user context (risk level, goal, etc.)
            
        Returns:
            Simple, personalized explanation
        """
        if not self.client:
            return "AI explanation service is currently unavailable."
        
        try:
            context_info = ""
            if user_context:
                context_info = f"\nUser Context: {user_context}"
            
            prompt = f"""Explain "{concept}" in simple terms for an Indian investor.{context_info}

Requirements:
- Use simple language (explain like teaching a friend)
- Include 1-2 real Indian examples
- Keep it under 200 words
- End with 1 practical tip
- Use ₹ for currency

Format:
📚 What is {concept}?
[Simple explanation]

💡 Real Example:
[Indian market example]

✅ Practical Tip:
[Actionable advice]"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Concept explanation failed: {e}")
            return f"Unable to explain {concept} at the moment. Please try again."
    
    def generate_goal_suggestions(self, income: float, age: int, current_savings: float) -> Dict:
        """AI suggests realistic financial goals based on user profile
        
        Args:
            income: Monthly income in ₹
            age: User's age
            current_savings: Current savings amount
            
        Returns:
            Dictionary with suggested goals and timelines
        """
        if not self.client:
            return {"error": "AI service unavailable"}
        
        try:
            prompt = f"""Suggest 5 realistic financial goals for this Indian investor:

Profile:
- Monthly Income: ₹{income:,.0f}
- Age: {age} years
- Current Savings: ₹{current_savings:,.0f}

Suggest goals with:
1. Goal name (e.g., "Emergency Fund", "Retirement Corpus")
2. Target amount in ₹
3. Recommended timeline
4. Monthly investment needed
5. Brief reason why important at this age

Consider Indian context (retirement at 60, home prices, education costs, etc.)

Format as JSON:
{{
  "goals": [
    {{
      "name": "Emergency Fund",
      "target_amount": 300000,
      "years": 2,
      "monthly_sip": 12000,
      "reason": "3-6 months expenses as safety net"
    }}
  ]
}}"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=1000
            )
            
            import json
            result_text = response.choices[0].message.content.strip()
            
            # Extract JSON from response
            start = result_text.find('{')
            end = result_text.rfind('}') + 1
            if start >= 0 and end > start:
                json_str = result_text[start:end]
                return json.loads(json_str)
            
            return {"error": "Could not parse AI response"}
            
        except Exception as e:
            logger.error(f"Goal suggestion failed: {e}")
            return {"error": str(e)}
    
    def explain_portfolio_result(self, plan_data: Dict) -> str:
        """Generate personalized explanation of portfolio results
        
        Args:
            plan_data: User's plan with allocation, returns, success rate, etc.
            
        Returns:
            Friendly explanation of what the results mean
        """
        if not self.client:
            return "AI explanation service is currently unavailable."
        
        try:
            prompt = f"""Explain these portfolio results to the user in simple, encouraging language:

Target: ₹{plan_data['target']:,.0f}
Investment Period: {plan_data['years']} years
Monthly SIP: ₹{plan_data['monthly_investment']:,.0f}
Current Savings: ₹{plan_data['current']:,.0f}

Results:
- Success Probability: {plan_data['success_pct']:.1f}%
- Expected Return: {plan_data['expected_return']*100:.1f}%
- Portfolio Risk: {plan_data['expected_vol']*100:.1f}%
- Median Outcome: ₹{plan_data['median']:,.0f}
- Best Case (90%): ₹{plan_data['p90']:,.0f}
- Worst Case (10%): ₹{plan_data['p10']:,.0f}

Allocation:
- Equity: {plan_data['allocation']['Equity']*100:.0f}%
- Debt: {plan_data['allocation']['Debt']*100:.0f}%
- Gold: {plan_data['allocation']['Gold']*100:.0f}%

Write a friendly 3-paragraph explanation:
1. What these numbers mean in simple terms
2. Is this a good plan? (be honest but encouraging)
3. One key action they should take next

Keep it conversational and motivating! Use emojis sparingly."""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=600
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Result explanation failed: {e}")
            return "Your investment plan has been created successfully!"
    
    def generate_motivational_message(self, goal: str, progress_pct: float = 0) -> str:
        """Generate motivational message based on goal and progress
        
        Args:
            goal: User's financial goal
            progress_pct: Current progress percentage (0-100)
            
        Returns:
            Encouraging message
        """
        if not self.client:
            return f"Keep working towards your {goal}! You're making progress."
        
        try:
            prompt = f"""Generate a short, motivational message for someone working towards: "{goal}"
Current Progress: {progress_pct:.0f}%

Requirements:
- 2-3 sentences max
- Encouraging and realistic
- Include 1 specific tip
- End with emoji

Be genuine, not generic!"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.9,
                max_tokens=150
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Motivation generation failed: {e}")
            return f"Great progress on your {goal}! Keep going! 💪"
    
    def generate_insights(self, risk_level: int, goal: str, years: int, 
                         monthly_investment: float, current_savings: float, 
                         target_amount: float) -> Dict:
        """Generate comprehensive financial insights and educational content
        
        Args:
            risk_level: 1-10 risk tolerance
            goal: Investment goal
            years: Time horizon
            monthly_investment: Monthly SIP amount
            current_savings: Current savings
            target_amount: Target corpus
            
        Returns:
            Dictionary with title and explanation
        """
        if not self.client:
            return {
                "title": "Investment Strategy Overview",
                "explanation": f"You're investing ₹{monthly_investment:,.0f} monthly for {years} years towards {goal}. This is a great start!"
            }
        
        try:
            prompt = f"""Generate educational financial insights for this investment plan:

📊 Plan Details:
- Goal: {goal}
- Target Amount: ₹{target_amount:,.0f}
- Time Horizon: {years} years
- Monthly Investment: ₹{monthly_investment:,.0f}
- Current Savings: ₹{current_savings:,.0f}
- Risk Level: {risk_level}/10

Generate a comprehensive, easy-to-understand explanation covering:

1. **Investment Strategy** (2-3 sentences)
   - Why this combination of mutual funds and stocks suits their risk level
   - How equity and debt work together

2. **Risk & Returns** (2-3 sentences)
   - What the risk level means in practical terms
   - Expected returns and volatility (use simple analogies)

3. **Time Horizon Benefits** (2-3 sentences)
   - Power of compounding over {years} years
   - Why staying invested matters

4. **Key Actions** (3-4 bullet points)
   - What they should do now
   - How often to review
   - When to rebalance

Use:
- Simple Hindi-English (Hinglish) where natural
- Indian examples and context
- ₹ symbol for currency
- Friendly, encouraging tone
- Real numbers from their plan
- Emojis sparingly (2-3 max)

Keep total under 400 words. Make it conversational like talking to a friend!"""

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.8,
                max_tokens=800
            )
            
            insights_text = response.choices[0].message.content.strip()
            
            return {
                "title": f"Your {goal} Strategy Explained",
                "explanation": insights_text,
                "insights": insights_text  # Backward compatibility
            }
            
        except Exception as e:
            logger.error(f"Insights generation failed: {e}")
            return {
                "title": "Investment Plan Overview",
                "explanation": f"""Your {years}-year investment plan for {goal} is set up!

You're investing ₹{monthly_investment:,.0f} every month, which will benefit from:
- Rupee cost averaging (buying at different market levels)
- Power of compounding over {years} years
- Diversification across mutual funds and stocks

Risk Level {risk_level}/10 means your portfolio balances growth with safety. Higher equity for long-term growth, some debt for stability.

Key Actions:
• Start your SIP immediately
• Review portfolio every 6 months
• Don't panic during market dips
• Increase SIP by 10% annually if possible

Stay disciplined and invested! 📈"""
            }
