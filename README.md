# Hotel AI Concierge Agent

A simple AI concierge agent for The Grand Hotel, built as a technical demo. Guests can ask questions about the hotel, check restaurant availability, and escalate to human staff when needed.

## Project Structure
```
hotel-agent/
├── main.py                  # FastAPI app and endpoints
├── src/
│   ├── agent.py             # Agent logic, reasoning loop, guardrails
│   ├── guest_profile.py     # Hardcoded guest profile
│   ├── hotel_knowledge.py   # Hotel knowledge base (text)
│   ├── knowledge_base.py    # Keyword search over hotel knowledge
│   └── tools.py             # Restaurant availability tool (mocked)
├── static/
│   └── index.html           # Chat UI with guest profile card
├── .env.example
├── requirements.txt
└── README.md
```

## Setup
```bash
pip install -r requirements.txt
```

Create a `.env` file based on `.env.example` and add your Anthropic API key:
```
ANTHROPIC_API_KEY=your_key_here
```

Run the server:
```bash
uvicorn main:app
```

Open `http://localhost:8000` in your browser.

## Architecture

Every guest message goes through the following pipeline:

1. **Input guardrails** — blocks prompt injection and malicious input before anything else
2. **Context retrieval** — fetches relevant hotel info from the knowledge base using keyword search
3. **Reasoning loop** — Claude decides what to do, calls tools if needed, evaluates the result, and loops until the task is complete or a max iteration limit is hit
4. **Tool call** — `check_restaurant_availability()` filters restaurants by cuisine, time, and dietary requirements
5. **Escalation** — if the guest is frustrated or the agent cannot answer, it transfers to human staff and disables the chat
6. **Output** — response is returned to the guest with an optional booking confirmation card

## Reasoning Approach

The agent follows a perceive-decide-act loop. On each iteration, Claude reads the current context and conversation history, decides whether to call a tool or respond directly, acts, and evaluates the result. The loop is capped at 5 iterations to prevent runaway API calls.

Slot filling is enforced before any tool call — the agent collects cuisine preference, dining time, and party size from the guest before querying availability. This avoids premature or incorrect tool calls based on vague input.

The agent is grounded in retrieved context only. It is explicitly instructed not to answer from its own knowledge if the information is not present in the hotel knowledge base, reducing hallucination risk.

## Design Decisions

**Claude Sonnet over a smaller model** — restaurant recommendations require the agent to reason about dietary restrictions, cross-reference guest allergies, and handle multi-turn slot filling correctly. A smaller model was more likely to miss constraints or hallucinate unavailable options.

**Keyword search over ChromaDB** — ChromaDB does not support Python 3.14 at the time of writing. For a demo with a small, static knowledge base, keyword search is sufficient and removes an unnecessary dependency. In production, vector search would be the right choice for semantic retrieval at scale.

**Slot filling before tool call** — calling the tool with incomplete input (e.g. no time specified) returns too many results and forces the agent to guess. Collecting the minimum required information first produces a more accurate and useful response.

**Escalation disables the chat** — once a guest is transferred to human staff, continuing to allow bot responses would be confusing and counterproductive. Disabling the input makes the handoff clear and final.

**Least privilege on guest data** — the agent only has access to information it needs to complete its tasks. Billing history, payment details, and other guests' data are never exposed to the agent.

**Mocked tools and hardcoded profile** — Opera Cloud PMS, Micros POS, OpenTable, and SevenRooms are all enterprise systems with no public sandbox access. Mocking them allows the agent architecture and reasoning to be demonstrated without requiring real integrations.

## What Would Be Added in Production

- Real integrations with Opera Cloud PMS, Micros POS, OpenTable, and SevenRooms
- Vector-based RAG with ChromaDB or a similar store for semantic knowledge retrieval
- Sentiment analysis layer with automatic tone adjustment and dynamic escalation threshold
- Multi-session support with persistent conversation history per guest
- Rate limiting and API cost controls
- Authentication and proper guest identity verification
- Output guardrails to prevent data leaks across guest sessions