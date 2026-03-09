import time
import random
from datetime import datetime
from models.state import (
    AgentState, AgentMessage, StateTransition,
    RunConfig, RunResult, RunMetrics
)
from models.database import save_run
from tools.tool_executor import execute_tool


class PricingAgent:
    def __init__(self, config: RunConfig):
        self.config = config
        self.state = AgentState.IDLE
        self.result = RunResult(
            run_id=config.run_id,
            product_name=config.product_name,
            seed=config.seed,
        )
        self.curve_data = []
        random.seed(config.seed)

    def _transition(self, event: str, new_state: AgentState) -> StateTransition:
        t = StateTransition(from_state=self.state, event=event, to_state=new_state)
        self.state = new_state
        self.result.transitions.append(t)
        return t

    def _msg(self, role: str, content: str) -> AgentMessage:
        msg = AgentMessage(role=role, content=content, state=self.state)
        self.result.messages.append(msg)
        return msg

    def _tool(self, tool_name: str, params: dict):
        tc = execute_tool(tool_name, params, self.config.seed)
        self.result.tool_calls.append(tc)
        self.result.metrics.total_tool_calls += 1
        return tc

    def run(self, on_update=None):
        """Run the agent synchronously, calling on_update(result) after each step."""
        start = time.time()

        def update():
            if on_update:
                on_update(self.result)

        # IDLE → ANALYZING
        self._transition("start", AgentState.ANALYZING)
        self._msg("system", f"🚀 Starting pricing analysis for: **{self.config.product_name}**")
        update()
        time.sleep(0.3)

        self._msg("agent", f"Analyzing market — current ${self.config.current_price:.2f}, competitor ${self.config.competitor_price:.2f}, cost ${self.config.base_cost:.2f}...")
        tc = self._tool("analyze_market", {
            "product_name": self.config.product_name,
            "current_price": self.config.current_price,
            "competitor_price": self.config.competitor_price,
            "base_cost": self.config.base_cost,
        })
        market_data = tc.output or {}
        self._msg("agent", f"Market position: **{market_data.get('market_position','competitive').upper()}** | Margin: {market_data.get('current_margin_percent',0):.1f}% | Gap vs competitor: {market_data.get('price_gap_percent',0):+.1f}%")
        update()
        time.sleep(0.3)

        # ANALYZING → SIMULATING
        self._transition("simulate", AgentState.SIMULATING)
        self._msg("agent", "Running demand simulation across 30 price points using price elasticity model...")
        update()

        min_price = max(self.config.base_cost * 1.05, self.config.current_price * 0.4)
        max_price = self.config.current_price * 2.0
        prices = [min_price + i * (max_price - min_price) / 29 for i in range(30)]
        demands = []

        for price in prices:
            tc = self._tool("simulate_demand", {
                "price": round(price, 2),
                "base_price": self.config.current_price,
                "base_demand": 1000.0,
                "elasticity": -1.5,
            })
            if tc.success and tc.output:
                self.curve_data.append(tc.output)
                demands.append(tc.output["demand_units"])

        self.result.metrics.price_points_tested = len(self.curve_data)
        self.result.curve_data = self.curve_data
        self._msg("agent", f"Simulation complete — {len(self.curve_data)} price points tested. Calculating elasticity...")
        update()
        time.sleep(0.2)

        # Elasticity
        tc = self._tool("calculate_elasticity", {
            "prices": [p["price"] for p in self.curve_data],
            "demands": demands,
        })
        elasticity_data = tc.output or {}
        self.result.metrics.elasticity = elasticity_data.get("elasticity", -1.5)
        self._msg("agent", f"Elasticity = **{elasticity_data.get('elasticity',-1.5):.3f}** — {elasticity_data.get('interpretation','')}")
        update()
        time.sleep(0.2)

        # SIMULATING → OPTIMIZING
        self._transition("optimize", AgentState.OPTIMIZING)
        self._msg("agent", "Running price optimization — finding the point that maximizes revenue AND profit simultaneously...")
        update()
        time.sleep(0.3)

        tc = self._tool("optimize_price", {
            "curve_data": self.curve_data,
            "base_cost": self.config.base_cost,
        })
        optimization = tc.output or {}
        self.result.optimization = optimization
        self.result.metrics.optimal_price = optimization.get("optimal_price", 0)
        self.result.metrics.max_revenue = optimization.get("max_revenue", 0)
        self.result.metrics.margin_percent = optimization.get("margin_percent", 0)

        self._msg("agent", f"✅ Optimal price found: **${optimization.get('optimal_price',0):.2f}** — Revenue: ${optimization.get('expected_revenue',0):,.0f} | Profit: ${optimization.get('expected_profit',0):,.0f} | Margin: {optimization.get('margin_percent',0):.1f}%")
        update()
        time.sleep(0.3)

        # OPTIMIZING → REPORTING
        self._transition("report", AgentState.REPORTING)
        self._msg("agent", "Compiling final pricing recommendation report...")
        update()

        tc = self._tool("generate_report", {
            "product_name": self.config.product_name,
            "market": market_data,
            "optimization": optimization,
            "elasticity": elasticity_data,
            "current_price": self.config.current_price,
        })
        if tc.success and tc.output:
            self.result.report = tc.output.get("report", "")

        # REPORTING → DONE
        self._transition("complete", AgentState.DONE)
        duration = time.time() - start
        self.result.metrics.duration_seconds = round(duration, 2)
        self.result.metrics.success = True
        self.result.final_state = AgentState.DONE
        self.result.completed_at = datetime.utcnow().isoformat()

        self._msg("system", f"✓ Analysis complete in {duration:.1f}s — optimal price: **${self.result.metrics.optimal_price:.2f}**")
        update()
        save_run(self.result)
        return self.result
