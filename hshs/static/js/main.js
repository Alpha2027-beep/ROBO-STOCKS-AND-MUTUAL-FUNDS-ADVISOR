// ============================================================================
// DreamWealth Planner - Main JavaScript
// ============================================================================

const API_BASE = 'http://localhost:5000/api';

let allocationChart = null;
let simulationChart = null;
let currentPlanContext = null; // Store current plan for AI advisor context

// ============================================================================
// Global Scroll Function (for inline onclick handlers)
// ============================================================================

function scrollToSection(targetId) {
    console.log('🎯 scrollToSection called with:', targetId);
    const element = document.getElementById(targetId);
    if (element) {
        console.log('✅ Scrolling to:', targetId);
        element.scrollIntoView({ behavior: 'smooth', block: 'start' });
        
        // Update nav active state
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
            if (link.getAttribute('href') === `#${targetId}`) {
                link.classList.add('active');
            }
        });
    } else {
        console.error('❌ Element not found:', targetId);
    }
}

// ============================================================================
// Utility Functions
// ============================================================================

function toggleCustomGoal() {
    const select = document.getElementById('goalSelect');
    const customInput = document.getElementById('customGoal');
    
    if (select.value === 'custom') {
        customInput.style.display = 'block';
        customInput.required = true;
        customInput.focus();
    } else {
        customInput.style.display = 'none';
        customInput.required = false;
        customInput.value = '';
    }
}

function formatCurrency(amount) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 0
    }).format(amount);
}

function formatPercent(value) {
    return (value * 100).toFixed(2) + '%';
}

function scrollTo(sectionId) {
    const element = document.getElementById(sectionId);
    if (element) {
        element.scrollIntoView({ behavior: 'smooth' });
    }
}

function showModal(show = true) {
    const modal = document.getElementById('loadingModal');
    if (show) {
        modal.classList.remove('hidden');
    } else {
        modal.classList.add('hidden');
    }
}

function showAlert(message, type = 'success', duration = 5000) {
    const alerts = document.getElementById('alerts-container') || createAlertsContainer();
    
    const alert = document.createElement('div');
    alert.className = `alert alert-${type}`;
    alert.innerHTML = `<i class="fas fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i> ${message}`;
    alert.style.animation = 'slideDown 0.3s ease';
    
    alerts.appendChild(alert);
    
    setTimeout(() => {
        alert.style.animation = 'fadeOut 0.3s ease';
        setTimeout(() => alert.remove(), 300);
    }, duration);
}

function createAlertsContainer() {
    const container = document.createElement('div');
    container.id = 'alerts-container';
    container.style.cssText = 'position: fixed; top: 80px; right: 20px; z-index: 9999; max-width: 400px;';
    document.body.appendChild(container);
    return container;
}

async function fetchAPI(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'API request failed');
        }
        
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        showAlert(error.message, 'error');
        throw error;
    }
}

// ============================================================================
// Market Data
// ============================================================================

async function loadMarketData() {
    const loader = document.getElementById('market-loader');
    const container = document.getElementById('market-data');
    
    try {
        loader.style.display = 'block';
        const result = await fetchAPI('/market-data');
        const data = result.data;
        
        container.innerHTML = `
            <div class="market-card">
                <h4>📈 Indian Equity (Nifty)</h4>
                <div class="market-value">${formatPercent(data.equity.return)}</div>
                <div class="market-change positive">
                    <span>Annual Return</span>
                </div>
                <small>Volatility: ${formatPercent(data.equity.vol)}</small>
            </div>
            <div class="market-card">
                <h4>💰 Gold</h4>
                <div class="market-value">${formatPercent(data.gold.return)}</div>
                <div class="market-change ${data.gold.return > 0 ? 'positive' : 'negative'}">
                    <span>Annual Return</span>
                </div>
                <small>Volatility: ${formatPercent(data.gold.vol)}</small>
            </div>
            <div class="market-card">
                <h4>🏦 Debt (Bonds)</h4>
                <div class="market-value">${formatPercent(data.debt.return)}</div>
                <div class="market-change positive">
                    <span>Annual Return</span>
                </div>
                <small>Volatility: ${formatPercent(data.debt.vol)}</small>
            </div>
        `;
    } catch (error) {
        container.innerHTML = '<p>Failed to load market data</p>';
    } finally {
        loader.style.display = 'none';
    }
}

// ============================================================================
// Mutual Funds
// ============================================================================

async function loadMutualFunds() {
    const loader = document.getElementById('funds-loader');
    const container = document.getElementById('fundsContainer');
    
    try {
        loader.style.display = 'block';
        const result = await fetchAPI('/mutual-funds?limit=12');
        const funds = result.data;
        
        if (!funds || funds.length === 0) {
            container.innerHTML = '<p>No mutual funds available. Click refresh to fetch data.</p>';
            return;
        }
        
        container.innerHTML = funds.map(fund => `
            <div class="fund-card">
                <div class="fund-name">${fund.scheme_name}</div>
                <div class="fund-details">
                    <div class="fund-detail">
                        <label>NAV</label>
                        <value>₹${fund.last_nav.toFixed(2)}</value>
                    </div>
                    <div class="fund-detail ${fund.cagr_1y >= 0 ? 'positive' : 'negative'}">
                        <label>1-Year CAGR</label>
                        <value>${fund.cagr_1y !== null ? fund.cagr_1y.toFixed(2) + '%' : 'N/A'}</value>
                    </div>
                    <div class="fund-detail ${fund.cagr_3y >= 0 ? 'positive' : 'negative'}">
                        <label>3-Year CAGR</label>
                        <value>${fund.cagr_3y !== null ? fund.cagr_3y.toFixed(2) + '%' : 'N/A'}</value>
                    </div>
                    <div class="fund-detail ${fund.cagr_5y >= 0 ? 'positive' : 'negative'}">
                        <label>5-Year CAGR</label>
                        <value>${fund.cagr_5y !== null ? fund.cagr_5y.toFixed(2) + '%' : 'N/A'}</value>
                    </div>
                </div>
            </div>
        `).join('');
    } catch (error) {
        container.innerHTML = '<p>Failed to load mutual funds</p>';
    } finally {
        loader.style.display = 'none';
    }
}

async function refreshMutualFunds() {
    try {
        showAlert('Refreshing mutual fund data...', 'warning');
        await fetchAPI('/refresh-mf', { method: 'POST' });
        showAlert('Mutual fund data refreshed successfully!', 'success');
        await loadMutualFunds();
    } catch (error) {
        showAlert('Failed to refresh mutual funds', 'error');
    }
}

// ============================================================================
// Investment Planner
// ============================================================================

async function loadRecommendations(risk, goal = 'General Wealth Building', years = 10, monthly_investment = 10000, current = 0) {
    try {
        const result = await fetchAPI('/recommendations', {
            method: 'POST',
            body: JSON.stringify({ risk, goal, years, monthly_investment, current })
        });
        
        const data = result.data;
        const container = document.getElementById('recommendationsList');
        
        let html = `
            <div style="margin-bottom: 1.5rem; padding-bottom: 1.5rem; border-bottom: 2px solid var(--border-color);">
                <h5 style="color: var(--primary); margin-bottom: 0.5rem; font-weight: 700;">
                    ${data.category}
                </h5>
                <p style="color: var(--text-light); margin: 0; font-size: 0.95rem;">
                    ${data.category_desc}
                </p>
            </div>
        `;
        
        // Market sentiment if available
        if (data.market_sentiment) {
            const sentiment = data.market_sentiment;
            const sentimentColor = sentiment.sentiment === 'Bullish' ? 'var(--success)' : 
                                  sentiment.sentiment === 'Bearish' ? 'var(--danger)' : 
                                  'var(--warning)';
            html += `
                <div style="background: linear-gradient(135deg, rgba(16, 185, 129, 0.1), rgba(6, 182, 212, 0.1)); padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; border-left: 4px solid ${sentimentColor};">
                    <h6 style="color: ${sentimentColor}; margin: 0 0 0.5rem 0; font-weight: 700;">
                        🌍 Market Outlook: ${sentiment.sentiment}
                    </h6>
                    <p style="color: var(--text-main); margin: 0; font-size: 0.9rem;">
                        ${sentiment.advice}
                    </p>
                    ${sentiment.avg_30d_return ? `
                        <p style="color: var(--text-lighter); margin: 0.5rem 0 0 0; font-size: 0.85rem;">
                            30-day average return: ${sentiment.avg_30d_return.toFixed(2)}%
                        </p>
                    ` : ''}
                </div>
            `;
        }
        
        // Show recommended funds with enhanced metrics
        if (data.recommended_funds && data.recommended_funds.length > 0) {
            html += `
                <div style="margin-bottom: 1.5rem;">
                    <h5 style="color: var(--text-dark); margin-bottom: 1rem; font-weight: 700;">
                        🎯 Recommended Mutual Funds (${data.recommended_funds.length} funds)
                    </h5>
                    <div style="display: grid; gap: 1rem;">
            `;
            
            data.recommended_funds.forEach((fund, idx) => {
                // Handle both API formats: fund_name (AI) and scheme_name (old API)
                const fundName = fund.fund_name || fund.scheme_name || 'Unknown Fund';
                const category = fund.category || 'Equity';
                const allocation = fund.allocation_pct || 0;
                const rationale = fund.rationale || 'Recommended for your portfolio';
                const riskLevel = fund.risk_level || 'Moderate';
                const returns = fund.returns || {};
                const riskMetrics = fund.risk_metrics || {};
                
                html += `
                    <div style="background: linear-gradient(135deg, rgba(99, 102, 241, 0.05), rgba(6, 182, 212, 0.05)); padding: 1.25rem; border-radius: 12px; border-left: 4px solid var(--primary); box-shadow: 0 2px 8px rgba(0,0,0,0.05);">
                        <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 0.75rem;">
                            <div style="flex: 1;">
                                <p style="font-weight: 700; color: var(--text-dark); margin: 0 0 0.25rem 0; font-size: 1rem;">
                                    ${idx + 1}. ${fundName}
                                </p>
                                <p style="color: var(--text-lighter); margin: 0.25rem 0; font-size: 0.85rem;">
                                    ${category} | Risk: ${riskLevel}
                                </p>
                                <p style="color: var(--text-light); margin: 0.5rem 0 0 0; font-size: 0.9rem; font-style: italic;">
                                    ${rationale}
                                </p>
                            </div>
                            <div style="text-align: right; margin-left: 1rem;">
                                <p style="background: linear-gradient(135deg, var(--primary), var(--secondary)); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; font-weight: 800; margin: 0; font-size: 1.2rem;">
                                    ${allocation}%
                                </p>
                                <p style="color: var(--text-lighter); margin: 0; font-size: 0.75rem;">Allocation</p>
                            </div>
                        </div>
                        
                        <!-- Real-time Performance Metrics from yfinance -->
                        ${fund.annual_return !== null && fund.annual_return !== undefined ? `
                            <div style="background: white; padding: 0.75rem; border-radius: 8px; margin-bottom: 0.75rem;">
                                <p style="color: var(--text-lighter); margin: 0 0 0.5rem 0; font-size: 0.8rem; font-weight: 600; text-transform: uppercase;">📊 Real-time Performance</p>
                                <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.75rem; font-size: 0.85rem;">
                                    <div>
                                        <p style="color: var(--text-lighter); margin: 0 0 0.25rem 0;">Annual Return</p>
                                        <p style="color: ${fund.annual_return >= 0 ? 'var(--success)' : 'var(--danger)'}; font-weight: 700; margin: 0;">
                                            ${fund.annual_return.toFixed(2)}%
                                        </p>
                                    </div>
                                    ${fund.volatility !== null && fund.volatility !== undefined ? `
                                        <div>
                                            <p style="color: var(--text-lighter); margin: 0 0 0.25rem 0;">Volatility</p>
                                            <p style="color: var(--text-dark); font-weight: 700; margin: 0;">
                                                ${fund.volatility.toFixed(2)}%
                                            </p>
                                        </div>
                                    ` : ''}
                                    ${fund.sharpe_ratio !== null && fund.sharpe_ratio !== undefined ? `
                                        <div>
                                            <p style="color: var(--text-lighter); margin: 0 0 0.25rem 0;">Sharpe Ratio</p>
                                            <p style="color: ${fund.sharpe_ratio >= 1 ? 'var(--success)' : 'var(--warning)'}; font-weight: 700; margin: 0;">
                                                ${fund.sharpe_ratio.toFixed(2)}
                                            </p>
                                        </div>
                                    ` : ''}
                                </div>
                            </div>
                        ` : ''}
                        
                        <!-- Legacy Returns (for backward compatibility) -->
                        ${Object.keys(returns).length > 0 ? `
                            <div style="background: white; padding: 0.75rem; border-radius: 8px; margin-bottom: 0.75rem;">
                                <p style="color: var(--text-lighter); margin: 0 0 0.5rem 0; font-size: 0.8rem; font-weight: 600; text-transform: uppercase;">📈 Returns (CAGR)</p>
                                <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 0.75rem; font-size: 0.85rem;">
                                    ${returns['1y'] !== null && returns['1y'] !== undefined ? `
                                        <div>
                                            <p style="color: var(--text-lighter); margin: 0 0 0.25rem 0;">1 Year</p>
                                            <p style="color: ${returns['1y'] >= 0 ? 'var(--success)' : 'var(--danger)'}; font-weight: 700; margin: 0;">
                                                ${returns['1y'].toFixed(2)}%
                                            </p>
                                        </div>
                                    ` : ''}
                                    ${returns['3y'] !== null && returns['3y'] !== undefined ? `
                                        <div>
                                            <p style="color: var(--text-lighter); margin: 0 0 0.25rem 0;">3 Years</p>
                                            <p style="color: ${returns['3y'] >= 0 ? 'var(--success)' : 'var(--danger)'}; font-weight: 700; margin: 0;">
                                                ${returns['3y'].toFixed(2)}%
                                            </p>
                                        </div>
                                    ` : ''}
                                    ${returns['5y'] !== null && returns['5y'] !== undefined ? `
                                        <div>
                                            <p style="color: var(--text-lighter); margin: 0 0 0.25rem 0;">5 Years</p>
                                            <p style="color: ${returns['5y'] >= 0 ? 'var(--success)' : 'var(--danger)'}; font-weight: 700; margin: 0;">
                                                ${returns['5y'].toFixed(2)}%
                                            </p>
                                        </div>
                                    ` : ''}
                                </div>
                            </div>
                        ` : ''}
                        
                        <!-- Risk Metrics -->
                        ${Object.keys(riskMetrics).length > 0 ? `
                            <div style="background: rgba(255, 255, 255, 0.5); padding: 0.75rem; border-radius: 8px;">
                                <p style="color: var(--text-lighter); margin: 0 0 0.5rem 0; font-size: 0.8rem; font-weight: 600; text-transform: uppercase;">⚖️ Risk Metrics</p>
                                <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.5rem; font-size: 0.8rem;">
                                    ${riskMetrics.sharpe_ratio !== null && riskMetrics.sharpe_ratio !== undefined ? `
                                        <div>
                                            <p style="color: var(--text-lighter); margin: 0;">Sharpe Ratio</p>
                                            <p style="color: var(--text-dark); font-weight: 700; margin: 0;">${riskMetrics.sharpe_ratio.toFixed(2)}</p>
                                        </div>
                                    ` : ''}
                                    ${riskMetrics.volatility !== null && riskMetrics.volatility !== undefined ? `
                                        <div>
                                            <p style="color: var(--text-lighter); margin: 0;">Volatility</p>
                                            <p style="color: var(--text-dark); font-weight: 700; margin: 0;">${riskMetrics.volatility.toFixed(2)}%</p>
                                        </div>
                                    ` : ''}
                                    ${riskMetrics.max_drawdown !== null && riskMetrics.max_drawdown !== undefined ? `
                                        <div>
                                            <p style="color: var(--text-lighter); margin: 0;">Max Drawdown</p>
                                            <p style="color: ${riskMetrics.max_drawdown >= -15 ? 'var(--success)' : 'var(--warning)'}; font-weight: 700; margin: 0;">${riskMetrics.max_drawdown.toFixed(2)}%</p>
                                        </div>
                                    ` : ''}
                                    ${riskMetrics.consistency !== null && riskMetrics.consistency !== undefined ? `
                                        <div>
                                            <p style="color: var(--text-lighter); margin: 0;">Consistency</p>
                                            <p style="color: var(--text-dark); font-weight: 700; margin: 0;">${riskMetrics.consistency.toFixed(1)}%</p>
                                        </div>
                                    ` : ''}
                                </div>
                            </div>
                        ` : ''}
                    </div>
                `;
            });
            
            html += `
                    </div>
                </div>
            `;
        }
        
        // Portfolio tips
        if (data.portfolio_tips && data.portfolio_tips.length > 0) {
            html += `
                <div>
                    <h5 style="color: var(--text-dark); margin-bottom: 1rem; font-weight: 700;">
                        💡 Personalized Investment Tips
                    </h5>
            `;
            
            data.portfolio_tips.forEach(tip => {
                html += `<div class="recommendation-item">${tip}</div>`;
            });
            
            html += `</div>`;
        }
        
        // Show AI verdict if available (new format from AI agent)
        if (data.verdict) {
            // Determine verdict styling
            let verdictColor, verdictIcon, verdictText;
            if (data.verdict === 'INVEST') {
                verdictColor = 'var(--success)';
                verdictIcon = '✅';
                verdictText = 'RECOMMENDED TO INVEST';
            } else if (data.verdict === 'INVEST_WITH_CAUTION') {
                verdictColor = 'var(--warning)';
                verdictIcon = '⚠️';
                verdictText = 'INVEST WITH CAUTION';
            } else {
                verdictColor = 'var(--danger)';
                verdictIcon = '❌';
                verdictText = 'NOT RECOMMENDED';
            }
            
            html += `
                <div style="background: linear-gradient(135deg, rgba(99, 102, 241, 0.05), rgba(236, 72, 153, 0.05)); padding: 1.5rem; border-radius: 16px; margin-top: 1.5rem; border: 2px solid ${verdictColor}; box-shadow: 0 8px 24px rgba(0,0,0,0.1);">
                    <!-- AI Verdict Header -->
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.25rem; padding-bottom: 1rem; border-bottom: 2px solid var(--border-color);">
                        <div>
                            <h5 style="color: var(--primary); margin: 0 0 0.5rem 0; font-weight: 700; display: flex; align-items: center; gap: 0.5rem;">
                                <i class="fas fa-robot"></i>
                                AI Investment Analysis
                            </h5>
                            <p style="color: var(--text-lighter); margin: 0; font-size: 0.85rem;">Powered by GPT-4o-mini</p>
                        </div>
                        <div style="text-align: right;">
                            <div style="background: ${verdictColor}; color: white; padding: 0.5rem 1rem; border-radius: 8px; font-weight: 700; font-size: 0.9rem;">
                                ${verdictIcon} ${verdictText}
                            </div>
                            <p style="color: var(--text-lighter); margin: 0.5rem 0 0 0; font-size: 0.8rem;">
                                Confidence: ${data.confidence}%
                            </p>
                        </div>
                    </div>
                    
                    <!-- Reasoning -->
                    ${data.reasoning ? `
                        <div style="background: white; padding: 1rem; border-radius: 12px; margin-bottom: 1rem; border-left: 4px solid ${verdictColor};">
                            <h6 style="color: var(--text-dark); margin: 0 0 0.75rem 0; font-weight: 700; display: flex; align-items: center; gap: 0.5rem;">
                                <i class="fas fa-lightbulb" style="color: ${verdictColor};"></i>
                                Why This Verdict?
                            </h6>
                            <p style="color: var(--text-main); margin: 0; font-size: 0.95rem; line-height: 1.6;">
                                ${data.reasoning}
                            </p>
                        </div>
                    ` : ''}
                    
                    <!-- Allocation Strategy -->
                    ${data.allocation_strategy ? `
                        <div style="background: white; padding: 1rem; border-radius: 12px; margin-bottom: 1rem;">
                            <h6 style="color: var(--text-dark); margin: 0 0 0.75rem 0; font-weight: 700; display: flex; align-items: center; gap: 0.5rem;">
                                <i class="fas fa-chart-pie" style="color: var(--primary);"></i>
                                Allocation Strategy
                            </h6>
                            <p style="color: var(--text-main); margin: 0; font-size: 0.95rem; line-height: 1.6;">
                                ${data.allocation_strategy}
                            </p>
                        </div>
                    ` : ''}
                    
                    <!-- Risk Warnings -->
                    ${data.risk_warnings && data.risk_warnings.length > 0 ? `
                        <div style="background: rgba(239, 68, 68, 0.05); padding: 1rem; border-radius: 12px; margin-bottom: 1rem; border-left: 4px solid var(--danger);">
                            <h6 style="color: var(--danger); margin: 0 0 0.75rem 0; font-weight: 700; display: flex; align-items: center; gap: 0.5rem;">
                                <i class="fas fa-exclamation-triangle"></i>
                                Important Risk Warnings
                            </h6>
                            <ul style="margin: 0; padding-left: 1.5rem; color: var(--text-main); font-size: 0.9rem; line-height: 1.8;">
                                ${data.risk_warnings.map(warning => `<li>${warning}</li>`).join('')}
                            </ul>
                        </div>
                    ` : ''}
                    
                    <!-- Action Plan -->
                    ${data.action_plan && data.action_plan.length > 0 ? `
                        <div style="background: linear-gradient(135deg, rgba(16, 185, 129, 0.05), rgba(6, 182, 212, 0.05)); padding: 1rem; border-radius: 12px; border-left: 4px solid var(--success);">
                            <h6 style="color: var(--success); margin: 0 0 0.75rem 0; font-weight: 700; display: flex; align-items: center; gap: 0.5rem;">
                                <i class="fas fa-tasks"></i>
                                Your Action Plan
                            </h6>
                            <ol style="margin: 0; padding-left: 1.5rem; color: var(--text-main); font-size: 0.9rem; line-height: 1.8;">
                                ${data.action_plan.map(step => `<li>${step}</li>`).join('')}
                            </ol>
                        </div>
                    ` : ''}
                </div>
            `;
        }
        
        // AI Investment Verdict (if available - old format for backward compatibility)
        if (data.ai_verdict) {
            const verdict = data.ai_verdict;
            
            // Determine verdict styling
            let verdictColor, verdictIcon, verdictText;
            if (verdict.verdict === 'INVEST') {
                verdictColor = 'var(--success)';
                verdictIcon = '✅';
                verdictText = 'RECOMMENDED TO INVEST';
            } else if (verdict.verdict === 'INVEST_WITH_CAUTION') {
                verdictColor = 'var(--warning)';
                verdictIcon = '⚠️';
                verdictText = 'INVEST WITH CAUTION';
            } else {
                verdictColor = 'var(--danger)';
                verdictIcon = '❌';
                verdictText = 'NOT RECOMMENDED';
            }
            
            html += `
                <div style="background: linear-gradient(135deg, rgba(99, 102, 241, 0.05), rgba(236, 72, 153, 0.05)); padding: 1.5rem; border-radius: 16px; margin-top: 1.5rem; border: 2px solid ${verdictColor}; box-shadow: 0 8px 24px rgba(0,0,0,0.1);">
                    <!-- AI Verdict Header -->
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.25rem; padding-bottom: 1rem; border-bottom: 2px solid var(--border-color);">
                        <div>
                            <h5 style="color: var(--primary); margin: 0 0 0.5rem 0; font-weight: 700; display: flex; align-items: center; gap: 0.5rem;">
                                <i class="fas fa-robot"></i>
                                AI Investment Analysis
                            </h5>
                            <p style="color: var(--text-lighter); margin: 0; font-size: 0.85rem;">Powered by GPT-4o-mini</p>
                        </div>
                        <div style="text-align: right;">
                            <div style="background: ${verdictColor}; color: white; padding: 0.5rem 1rem; border-radius: 8px; font-weight: 700; font-size: 0.9rem;">
                                ${verdictIcon} ${verdictText}
                            </div>
                            <p style="color: var(--text-lighter); margin: 0.5rem 0 0 0; font-size: 0.8rem;">
                                Confidence: ${verdict.confidence}%
                            </p>
                        </div>
                    </div>
                    
                    <!-- Reasoning -->
                    <div style="background: white; padding: 1rem; border-radius: 12px; margin-bottom: 1rem; border-left: 4px solid ${verdictColor};">
                        <h6 style="color: var(--text-dark); margin: 0 0 0.75rem 0; font-weight: 700; display: flex; align-items: center; gap: 0.5rem;">
                            <i class="fas fa-lightbulb" style="color: ${verdictColor};"></i>
                            Why This Verdict?
                        </h6>
                        <p style="color: var(--text-main); margin: 0; font-size: 0.95rem; line-height: 1.6;">
                            ${verdict.reasoning}
                        </p>
                    </div>
                    
                    <!-- AI-Recommended Allocation Strategy -->
                    ${verdict.fund_analysis && verdict.fund_analysis.length > 0 ? `
                        <div style="background: white; padding: 1rem; border-radius: 12px; margin-bottom: 1rem;">
                            <h6 style="color: var(--text-dark); margin: 0 0 1rem 0; font-weight: 700; display: flex; align-items: center; gap: 0.5rem;">
                                <i class="fas fa-chart-pie" style="color: var(--primary);"></i>
                                AI-Recommended Fund Allocation
                            </h6>
                            <div style="display: grid; gap: 0.75rem;">
                                ${verdict.fund_analysis.map((fa, idx) => `
                                    <div style="display: flex; align-items: center; gap: 1rem; padding: 0.75rem; background: linear-gradient(135deg, rgba(99, 102, 241, 0.05), rgba(6, 182, 212, 0.05)); border-radius: 8px;">
                                        <div style="min-width: 60px; text-align: center;">
                                            <div style="font-size: 1.5rem; font-weight: 800; color: var(--primary);">
                                                ${fa.allocation_pct}%
                                            </div>
                                        </div>
                                        <div style="flex: 1;">
                                            <p style="margin: 0; font-weight: 700; color: var(--text-dark); font-size: 0.9rem;">
                                                ${fa.fund_name.substring(0, 50)}${fa.fund_name.length > 50 ? '...' : ''}
                                            </p>
                                            <p style="margin: 0.25rem 0 0 0; color: var(--text-lighter); font-size: 0.8rem;">
                                                ${fa.recommendation || 'AI Recommended'}
                                            </p>
                                        </div>
                                    </div>
                                `).join('')}
                            </div>
                        </div>
                    ` : ''}
                    
                    <!-- Risk Warnings -->
                    ${verdict.risk_warnings && verdict.risk_warnings.length > 0 ? `
                        <div style="background: rgba(239, 68, 68, 0.05); padding: 1rem; border-radius: 12px; margin-bottom: 1rem; border-left: 4px solid var(--danger);">
                            <h6 style="color: var(--danger); margin: 0 0 0.75rem 0; font-weight: 700; display: flex; align-items: center; gap: 0.5rem;">
                                <i class="fas fa-exclamation-triangle"></i>
                                Important Risk Warnings
                            </h6>
                            <ul style="margin: 0; padding-left: 1.5rem; color: var(--text-main); font-size: 0.9rem; line-height: 1.8;">
                                ${verdict.risk_warnings.map(warning => `<li>${warning}</li>`).join('')}
                            </ul>
                        </div>
                    ` : ''}
                    
                    <!-- Action Plan -->
                    ${verdict.action_plan && verdict.action_plan.length > 0 ? `
                        <div style="background: linear-gradient(135deg, rgba(16, 185, 129, 0.05), rgba(6, 182, 212, 0.05)); padding: 1rem; border-radius: 12px; border-left: 4px solid var(--success);">
                            <h6 style="color: var(--success); margin: 0 0 0.75rem 0; font-weight: 700; display: flex; align-items: center; gap: 0.5rem;">
                                <i class="fas fa-tasks"></i>
                                Your Action Plan
                            </h6>
                            <ol style="margin: 0; padding-left: 1.5rem; color: var(--text-main); font-size: 0.9rem; line-height: 1.8;">
                                ${verdict.action_plan.map(step => `<li>${step}</li>`).join('')}
                            </ol>
                        </div>
                    ` : ''}
                </div>
            `;
        }
        
        container.innerHTML = html;
    } catch (error) {
        console.error('Failed to load recommendations:', error);
        document.getElementById('recommendationsList').innerHTML = `
            <div style="padding: 2rem; text-align: center; background: rgba(239, 68, 68, 0.1); border-radius: 8px; border: 2px solid var(--danger);">
                <i class="fas fa-exclamation-triangle" style="font-size: 2rem; color: var(--danger); margin-bottom: 1rem;"></i>
                <p style="color: var(--danger); font-weight: 700; margin: 0;">Unable to load recommendations</p>
                <p style="color: var(--text-light); margin: 0.5rem 0 0 0; font-size: 0.9rem;">
                    ${error.message || 'Please try again later'}
                </p>
            </div>
        `;
    }
}

function createAllocationChart(allocation) {
    const ctx = document.getElementById('allocationChart');
    
    if (allocationChart) {
        allocationChart.destroy();
    }
    
    const colors = ['#6366f1', '#10b981', '#f59e0b'];
    const data = Object.entries(allocation).map(([key, value]) => ({
        name: key,
        value: value
    }));
    
    allocationChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: data.map(d => d.name),
            datasets: [{
                data: data.map(d => d.value),
                backgroundColor: colors,
                borderColor: 'white',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
}

function createSimulationChart(samples, target, years) {
    const ctx = document.getElementById('simulationChart');
    
    if (simulationChart) {
        simulationChart.destroy();
    }
    
    // Create bins for histogram
    const min = Math.min(...samples);
    const max = Math.max(...samples);
    const binCount = 50;
    const binSize = (max - min) / binCount;
    const bins = Array(binCount).fill(0);
    
    samples.forEach(sample => {
        const binIndex = Math.min(
            Math.floor((sample - min) / binSize),
            binCount - 1
        );
        bins[binIndex]++;
    });
    
    const binLabels = Array.from({ length: binCount }, (_, i) => {
        const binMin = min + i * binSize;
        return `₹${(binMin / 100000).toFixed(1)}L`;
    });
    
    simulationChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: binLabels,
            datasets: [{
                label: 'Frequency',
                data: bins,
                backgroundColor: '#6366f1',
                borderColor: '#4f46e5',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'x',
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Frequency'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Final Portfolio Value'
                    }
                }
            }
        }
    });
}

function displayCalculationSuggestions(suggestions) {
    let suggestionsSection = document.getElementById('suggestionsSection');
    if (!suggestionsSection) {
        suggestionsSection = document.createElement('div');
        suggestionsSection.id = 'suggestionsSection';
        suggestionsSection.style.cssText = `
            background: linear-gradient(135deg, rgba(99, 102, 241, 0.05), rgba(6, 182, 212, 0.05));
            border: 2px solid var(--primary);
            padding: 2.5rem;
            border-radius: 16px;
            margin: 2.5rem 0;
        `;
        document.getElementById('resultsCard').appendChild(suggestionsSection);
    }

    let html = `<h4 style="color: var(--primary); margin-bottom: 2rem; display: flex; align-items: center; gap: 0.75rem; font-size: 1.25rem;">
        <i class="fas fa-chart-pie"></i> Detailed Calculation Analysis
    </h4>`;

    if (suggestions.investment_analysis) {
        html += `<div style="margin-bottom: 2rem;"><h5 style="color: var(--text-dark); margin-bottom: 1rem; font-weight: 700;">💰 Investment Analysis</h5>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem;">`;
        suggestions.investment_analysis.forEach(item => {
            html += `<div style="background: white; padding: 1.25rem; border-radius: 8px; border-left: 4px solid var(--primary); box-shadow: var(--shadow-sm);">
                    <p style="color: var(--text-lighter); margin: 0 0 0.5rem 0; font-size: 0.85rem; font-weight: 600; text-transform: uppercase;">${item.title}</p>
                    <p style="color: var(--primary); font-size: 1.5rem; font-weight: 800; margin: 0 0 0.5rem 0;">${item.value}</p>
                    <p style="color: var(--text-light); margin: 0; font-size: 0.85rem; line-height: 1.4;">${item.description}</p>
                </div>`;
        });
        html += `</div></div>`;
    }

    if (suggestions.risk_adjustments && suggestions.risk_adjustments.length > 0) {
        html += `<div style="margin-bottom: 2rem;"><h5 style="color: var(--text-dark); margin-bottom: 1rem; font-weight: 700;">⚡ Optimization Suggestions</h5>
            <div style="display: flex; flex-direction: column; gap: 1rem;">`;
        suggestions.risk_adjustments.forEach((adj) => {
            const bgColor = adj.type === 'warning' ? 'rgba(239, 68, 68, 0.05)' : 'rgba(16, 185, 129, 0.05)';
            const borderColor = adj.type === 'warning' ? 'var(--danger)' : 'var(--success)';
            html += `<div style="background: ${bgColor}; border: 2px solid ${borderColor}; padding: 1.5rem; border-radius: 8px;">
                    <h6 style="color: ${borderColor}; margin: 0 0 0.75rem 0; font-weight: 700;">${adj.type === 'warning' ? '⚠️' : '✓'} ${adj.title}</h6>
                    ${adj.description ? `<p style="color: var(--text-main); margin: 0.5rem 0; font-size: 0.95rem;">${adj.description}</p>` : ''}
                    ${adj.current ? `<p style="color: var(--text-light); margin: 0.5rem 0; font-size: 0.9rem;"><strong>Current:</strong> ${adj.current}</p>` : ''}
                    ${adj.recommended ? `<p style="color: var(--success); margin: 0.5rem 0; font-size: 0.9rem; font-weight: 600;"><strong>Recommended:</strong> ${adj.recommended}</p>` : ''}
                </div>`;
        });
        html += `</div></div>`;
    }

    if (suggestions.optimization_tips) {
        html += `<div><h5 style="color: var(--text-dark); margin-bottom: 1rem; font-weight: 700;">💡 Smart Tips</h5>
            <div style="display: flex; flex-direction: column; gap: 1rem;">`;
        suggestions.optimization_tips.forEach(tip => {
            html += `<div style="background: white; padding: 1.5rem; border-radius: 8px; border-left: 4px solid var(--secondary); box-shadow: var(--shadow-sm);">
                    <h6 style="color: var(--secondary); margin: 0 0 0.75rem 0; font-weight: 700;">🎯 ${tip.title}</h6>
                    <ul style="margin: 0; padding-left: 1.5rem; color: var(--text-main);">`;
            tip.tips.forEach(t => {
                html += `<li style="margin: 0.5rem 0; font-size: 0.9rem; line-height: 1.5;">${t}</li>`;
            });
            html += `</ul></div>`;
        });
        html += `</div></div>`;
    }

    suggestionsSection.innerHTML = html;
}

async function createPlan(event) {
    event.preventDefault();
    
    // Get form values
    const name = document.getElementById('name').value.trim();
    const email = document.getElementById('email').value.trim();
    const goalSelect = document.getElementById('goalSelect').value;
    const customGoal = document.getElementById('customGoal').value.trim();
    const goal = goalSelect === 'custom' ? customGoal : goalSelect;
    const target = parseFloat(document.getElementById('target').value);
    const years = parseInt(document.getElementById('years').value);
    const risk = parseInt(document.getElementById('risk').value);
    const current = parseFloat(document.getElementById('current').value) || 0;
    
    // Validate
    if (!name) {
        showAlert('Please enter your name', 'error');
        return;
    }
    
    if (!goal || goal.trim() === '') {
        showAlert('Please select or enter your investment goal', 'error');
        return;
    }
    
    if (target <= 0 || isNaN(target)) {
        showAlert('Please enter a valid investment target amount', 'error');
        return;
    }
    
    if (years <= 0 || isNaN(years)) {
        showAlert('Please enter a valid investment period', 'error');
        return;
    }
    
    if (current < 0 || isNaN(current)) {
        showAlert('Please enter a valid current amount', 'error');
        return;
    }
    
    try {
        showModal(true);
        
        const result = await fetchAPI('/plan', {
            method: 'POST',
            body: JSON.stringify({
                name,
                email,
                goal,
                target,
                years,
                risk,
                current
            })
        });
        
        if (!result.success || !result.plan) {
            showAlert('Invalid response from server', 'error');
            showModal(false);
            return;
        }
        
        const plan = result.plan;
        
        // Store plan context for AI advisor
        currentPlanContext = {
            risk: plan.risk,
            goal: plan.goal,
            years: plan.years,
            current: plan.current,
            monthly: plan.monthly_investment,
            target: plan.target
        };
        
        // Show results - wait a moment for DOM to be ready
        setTimeout(() => {
            const resultsCard = document.getElementById('resultsCard');
            if (resultsCard) {
                resultsCard.classList.remove('hidden');
                
                // Update result items with color coding
                const monthlyEl = document.getElementById('monthlyResult');
                const successEl = document.getElementById('successResult');
                const returnEl = document.getElementById('returnResult');
                const volEl = document.getElementById('volatilityResult');
                
                if (monthlyEl) {
                    monthlyEl.textContent = formatCurrency(plan.monthly_investment);
                    monthlyEl.parentElement.classList.remove('success', 'warning', 'danger');
                    monthlyEl.parentElement.classList.add('primary');
                }
                
                if (successEl) {
                    const successPct = plan.sim.success_pct;
                    successEl.textContent = successPct.toFixed(1) + '%';
                    
                    // Color code based on success probability
                    const parent = successEl.parentElement;
                    parent.classList.remove('success', 'warning', 'danger');
                    
                    if (successPct >= 70) {
                        parent.classList.add('success');
                    } else if (successPct >= 30) {
                        parent.classList.add('warning');
                    } else {
                        parent.classList.add('danger');
                    }
                }
                
                if (returnEl) {
                    returnEl.textContent = formatPercent(plan.expected_return);
                    returnEl.parentElement.classList.remove('success', 'warning', 'danger');
                    returnEl.parentElement.classList.add('primary');
                }
                
                if (volEl) {
                    volEl.textContent = formatPercent(plan.expected_vol);
                    volEl.parentElement.classList.remove('success', 'warning', 'danger');
                    volEl.parentElement.classList.add('primary');
                }
                
                // Update percentiles
                const p5 = document.getElementById('p5Result');
                const p25 = document.getElementById('p25Result');
                const median = document.getElementById('medianResult');
                const p75 = document.getElementById('p75Result');
                const p90 = document.getElementById('p90Result');
                
                if (p5) p5.textContent = formatCurrency(plan.sim.p5);
                if (p25) p25.textContent = formatCurrency(plan.sim.p25);
                if (median) median.textContent = formatCurrency(plan.sim.median);
                if (p75) p75.textContent = formatCurrency(plan.sim.p75);
                if (p90) p90.textContent = formatCurrency(plan.sim.p90);
                
                // Create charts
                try {
                    if (plan.allocation) {
                        createAllocationChart(plan.allocation);
                    }
                    if (plan.sim && plan.sim.samples) {
                        createSimulationChart(plan.sim.samples, plan.target, plan.years);
                    }
                } catch (chartError) {
                    console.error('Chart error:', chartError);
                }
            }
        }, 100);
        
        // Load recommendations
        try {
            await loadAllRecommendations(plan.risk, plan.goal, plan.years, plan.monthly_investment, plan.current);
            const recommendationsCard = document.getElementById('recommendationsCard');
            if (recommendationsCard) {
                recommendationsCard.style.display = 'block';
            }
        } catch (recError) {
            console.error('Recommendations error:', recError);
        }
        
        // Display calculation suggestions if available
        if (plan.suggestions) {
            displayCalculationSuggestions(plan.suggestions);
        }
        
        // Store plan in session storage for download
        sessionStorage.setItem('currentPlan', JSON.stringify(plan));
        
        showAlert('✅ Investment plan created successfully!', 'success');
        
        // Scroll to results after a moment
        setTimeout(() => {
            const resultsCard = document.getElementById('resultsCard');
            if (resultsCard) {
                resultsCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        }, 300);
    } catch (error) {
        console.error('Plan creation error:', error);
        showAlert('Failed to create investment plan: ' + (error.message || 'Unknown error'), 'error');
    } finally {
        showModal(false);
    }
}

function downloadPlan() {
    const plan = JSON.parse(sessionStorage.getItem('currentPlan'));
    const recommendations = JSON.parse(sessionStorage.getItem('currentRecommendations') || '{}');
    const insights = sessionStorage.getItem('currentInsights') || '';
    
    if (!plan) {
        showAlert('No plan to download', 'error');
        return;
    }
    
    let content = `
╔════════════════════════════════════════════════════════════════╗
║           DREAMWEALTH INVESTMENT PLAN                          ║
║           AI-Powered Financial Planning                        ║
╚════════════════════════════════════════════════════════════════╝

📊 YOUR INVESTMENT PROFILE
${'═'.repeat(65)}
Goal: ${plan.goal}
Target Amount: ${formatCurrency(plan.target)}
Time Horizon: ${plan.years} years
Risk Tolerance: ${plan.risk}/10
Current Savings: ${formatCurrency(plan.current || 0)}
Monthly Investment: ${formatCurrency(plan.monthly_investment)}

💰 EXPECTED RESULTS
${'═'.repeat(65)}
Success Probability: ${plan.sim.success_pct.toFixed(1)}%
Expected Annual Return: ${formatPercent(plan.expected_return)}
Expected Volatility: ${formatPercent(plan.expected_vol)}

📈 WEALTH PROJECTIONS (₹)
${'═'.repeat(65)}
Pessimistic (5th %ile): ${formatCurrency(plan.sim.p5)}
Conservative (25th %ile): ${formatCurrency(plan.sim.p25)}
Most Likely (Median): ${formatCurrency(plan.sim.median)}
Optimistic (75th %ile): ${formatCurrency(plan.sim.p75)}
Best Case (90th %ile): ${formatCurrency(plan.sim.p90)}

🎯 ASSET ALLOCATION
${'═'.repeat(65)}
${Object.entries(plan.allocation)
    .map(([asset, alloc]) => `${asset.padEnd(15)}: ${(alloc * 100).toFixed(1)}%`)
    .join('\n')}
`;

    // Add Mutual Fund Recommendations
    if (recommendations.mutual_funds && recommendations.mutual_funds.length > 0) {
        content += `\n\n💼 RECOMMENDED MUTUAL FUNDS
${'═'.repeat(65)}\n`;
        recommendations.mutual_funds.forEach((fund, idx) => {
            content += `\n${idx + 1}. ${fund.fund_name || fund.scheme_name}\n`;
            content += `   Category: ${fund.category}\n`;
            content += `   Allocation: ${fund.allocation_pct?.toFixed(1)}%\n`;
            content += `   Expected Return: ${fund.annual_return?.toFixed(2)}%\n`;
            content += `   Volatility: ${fund.volatility?.toFixed(2)}%\n`;
            content += `   Sharpe Ratio: ${fund.sharpe_ratio?.toFixed(2)}\n`;
            if (fund.rationale) {
                content += `   Rationale: ${fund.rationale}\n`;
            }
        });
    }

    // Add Stock Recommendations
    if (recommendations.stocks && recommendations.stocks.length > 0) {
        content += `\n\n📊 RECOMMENDED STOCKS
${'═'.repeat(65)}\n`;
        recommendations.stocks.forEach((stock, idx) => {
            content += `\n${idx + 1}. ${stock.company_name} (${stock.ticker})\n`;
            content += `   Sector: ${stock.sector}\n`;
            content += `   Allocation: ${stock.allocation_pct?.toFixed(1)}%\n`;
            content += `   Annual Return: ${stock.annual_return?.toFixed(2)}%\n`;
            content += `   ROE: ${stock.roe?.toFixed(2)}%\n`;
            content += `   P/E Ratio: ${stock.pe_ratio?.toFixed(2)}\n`;
            content += `   Sharpe Ratio: ${stock.sharpe_ratio?.toFixed(2)}\n`;
            content += `   Volatility: ${stock.volatility?.toFixed(2)}%\n`;
        });
    }

    // Add Optimal Portfolio if available
    if (recommendations.optimal) {
        content += `\n\n🏆 OPTIMAL HYBRID PORTFOLIO\n${'═'.repeat(65)}\n`;
        content += `Strategy: ${recommendations.optimal.strategy_type}\n`;
        content += `Fund Allocation: ${recommendations.optimal.allocation?.mutual_funds_pct}%\n`;
        content += `Stock Allocation: ${recommendations.optimal.allocation?.stocks_pct}%\n\n`;
        
        if (recommendations.optimal.mutual_funds) {
            content += `Mutual Funds:\n`;
            recommendations.optimal.mutual_funds.forEach((fund, idx) => {
                content += `  ${idx + 1}. ${fund.fund_name} - ${fund.allocation_pct?.toFixed(1)}%\n`;
            });
        }
        
        if (recommendations.optimal.stocks) {
            content += `\nStocks:\n`;
            recommendations.optimal.stocks.forEach((stock, idx) => {
                content += `  ${idx + 1}. ${stock.company_name} - ${stock.allocation_pct?.toFixed(1)}%\n`;
            });
        }
    }

    // Add AI Insights
    if (insights) {
        content += `\n\n🧠 AI FINANCIAL INSIGHTS\n${'═'.repeat(65)}\n${insights}\n`;
    }

    content += `\n\n${'═'.repeat(65)}\nGenerated: ${new Date(plan.created_at).toLocaleString()}\nPowered by DreamWealth Planner - AI Investment Planning\n`;
    
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `DreamWealth-Plan-${plan.goal.replace(/\s+/g, '-')}-${new Date().getTime()}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
    
    showAlert('✅ Investment plan downloaded successfully!', 'success');
}

// ============================================================================
// Event Listeners
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    // Load initial data
    loadMarketData();
    // loadMutualFunds();  // Removed - Top Mutual Funds section removed from UI
    
    // Set up form submission
    document.getElementById('plannerForm').addEventListener('submit', createPlan);
    
    // Update risk display
    document.getElementById('risk').addEventListener('input', (e) => {
        document.getElementById('riskValue').textContent = e.target.value;
    });
    
    // Smooth scroll nav links - Fix for navigation
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const href = link.getAttribute('href');
            if (href && href.startsWith('#')) {
                const targetId = href.substring(1);
                const element = document.getElementById(targetId);
                if (element) {
                    // Remove active class from all links
                    document.querySelectorAll('.nav-link').forEach(l => l.classList.remove('active'));
                    // Add active class to clicked link
                    link.classList.add('active');
                    // Smooth scroll to section
                    element.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            }
        });
    });
    
    // Update nav link active state on scroll
    window.addEventListener('scroll', () => {
        let current = '';
        ['home', 'market', 'planner'].forEach(id => {
            const element = document.getElementById(id);
            if (element && element.offsetTop <= window.scrollY + 150) {
                current = id;
            }
        });
        
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
            const href = link.getAttribute('href');
            if (href === `#${current}`) {
                link.classList.add('active');
            }
        });
    });
    
    // Hero cards click handlers - Simple and direct approach
    const heroCards = document.querySelectorAll('[data-target]');
    console.log('🎯 Found cards with data-target:', heroCards.length);
    
    heroCards.forEach((card, index) => {
        const target = card.getAttribute('data-target');
        console.log(`🎯 Card ${index}: target="${target}"`);
        
        // Make it clearly clickable
        card.style.cursor = 'pointer';
        card.style.userSelect = 'none';
        
        // Add click handler
        card.onclick = function(e) {
            console.log('🖱️ CARD CLICKED! Target:', target);
            
            const targetElement = document.getElementById(target);
            if (targetElement) {
                console.log('✅ Found element, scrolling to:', target);
                
                // Scroll to target
                targetElement.scrollIntoView({ 
                    behavior: 'smooth', 
                    block: 'start'
                });
                
                // Update active nav
                document.querySelectorAll('.nav-link').forEach(link => {
                    link.classList.remove('active');
                    if (link.getAttribute('href') === `#${target}`) {
                        link.classList.add('active');
                    }
                });
            } else {
                console.error('❌ Element not found:', target);
            }
            
            return false; // Prevent any default action
        };
        
        // Visual feedback on hover
        card.onmouseenter = function() {
            console.log('👆 Hover on card:', target);
        };
    });
    
    console.log('✅ Hero cards initialized');
    
    // Refresh market data every 5 minutes
    setInterval(loadMarketData, 5 * 60 * 1000);
});

// ============================================================================
// Initialize
// ============================================================================

// Tab switching function
function switchRecommendationTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Remove active from all buttons
    document.querySelectorAll('.tab-button').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // Show selected tab
    const selectedTab = document.getElementById(`${tabName}-tab`);
    if (selectedTab) {
        selectedTab.classList.add('active');
    }
    
    // Activate button
    event.target.closest('.tab-button').classList.add('active');
}

// Load all three recommendation types
async function loadAllRecommendations(risk, goal, years, monthly, current) {
    // Load mutual funds only
    await loadMutualFundsRecommendations(risk, goal, years, monthly);
    
    // Load stocks only
    await loadStockRecommendations(risk, monthly * years);
    
    // Load optimal portfolio (combined)
    await loadOptimalPortfolio(risk, goal, years, monthly);
    
    // Load AI insights
    await loadAIInsights(risk, goal, years, monthly, current || 0);
    
    // Update quick summary panel
    updateQuickSummary(risk, goal, years, monthly);
}

// Update quick summary panel
function updateQuickSummary(risk, goal, years, monthly) {
    const plan = JSON.parse(sessionStorage.getItem('currentPlan'));
    const summaryPanel = document.getElementById('quickSummary');
    
    if (summaryPanel && plan) {
        summaryPanel.style.display = 'block';
        
        document.getElementById('summaryMonthly').textContent = formatCurrency(monthly);
        document.getElementById('summaryYears').textContent = `${years} years`;
        document.getElementById('summarySuccess').textContent = `${plan.sim.success_pct.toFixed(1)}%`;
        document.getElementById('summaryExpected').textContent = `Expected: ${formatCurrency(plan.sim.median)}`;
        
        let strategy = 'Balanced';
        if (risk <= 3) strategy = 'Conservative';
        else if (risk >= 7) strategy = 'Aggressive';
        
        document.getElementById('summaryStrategy').textContent = strategy;
        document.getElementById('summaryRisk').textContent = `Risk: ${risk}/10`;
    }
}

// Load mutual funds recommendations (Tab 1)
async function loadMutualFundsRecommendations(risk, goal, years, monthly) {
    try {
        const result = await fetchAPI('/recommendations', {
            method: 'POST',
            body: JSON.stringify({ risk, goal, years, monthly_investment: monthly, current: 0 })
        });
        
        const data = result.data;
        const container = document.getElementById('mutualFundsList');
        
        let html = '';
        
        // Show recommended funds
        if (data.recommended_funds && data.recommended_funds.length > 0) {
            data.recommended_funds.forEach((fund, idx) => {
                const fundName = fund.fund_name || fund.scheme_name || 'Unknown Fund';
                const allocation = fund.allocation_pct || 0;
                const rationale = fund.rationale || 'Recommended for your portfolio';
                const annualReturn = fund.annual_return || fund.returns?.cagr_1y || 0;
                const volatility = fund.volatility || fund.risk_metrics?.volatility || 0;
                const sharpe = fund.sharpe_ratio || fund.risk_metrics?.sharpe_ratio || 0;
                
                html += `
                    <div class="fund-item">
                        <div class="item-header">
                            <div class="item-name">${idx + 1}. ${fundName}</div>
                            <div class="item-allocation">${allocation.toFixed(1)}%</div>
                        </div>
                        <div class="item-details">
                            <div class="item-detail"><strong>Category:</strong> ${fund.category || 'N/A'}</div>
                            <div class="item-detail"><strong>Return:</strong> ${annualReturn.toFixed(2)}%</div>
                            <div class="item-detail"><strong>Volatility:</strong> ${volatility.toFixed(2)}%</div>
                            <div class="item-detail"><strong>Sharpe:</strong> ${sharpe.toFixed(2)}</div>
                        </div>
                        <div class="item-rationale"><strong>Why:</strong> ${rationale}</div>
                    </div>
                `;
            });
        } else {
            html = '<p style="color: var(--text-light);">No mutual fund recommendations available</p>';
        }
        
        container.innerHTML = html;
        
        // Store for download
        const currentRecs = JSON.parse(sessionStorage.getItem('currentRecommendations') || '{}');
        currentRecs.mutual_funds = data.recommended_funds || [];
        sessionStorage.setItem('currentRecommendations', JSON.stringify(currentRecs));
    } catch (error) {
        console.error('Error loading mutual funds:', error);
        document.getElementById('mutualFundsList').innerHTML = '<p style="color: var(--danger);">Failed to load recommendations</p>';
    }
}

// Load stock recommendations (Tab 2)
async function loadStockRecommendations(risk, investmentAmount) {
    try {
        const result = await fetchAPI('/stock-recommendations', {
            method: 'POST',
            body: JSON.stringify({ risk, investment_amount: investmentAmount })
        });
        
        const data = result.data;
        const container = document.getElementById('stocksList');
        
        let html = '';
        
        if (data.stocks && data.stocks.length > 0) {
            data.stocks.forEach((stock, idx) => {
                html += `
                    <div class="stock-item">
                        <div class="item-header">
                            <div class="item-name">${idx + 1}. ${stock.company_name} (${stock.ticker})</div>
                            <div class="item-allocation">${stock.allocation_pct.toFixed(1)}%</div>
                        </div>
                        <div class="item-details">
                            <div class="item-detail"><strong>Sector:</strong> ${stock.sector}</div>
                            <div class="item-detail"><strong>Return:</strong> ${stock.annual_return.toFixed(2)}%</div>
                            <div class="item-detail"><strong>ROE:</strong> ${stock.roe ? stock.roe.toFixed(2) + '%' : 'N/A'}</div>
                            <div class="item-detail"><strong>P/E:</strong> ${stock.pe_ratio ? stock.pe_ratio.toFixed(2) : 'N/A'}</div>
                            <div class="item-detail"><strong>Sharpe:</strong> ${stock.sharpe_ratio.toFixed(2)}</div>
                            <div class="item-detail"><strong>Volatility:</strong> ${stock.volatility.toFixed(2)}%</div>
                        </div>
                    </div>
                `;
            });
        } else {
            html = '<p style="color: var(--text-light);">No stock recommendations available</p>';
        }
        
        container.innerHTML = html;
        
        // Store for download
        const currentRecs = JSON.parse(sessionStorage.getItem('currentRecommendations') || '{}');
        currentRecs.stocks = data.stocks || [];
        sessionStorage.setItem('currentRecommendations', JSON.stringify(currentRecs));
    } catch (error) {
        console.error('Error loading stocks:', error);
        document.getElementById('stocksList').innerHTML = '<p style="color: var(--danger);">Failed to load stock recommendations</p>';
    }
}

// Load optimal portfolio (Tab 3 - Combined)
async function loadOptimalPortfolio(risk, goal, years, monthly) {
    try {
        const result = await fetchAPI('/optimal-portfolio', {
            method: 'POST',
            body: JSON.stringify({ risk, goal, years, monthly_investment: monthly })
        });
        
        const data = result.data;
        
        // Show allocation summary
        const allocationContainer = document.getElementById('optimalAllocation');
        const fundPct = data.allocation.mutual_funds_pct;
        const stockPct = data.allocation.stocks_pct;
        
        allocationContainer.innerHTML = `
            <h6><i class="fas fa-chart-pie"></i> Portfolio Allocation (${data.strategy_type})</h6>
            <div class="allocation-bars">
                <div class="allocation-bar">
                    <div class="allocation-bar-label">
                        <span>Mutual Funds</span>
                        <span>${fundPct}%</span>
                    </div>
                    <div class="allocation-bar-bg">
                        <div class="allocation-bar-fill" style="width: ${fundPct}%"></div>
                    </div>
                </div>
                <div class="allocation-bar">
                    <div class="allocation-bar-label">
                        <span>Stocks</span>
                        <span>${stockPct}%</span>
                    </div>
                    <div class="allocation-bar-bg">
                        <div class="allocation-bar-fill" style="width: ${stockPct}%; background: linear-gradient(90deg, var(--accent), var(--warning));"></div>
                    </div>
                </div>
            </div>
        `;
        
        // Show mutual funds
        const fundsContainer = document.getElementById('optimalFundsList');
        let fundsHtml = '';
        if (data.mutual_funds && data.mutual_funds.length > 0) {
            data.mutual_funds.forEach((fund, idx) => {
                fundsHtml += `
                    <div class="fund-item">
                        <div class="item-header">
                            <div class="item-name">${idx + 1}. ${fund.fund_name}</div>
                            <div class="item-allocation">${fund.allocation_pct.toFixed(1)}%</div>
                        </div>
                        <div class="item-details">
                            <div class="item-detail"><strong>Return:</strong> ${(fund.annual_return || 0).toFixed(2)}%</div>
                            <div class="item-detail"><strong>Sharpe:</strong> ${(fund.sharpe_ratio || 0).toFixed(2)}</div>
                        </div>
                    </div>
                `;
            });
        } else {
            fundsHtml = '<p style="color: var(--text-light); font-size: 0.9rem;">No funds in optimal portfolio</p>';
        }
        fundsContainer.innerHTML = fundsHtml;
        
        // Show stocks
        const stocksContainer = document.getElementById('optimalStocksList');
        let stocksHtml = '';
        if (data.stocks && data.stocks.length > 0) {
            data.stocks.forEach((stock, idx) => {
                stocksHtml += `
                    <div class="stock-item">
                        <div class="item-header">
                            <div class="item-name">${idx + 1}. ${stock.company_name || stock.ticker}</div>
                            <div class="item-allocation">${stock.allocation_pct.toFixed(1)}%</div>
                        </div>
                        <div class="item-details">
                            <div class="item-detail"><strong>Return:</strong> ${(stock.annual_return || 0).toFixed(2)}%</div>
                            <div class="item-detail"><strong>ROE:</strong> ${stock.roe ? stock.roe.toFixed(2) + '%' : 'N/A'}</div>
                        </div>
                    </div>
                `;
            });
        } else {
            stocksHtml = '<p style="color: var(--text-light); font-size: 0.9rem;">No stocks in optimal portfolio</p>';
        }
        stocksContainer.innerHTML = stocksHtml;
        
        // Store for download
        const currentRecs = JSON.parse(sessionStorage.getItem('currentRecommendations') || '{}');
        currentRecs.optimal = data;
        sessionStorage.setItem('currentRecommendations', JSON.stringify(currentRecs));
        
    } catch (error) {
        console.error('Error loading optimal portfolio:', error);
        document.getElementById('optimalAllocation').innerHTML = '<p style="color: var(--danger);">Failed to load optimal portfolio</p>';
    }
}

// Load AI Financial Insights (Educational explanations)
async function loadAIInsights(risk, goal, years, monthly, current) {
    try {
        const insightsCard = document.getElementById('insightsCard');
        const insightsContent = document.getElementById('insightsContent');
        
        // Show insights card
        if (insightsCard) {
            insightsCard.style.display = 'block';
        }
        
        // Show loading state
        insightsContent.innerHTML = `
            <div class="spinner"></div>
            <p>AI is analyzing your investment plan...</p>
        `;
        
        const result = await fetchAPI('/insights', {
            method: 'POST',
            body: JSON.stringify({ 
                risk, 
                goal, 
                years, 
                monthly_investment: monthly,
                current_savings: current || 0,
                target_amount: monthly * years * 12
            })
        });
        
        const data = result.data;
        
        // Display insights in a beautiful format
        let html = `
            <div style="padding: 1rem;">
                <h4 style="color: var(--success); margin-bottom: 1rem;">
                    <i class="fas fa-lightbulb"></i> ${data.title || 'Your Investment Strategy Explained'}
                </h4>
                <div style="white-space: pre-wrap; line-height: 1.8; color: var(--text-light);">
                    ${data.explanation || data.insights || 'AI insights will appear here'}
                </div>
            </div>
        `;
        
        insightsContent.innerHTML = html;
        
        // Store for download (plain text version)
        const plainText = (data.explanation || data.insights || '').replace(/<[^>]*>/g, '');
        sessionStorage.setItem('currentInsights', plainText);
    } catch (error) {
        console.error('Error loading AI insights:', error);
        const insightsContent = document.getElementById('insightsContent');
        if (insightsContent) {
            insightsContent.innerHTML = `
                <p style="color: var(--warning);">
                    <i class="fas fa-exclamation-triangle"></i> 
                    AI insights are temporarily unavailable. Your recommendations are ready above!
                </p>
            `;
        }
    }
}

// Initialize
window.addEventListener('load', () => {
    // Check if server is running
    fetch(`${API_BASE}/health`)
        .catch(() => {
            showAlert('Backend server is not running. Please start it with: python app_web.py', 'error');
        });
});
