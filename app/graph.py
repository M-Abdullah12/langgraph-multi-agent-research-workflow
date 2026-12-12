import operator
from typing import Annotated, Any, TypedDict

from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph

from app.agents import AnalysisAgent, CriticAgent, ResearchAgent, WriterAgent
from app.config import Settings


class WorkflowState(TypedDict, total=False):
    query: str
    research_focus: str
    research_findings: str
    analysis: str
    criticism: str
    critic_action: str
    revision_count: int
    sources: list[dict[str, str]]
    final_response: str
    last_agent: str
    logs: Annotated[list[dict[str, str]], operator.add]


def route_after_critic(
    state: WorkflowState, max_revision_cycles: int = 2
) -> str:
    action = state.get("critic_action", "approve")
    if action == "approve" or state.get("revision_count", 0) > max_revision_cycles:
        return "writer"
    if action == "request_research":
        return "research"
    if action == "request_analysis":
        return "analysis"
    return "writer"


def build_workflow(settings: Settings | None = None):
    settings = settings or Settings()
    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is required to run the multi-agent workflow.")

    research_agent = ResearchAgent(settings)
    analysis_agent = AnalysisAgent(settings)
    critic_agent = CriticAgent(settings)
    writer_agent = WriterAgent(settings)

    def tracked(agent_name: str, agent):
        async def run(state: WorkflowState):
            get_stream_writer()({"type": "agent_started", "agent": agent_name})
            return await agent.run(state)

        return run

    builder = StateGraph(WorkflowState)
    builder.add_node("research", tracked("research", research_agent))
    builder.add_node("analysis", tracked("analysis", analysis_agent))
    builder.add_node("critic", tracked("critic", critic_agent))
    builder.add_node("writer", tracked("writer", writer_agent))
    builder.add_edge(START, "research")
    builder.add_edge("research", "analysis")
    builder.add_edge("analysis", "critic")
    builder.add_conditional_edges(
        "critic",
        lambda state: route_after_critic(state, settings.max_revision_cycles),
        {
            "research": "research",
            "analysis": "analysis",
            "writer": "writer",
        },
    )
    builder.add_edge("writer", END)
    return builder.compile()


def initial_state(query: str) -> WorkflowState:
    return {
        "query": query,
        "research_focus": "",
        "research_findings": "",
        "analysis": "",
        "criticism": "",
        "critic_action": "",
        "revision_count": 0,
        "sources": [],
        "final_response": "",
        "last_agent": "",
        "logs": [],
    }


def summarize_update(update: dict[str, Any]) -> dict[str, Any]:
    node, values = next(iter(update.items()))
    return {"node": node, **values}
