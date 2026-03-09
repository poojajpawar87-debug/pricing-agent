from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime


class AgentState(str, Enum):
    IDLE = "IDLE"
    ANALYZING = "ANALYZING"
    SIMULATING = "SIMULATING"
    OPTIMIZING = "OPTIMIZING"
    REPORTING = "REPORTING"
    DONE = "DONE"
    ERROR = "ERROR"


class ToolCall(BaseModel):
    tool_name: str
    input: dict
    output: Any = None
    duration_ms: Optional[int] = None
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    success: bool = True
    error: Optional[str] = None


class StateTransition(BaseModel):
    from_state: AgentState
    event: str
    to_state: AgentState
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class AgentMessage(BaseModel):
    role: str
    content: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    state: Optional[AgentState] = None


class RunConfig(BaseModel):
    run_id: str
    product_name: str
    base_cost: float
    current_price: float
    competitor_price: float
    seed: int = 42


class RunMetrics(BaseModel):
    total_tool_calls: int = 0
    optimal_price: float = 0.0
    max_revenue: float = 0.0
    price_points_tested: int = 0
    elasticity: float = 0.0
    margin_percent: float = 0.0
    duration_seconds: float = 0.0
    success: bool = False


class RunResult(BaseModel):
    run_id: str
    product_name: str
    seed: int
    report: Optional[str] = None
    messages: list[AgentMessage] = []
    tool_calls: list[ToolCall] = []
    transitions: list[StateTransition] = []
    metrics: RunMetrics = Field(default_factory=RunMetrics)
    curve_data: list[dict] = []
    optimization: Optional[dict] = None
    started_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: Optional[str] = None
    final_state: AgentState = AgentState.IDLE
