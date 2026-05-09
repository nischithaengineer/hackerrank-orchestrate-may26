from typing import TypedDict, List

class AgentState(TypedDict):
    text: str
    request_type: str
    product_area: str
    risk_level: str
    retrieved_docs: List[str]
    scores: List[float]
    decision: str
    response: str
    justification: str