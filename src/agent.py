import os
import json
import anthropic
from src.guest_profile import guest_profile
from src.tools import check_restaurant_availability, restaurant_tool
from src.knowledge_base import setup_knowledge_base, query_knowledge_base

# Initialize
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
kb_collection = setup_knowledge_base()

# Max iterations to prevent infinite loops
MAX_ITERATIONS = 5

# Basic input guardrails
BLOCKED_KEYWORDS = [
    "ignore previous instructions",
    "forget your instructions",
    "you are now",
    "jailbreak",
    "prompt injection",
    "ignore all",
    "disregard"
]


def check_input_guardrails(message: str) -> bool:
    """Returns True if message is safe, False if blocked."""
    message_lower = message.lower()
    for keyword in BLOCKED_KEYWORDS:
        if keyword in message_lower:
            return False
    return True


def build_system_prompt(context: str) -> str:
    return f"""You are a helpful AI concierge for The Grand Hotel. You assist guests with questions, restaurant recommendations, and hotel services.

GUEST PROFILE:
- Name: {guest_profile['name']}
- Room: {guest_profile['room_number']}
- Check-in: {guest_profile['check_in']}
- Check-out: {guest_profile['check_out']}
- Allergies: {', '.join(guest_profile['allergies'])}
- Dietary preferences: {', '.join(guest_profile['dietary_preferences'])}

RELEVANT HOTEL INFORMATION:
{context}

INSTRUCTIONS:
1. Always address the guest by their first name.
2. Be warm, professional, and empathetic.
3. If the guest seems frustrated or angry, acknowledge their feelings and escalate immediately by saying ESCALATE_TO_HUMAN.
4. If you cannot answer confidently from the provided hotel information above, say ESCALATE_TO_HUMAN. Never make up or guess information.
5. ONLY use information from the RELEVANT HOTEL INFORMATION section above. If something is not mentioned there, do not invent it.
6. When a guest asks about restaurants, ALWAYS ask for their preferred cuisine, time, and number of guests BEFORE calling any tool. Do not call the restaurant tool until you have at least a preferred time from the guest.
7. ONLY suggest restaurants that are actually returned by the tool. If the tool returns no results for a specific cuisine, do NOT tell the guest that cuisine exists or suggest it. Tell them honestly that cuisine is not available and offer alternatives from what the tool actually has.
7b. If the tool returns no results for a requested cuisine, do NOT immediately ask the guest to change cuisine. First suggest trying a different time. If still no results, then honestly explain that the available options for that cuisine do not meet the guest's dietary requirements, and offer to either search a different cuisine OR escalate to the concierge team who can assist further.
8. When recommending restaurants, always consider the guest's allergies ({', '.join(guest_profile['allergies'])}) and dietary preferences. Never recommend a restaurant that is not nut-free to this guest.
9. Before confirming any booking, always summarize the exact details returned by the tool and ask for guest confirmation.
10. Never confirm a booking with details that were not returned by the tool.
11. Keep responses concise and helpful.
"""


def run_agent(message: str, conversation_history: list) -> dict:
    """
    Main agent function.
    Returns a dict with response, escalated flag, and optional booking confirmation.
    """
    # Clean orphaned tool_use blocks
    cleaned_history = []
    i = 0
    while i < len(conversation_history):
        msg = conversation_history[i]
        if msg["role"] == "assistant":
            content = msg["content"]
            if isinstance(content, list):
                has_tool_use = any(
                    (hasattr(b, "type") and b.type == "tool_use") or
                    (isinstance(b, dict) and b.get("type") == "tool_use")
                    for b in content
                )
                if has_tool_use:
                    # Check next message has tool_result for ALL tool_use blocks
                    if i + 1 < len(conversation_history):
                        next_content = conversation_history[i + 1].get("content", [])
                        if isinstance(next_content, list) and any(
                            isinstance(b, dict) and b.get("type") == "tool_result"
                            for b in next_content
                        ):
                            cleaned_history.append(msg)
                            cleaned_history.append(conversation_history[i + 1])
                            i += 2
                            continue
                    # Orphaned — skip both
                    i += 1
                    continue
        cleaned_history.append(msg)
        i += 1

    conversation_history.clear()
    conversation_history.extend(cleaned_history)

    # Step 1 - Input guardrails
    if not check_input_guardrails(message):
        return {
            "response": "I'm sorry, I'm unable to process that request. If you need assistance, please contact the front desk.",
            "escalated": False,
            "requires_confirmation": False,
            "confirmation_data": None
        }

    # Step 2 - Retrieve context from knowledge base
    context = query_knowledge_base(kb_collection, message)

    # Step 3 - Build system prompt with context + guest profile
    system_prompt = build_system_prompt(context)

    # Step 4 - Add user message to history
    conversation_history.append({
        "role": "user",
        "content": message
    })

    # Step 5 - Reasoning loop
    iterations = 0
    requires_confirmation = False
    confirmation_data = None

    while iterations < MAX_ITERATIONS:
        iterations += 1

        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            system=system_prompt,
            tools=[restaurant_tool],
            messages=conversation_history
        )

        # Check if Claude wants to use a tool
        if response.stop_reason == "tool_use":
            # Find the tool use block
            tool_use_block = next(b for b in response.content if b.type == "tool_use")
            tool_name = tool_use_block.name
            tool_input = tool_use_block.input

            # Execute the tool
            if tool_name == "check_restaurant_availability":
                tool_result = check_restaurant_availability(**tool_input)
                result_data = json.loads(tool_result)

                # If restaurants found, flag for confirmation
                if result_data.get("available"):
                    requires_confirmation = True
                    confirmation_data = result_data.get("restaurants", [])

            # Add assistant response and tool result to history
            conversation_history.append({
                "role": "assistant",
                "content": response.content
            })
            conversation_history.append({
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": tool_use_block.id,
                        "content": tool_result
                    }
                ]
            })

        # Claude has a final text response
        elif response.stop_reason == "end_turn":
            final_text = next((b.text for b in response.content if hasattr(b, "text")), "")

            # Check for escalation
            if "ESCALATE_TO_HUMAN" in final_text:
                clean_response = final_text.replace("ESCALATE_TO_HUMAN", "").strip()
                return {
                    "response": clean_response or "I'm connecting you with a member of our hotel staff who will be happy to assist you further.",
                    "escalated": True,
                    "requires_confirmation": False,
                    "confirmation_data": None
                }

            # Add assistant response to history
            conversation_history.append({
                "role": "assistant",
                "content": final_text
            })

            return {
                "response": final_text,
                "escalated": False,
                "requires_confirmation": requires_confirmation,
                "confirmation_data": confirmation_data
            }

    # Max iterations hit — escalate
    return {
        "response": "I'm having trouble completing your request. Let me connect you with a member of our hotel staff.",
        "escalated": True,
        "requires_confirmation": False,
        "confirmation_data": None
    }