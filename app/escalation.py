# Human escalation tool: lets the agent hand a conversation over to a human.
# create_ticket is a stub. Replace its body with a call to your helpdesk
# (REST endpoint, MCP server, etc.). The tool signature stays the same.

import uuid

from langchain_core.tools import tool


@tool
def create_ticket(question: str, reason: str) -> str:
    """Escalate to a human support agent by opening a ticket.

    Use this tool when:
    - the documentation does not contain a reliable answer,
    - the user explicitly asks to talk to a human,
    - the request needs an action you cannot perform (billing, account changes).

    Args:
        question: the user's question, as they asked it.
        reason: why you are escalating, in one short sentence.
    """
    ticket_id = f"TICKET-{uuid.uuid4().hex[:8].upper()}"
    print(f"[ESCALATION] {ticket_id} | reason: {reason} | question: {question}")
    return (
        f"Ticket {ticket_id} created. Tell the user a human agent "
        "will get back to them, and give them the ticket number."
    )
