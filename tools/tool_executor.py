import time
import random
from models.state import ToolCall

ALLOWED_TOOLS = ["analyze_market", "simulate_demand", "calculate_elasticity", "optimize_price", "generate_report"]


def tool_analyze_market(product_name, current_price, competitor_price, base_cost):
    price_gap = ((current_price - competitor_price) / competitor_price) * 100
    margin = ((current_price - base_cost) / current_price) * 100
    position = (
        "premium" if current_price > competitor_price * 1.1 else
        "discount" if current_price < competitor_price * 0.9 else
        "competitive"
    )
    return {
        "product": product_name,
        "current_price": current_price,
        "competitor_price": competitor_price,
        "base_cost": base_cost,
        "price_gap_percent": round(price_gap, 2),
        "current_margin_percent": round(margin, 2),
        "market_position": position,
        "recommendation": f"Product is {position}. Elasticity analysis recommended.",
    }


def tool_simulate_demand(price, base_price, base_demand, elasticity, seed=42):
    random.seed(seed + int(price * 10))
    noise = random.uniform(0.97, 1.03)
    demand = base_demand * ((price / base_price) ** elasticity) * noise
    demand = max(0, demand)
    revenue = price * demand
    profit_margin = ((price - base_price * 0.5) / price) * 100
    return {
        "price": round(price, 2),
        "demand_units": round(demand, 1),
        "revenue": round(revenue, 2),
        "elasticity_applied": elasticity,
    }


def tool_calculate_elasticity(prices, demands):
    elasticities = []
    for i in range(1, len(prices)):
        if prices[i - 1] > 0 and demands[i - 1] > 0:
            pct_demand = (demands[i] - demands[i - 1]) / demands[i - 1]
            pct_price = (prices[i] - prices[i - 1]) / prices[i - 1]
            if pct_price != 0:
                elasticities.append(pct_demand / pct_price)
    e = sum(elasticities) / len(elasticities) if elasticities else -1.5
    if e < -2:
        interp = "Highly elastic — consumers very sensitive to price"
    elif e < -1:
        interp = "Elastic — price increases will reduce total revenue"
    else:
        interp = "Inelastic — price increases will increase total revenue"
    return {"elasticity": round(e, 3), "interpretation": interp, "data_points": len(elasticities)}


def tool_optimize_price(curve_data, base_cost):
    if not curve_data:
        return {"optimal_price": 0}
    for p in curve_data:
        p["profit"] = (p["price"] - base_cost) * p["demand_units"]
    max_rev = max(curve_data, key=lambda x: x["revenue"])
    max_prof = max(curve_data, key=lambda x: x.get("profit", 0))
    rec_price = (max_rev["price"] + max_prof["price"]) / 2
    closest = min(curve_data, key=lambda x: abs(x["price"] - rec_price))
    margin = ((closest["price"] - base_cost) / closest["price"]) * 100
    return {
        "optimal_price": round(closest["price"], 2),
        "max_revenue": round(max_rev["revenue"], 2),
        "max_revenue_price": round(max_rev["price"], 2),
        "max_profit": round(max_prof.get("profit", 0), 2),
        "max_profit_price": round(max_prof["price"], 2),
        "recommended_price": round(closest["price"], 2),
        "expected_demand": round(closest["demand_units"], 1),
        "expected_revenue": round(closest["revenue"], 2),
        "expected_profit": round(closest.get("profit", 0), 2),
        "margin_percent": round(margin, 1),
    }


def tool_generate_report(product_name, market, optimization, elasticity, current_price):
    opt = optimization.get("optimal_price", 0)
    chg = ((opt - current_price) / current_price) * 100
    direction = "increase" if chg > 0 else "decrease"
    report = f"""# 📊 Pricing Recommendation Report
## Product: {product_name}

---

## Executive Summary
The optimal price for **{product_name}** is **${opt:.2f}**, representing a **{abs(chg):.1f}% {direction}** from the current price of ${current_price:.2f}.

## Market Analysis
| Metric | Value |
|--------|-------|
| Current Price | ${market.get('current_price', 0):.2f} |
| Competitor Price | ${market.get('competitor_price', 0):.2f} |
| Base Cost | ${market.get('base_cost', 0):.2f} |
| Market Position | {market.get('market_position', 'N/A').title()} |
| Current Margin | {market.get('current_margin_percent', 0):.1f}% |

## Price Elasticity Analysis
- **Elasticity Coefficient:** `{elasticity.get('elasticity', 0):.3f}`
- **Interpretation:** {elasticity.get('interpretation', 'N/A')}

## Optimal Pricing Recommendation
| Metric | Value |
|--------|-------|
| ✅ **Recommended Price** | **${optimization.get('recommended_price', 0):.2f}** |
| 💰 Expected Revenue | ${optimization.get('expected_revenue', 0):,.2f} |
| 📈 Expected Profit | ${optimization.get('expected_profit', 0):,.2f} |
| 📦 Expected Demand | {optimization.get('expected_demand', 0):.0f} units |
| 🎯 Profit Margin | {optimization.get('margin_percent', 0):.1f}% |

## Max Revenue vs Max Profit
| Strategy | Price | Outcome |
|----------|-------|---------|
| Max Revenue | ${optimization.get('max_revenue_price', 0):.2f} | ${optimization.get('max_revenue', 0):,.2f} revenue |
| Max Profit | ${optimization.get('max_profit_price', 0):.2f} | ${optimization.get('max_profit', 0):,.2f} profit |
| **Recommended (Balanced)** | **${opt:.2f}** | Best overall outcome |

## Action
> {"📈 **Raise your price.**" if chg > 0 else "📉 **Lower your price.**"} At **${opt:.2f}**, you achieve the optimal balance between revenue and profit, given an elasticity of {elasticity.get('elasticity', 0):.2f}.

---
*Generated by PriceIQ Agent | Demand Simulation Model | Seed: reproducible*
"""
    return {"report": report}


def execute_tool(tool_name: str, params: dict, seed: int = 42) -> ToolCall:
    if tool_name not in ALLOWED_TOOLS:
        return ToolCall(tool_name=tool_name, input=params, output=None, success=False,
                        error=f"'{tool_name}' not in allowlist")
    start = time.time()
    try:
        if tool_name == "analyze_market":
            out = tool_analyze_market(**params)
        elif tool_name == "simulate_demand":
            out = tool_simulate_demand(**{**params, "seed": seed})
        elif tool_name == "calculate_elasticity":
            out = tool_calculate_elasticity(**params)
        elif tool_name == "optimize_price":
            out = tool_optimize_price(**params)
        elif tool_name == "generate_report":
            out = tool_generate_report(**params)
        else:
            out = {"error": "unknown tool"}
        return ToolCall(tool_name=tool_name, input=params, output=out,
                        duration_ms=int((time.time() - start) * 1000), success=True)
    except Exception as e:
        return ToolCall(tool_name=tool_name, input=params, output=None,
                        duration_ms=int((time.time() - start) * 1000), success=False, error=str(e))
