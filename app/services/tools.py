"""
Built-in tools that workflow steps can call.
Each tool receives the LLM output from its step and returns a structured result.
In production, these would integrate with real systems (email, ERP, CRM, etc.)
"""
import json
import logging

logger = logging.getLogger(__name__)

TOOLS: dict[str, callable] = {}


def tool(name: str):
    def decorator(fn):
        TOOLS[name] = fn
        return fn
    return decorator


@tool("summarize")
async def summarize_tool(llm_output: str, context: dict) -> str:
    """Returns the LLM summary as-is."""
    return llm_output


@tool("classify")
async def classify_tool(llm_output: str, context: dict) -> str:
    """Parses the LLM classification label from output."""
    return llm_output.strip().upper()


@tool("extract")
async def extract_tool(llm_output: str, context: dict) -> str:
    """
    Attempts to parse JSON from LLM output.
    Falls back to raw text if not valid JSON.
    """
    try:
        parsed = json.loads(llm_output)
        return json.dumps(parsed, ensure_ascii=False, indent=2)
    except json.JSONDecodeError:
        return llm_output


@tool("notify")
async def notify_tool(llm_output: str, context: dict) -> str:
    """
    Simulates sending a notification.
    In production: integrate with SMTP, Slack, Teams, or webhook.
    """
    recipient = context.get("recipient", "team@company.com")
    subject = context.get("subject", "Workflow Notification")
    logger.info("[NOTIFY] To: %s | Subject: %s | Body: %s", recipient, subject, llm_output[:100])
    return f"Notification sent to {recipient}: {subject}"


@tool("route")
async def route_tool(llm_output: str, context: dict) -> str:
    """
    Simulates routing/assignment logic based on LLM classification.
    In production: create ticket in ERP/CRM, assign to user, etc.
    """
    category = llm_output.strip().upper()
    routing_map = {
        "URGENT": "escalation-team@company.com",
        "BILLING": "finance@company.com",
        "TECHNICAL": "support@company.com",
        "GENERAL": "helpdesk@company.com",
    }
    assigned_to = routing_map.get(category, "helpdesk@company.com")
    logger.info("[ROUTE] Category=%s → Assigned to: %s", category, assigned_to)
    return f"Routed to {assigned_to} (category: {category})"


async def execute_tool(tool_name: str, llm_output: str, context: dict) -> str:
    fn = TOOLS.get(tool_name)
    if not fn:
        return f"[Unknown tool: {tool_name}] Output: {llm_output}"
    return await fn(llm_output, context)
