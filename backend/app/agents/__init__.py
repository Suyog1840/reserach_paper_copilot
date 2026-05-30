"""
AI agent modules.

Each agent is a plain async function in Phase 1–7.
In Phase 8, these functions become LangGraph nodes connected
by a SupervisorAgent that routes requests based on intent.

The function signature is designed so the promotion is a refactor, not a rewrite:
    async def run(inputs: AgentInput) -> AgentOutput
"""
