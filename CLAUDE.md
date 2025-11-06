# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a WhatsApp bot project integrating **Agency Swarm v1.3** with **Wappa**. The architecture is straightforward: Wappa handles WhatsApp webhook routing, receiving messages and routing them through event handlers that can integrate with Agency Swarm agents for AI-powered responses.

### Core Architecture Pattern

The message flow follows this simple pattern:
```
WhatsApp Message → Wappa Webhook → MasterEventHandler.process_message() → [Agent Processing] → Response → WhatsApp
```

**Key Components**:
- `app/main.py`: Bootstraps the Wappa instance and registers the MasterEventHandler
- `app/master_event.py`: Contains async webhook logic for incoming WhatsApp messages
- `app/services/`: Domain-specific service modules (e.g., google_calendar integration)
- `app/scores/`: Score/analytics modules
- `app/symphony/`: Orchestration modules

## Development Commands

### Environment Setup
```bash
# Install dependencies using uv (Python 3.12)
uv sync

# Install dependencies with frozen lock file (CI/production)
uv sync --frozen
```

### Running the Application
```bash
# Launch local webhook consumer for development
uv run python -m app.main

# Run with uvicorn (if FastAPI routes are added)
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000

# For local WhatsApp testing with OAuth callbacks
ngrok http 8000
```

### Testing
```bash
# Run test suite (when tests are added)
uv run python -m pytest

# Run specific test file
uv run python -m pytest tests/test_master_event.py

# Run with coverage
uv run python -m pytest --cov=app

# Validate dependency metadata
uv run python -m pip check
```

### Dependency Management
```bash
# Add new dependency
uv add <package-name>

# Update dependencies
uv lock

# List outdated packages
uv pip list --outdated
```

## Agency Swarm Integration

This project uses **Agency Swarm v1.3** for AI agent orchestration. Understanding the Agency Swarm architecture is critical.

### Common Imports

```python
# Core classes
from agency_swarm import Agency, Agent, ModelSettings

# Tool creation
from agency_swarm import function_tool, BaseTool

# Shared context
from agency_swarm import MasterContext, RunContextWrapper

# Built-in tools
from agency_swarm.tools import FileSearch, CodeInterpreter

# For Pydantic validation
from pydantic import BaseModel, Field, field_validator, model_validator
```

### Agent Architecture

**Agents** are AI assistants with specific roles, tools, and instructions:
```python
from agency_swarm import Agent, ModelSettings

# Define agent with tools
agent = Agent(
    name="AgentName",
    description="Agent role description",
    instructions="./instructions.md",  # or inline string
    tools=[custom_tool, AnotherTool],  # Mix of @function_tool and BaseTool
    model_settings=ModelSettings(temperature=0.3),
)
```

### Custom Tools (Two Patterns)

#### Pattern 1: @function_tool Decorator (Recommended)

The `@function_tool` decorator is the preferred way to create tools - it's simpler and more Pythonic:

```python
from agency_swarm import function_tool
from pydantic import BaseModel, Field

class ToolArgs(BaseModel):
    """Arguments for the tool."""
    field_name: str = Field(..., description="Field description for the agent")
    count: int = Field(..., ge=0, le=100, description="Count must be 0-100")

@function_tool
def my_custom_tool(args: ToolArgs) -> str:
    """Tool description used by agent to decide when to use it.

    :param args: Tool arguments
    :returns: Result description
    """
    # Implementation
    return f"Processed {args.field_name} with count {args.count}"
```

#### Pattern 2: BaseTool Class (Legacy)

For complex tools with class-based logic:

```python
from agency_swarm import BaseTool
from pydantic import Field

class CustomTool(BaseTool):
    """Tool description used by agent to decide when to use it."""

    field_name: str = Field(..., description="Field description for the agent")

    class ToolConfig:
        strict: bool = True  # Enable strict mode validation

    def run(self) -> str:
        """Execute tool logic. Docstring not used by agent."""
        return "Result string"
```

**Tool Integration**:
- Add tools via `tools=[custom_tool, AnotherTool]` during Agent initialization
- Or use `tools_folder="./tools"` for auto-discovery (class name must match filename)
- Or use `agent.add_tool(CustomTool)` to add tools after initialization

### Agency Structure

**Agency** coordinates multiple agents using v1.x positional argument pattern:

```python
from agency_swarm import Agency

# Entry point agent as first positional argument
agency = Agency(
    ceo_agent,  # First agent is the entry point
    communication_flows=[
        ceo_agent > developer_agent,  # CEO can delegate to developer
        ceo_agent > analyst_agent,    # CEO can delegate to analyst
    ],
    shared_instructions="Be helpful and concise in your responses.",
)
```

### Shared Context Between Agents

Agents can share data using `MasterContext`:

```python
from agency_swarm import function_tool, MasterContext, RunContextWrapper

@function_tool
async def store_data(ctx: RunContextWrapper[MasterContext], key: str, value: str) -> str:
    """Store data in shared agency context."""
    ctx.context.set(key, value)
    return f"Stored {key}"

@function_tool
async def get_data(ctx: RunContextWrapper[MasterContext], key: str) -> str:
    """Retrieve data from shared agency context."""
    value = ctx.context.get(key)
    return value if value else "No data found"

# Agents using these tools can share data across conversations
data_agent = Agent(
    name="DataAgent",
    instructions="Store and retrieve data.",
    tools=[store_data, get_data],
)
```

### Thread Persistence

Save and restore conversation state across sessions:

```python
def save_threads(messages: list[dict[str, Any]]) -> None:
    """Save all messages to persistent storage.

    Args:
        messages: Flat list of all messages with agent/callerAgent metadata
    """
    # Save to database/file
    with open("thread_data.json", "w") as f:
        json.dump(messages, f)

def load_threads(chat_id: str) -> list[dict[str, Any]]:
    """Load messages for a specific chat session.

    Args:
        chat_id: Session identifier

    Returns:
        List of messages or empty list if none exist
    """
    if not os.path.exists("thread_data.json"):
        return []

    with open("thread_data.json") as f:
        return json.load(f)

# Configure agency with persistence
chat_id = "user_123"
agency = Agency(
    assistant_agent,
    load_threads_callback=lambda: load_threads(chat_id),
    save_threads_callback=lambda messages: save_threads(messages),
)
```

### Built-in Tools

Agency Swarm provides built-in tools:
- `FileSearch`: Search agent's knowledge base (requires vector store)
- `CodeInterpreter`: Execute code in remote environment for data analysis

### Getting Responses from Agency

Agency Swarm v1.x uses async/await pattern for getting responses:

```python
import asyncio

# Async function to interact with agency
async def chat_with_agency():
    response = await agency.get_response(
        message="Your message here",
        # Optional: specify recipient agent if not using entry point
    )

    # Access the final output
    print(response.final_output)

# Run the async function
if __name__ == "__main__":
    asyncio.run(chat_with_agency())
```

**Important Notes**:
- Always use `await agency.get_response()` - this is async
- Run with `asyncio.run()` in main entry point
- On Windows, may need: `asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())`
- Each call maintains conversation context through thread persistence

## Wappa Integration

Wappa is a lightweight WhatsApp webhook framework. Key concepts:

### Event Handlers

Extend `WappaEventHandler` to process incoming messages:
```python
from wappa import WappaEventHandler
from wappa.webhooks import IncomingMessageWebhook

class MasterEventHandler(WappaEventHandler):
    async def process_message(self, webhook: IncomingMessageWebhook):
        # Access message data
        message_id = webhook.message.message_id
        user_id = webhook.user.user_id
        message_text = webhook.message.text

        # Send responses using self.messenger
        await self.messenger.mark_as_read(message_id, user_id)
        await self.messenger.send_text("Response", user_id)
```

### Integration Points

To integrate Agency Swarm agents with Wappa:

```python
from wappa import WappaEventHandler
from wappa.webhooks import IncomingMessageWebhook
from agency_swarm import Agency, Agent

class MasterEventHandler(WappaEventHandler):
    def __init__(self):
        super().__init__()
        # Initialize agency with persistence for this user's chat
        self.agency = None  # Initialize per-user in process_message

    async def process_message(self, webhook: IncomingMessageWebhook):
        user_id = webhook.user.user_id
        message_text = webhook.message.text

        # Mark message as read
        await self.messenger.mark_as_read(
            webhook.message.message_id,
            user_id
        )

        # Initialize or get user's agency with persistence
        if not self.agency:
            self.agency = self._create_agency_for_user(user_id)

        # Get response from Agency Swarm (async)
        response = await self.agency.get_response(message=message_text)

        # Send response back via WhatsApp
        await self.messenger.send_text(
            response.final_output,
            user_id
        )

    def _create_agency_for_user(self, user_id: str) -> Agency:
        """Create agency with user-specific persistence."""
        agent = Agent(
            name="AssistantAgent",
            instructions="You are a helpful WhatsApp assistant.",
            tools=[],
        )

        return Agency(
            agent,
            load_threads_callback=lambda: self._load_threads(user_id),
            save_threads_callback=lambda msgs: self._save_threads(user_id, msgs),
        )

    def _load_threads(self, user_id: str) -> list:
        """Load conversation history for user."""
        # Implement loading from database/file
        return []

    def _save_threads(self, user_id: str, messages: list) -> None:
        """Save conversation history for user."""
        # Implement saving to database/file
        pass
```

**Key Integration Points**:
1. Both Wappa and Agency Swarm use `async`/`await` - they work seamlessly together
2. Use `await agency.get_response()` inside `process_message()`
3. Implement per-user thread persistence for conversation continuity
4. Initialize agency instances per user for isolated conversations
5. Handle errors gracefully and send error messages via `self.messenger`

## Code Style and Conventions

- **PEP 8**: Four-space indentation, `snake_case` for functions/modules, `PascalCase` for classes
- **Type Hints**: Use explicit type hints on public functions and dataclasses
- **Async Methods**: Annotate with `async def` for coroutine handlers
- **Event Handlers**: Name with `*EventHandler` suffix
- **External Integrations**: Keep in `app/services/` with small facades for testing

## Project Structure Guidelines

- **Module Organization**: Import domain modules through `app/__init__.py`
- **Planning Artifacts**: Store in `.docs/plans/` and update alongside code
- **Service Modules**: Keep `app/services/`, `app/scores/`, `app/symphony/` focused on single responsibilities
- **Dependencies**: Modify via `uv add/remove`, regenerate lock with `uv lock` (never edit manually)

## Testing Guidelines

- **Test Location**: Mirror `app/` structure in `tests/` (e.g., `tests/test_master_event.py`)
- **Async Testing**: Use `pytest.mark.asyncio` for coroutine handlers
- **Mocking**: Inject stub messengers to avoid network calls during tests
- **Coverage Target**: Cover every webhook branch; document gaps in PRs if unavoidable

## Environment Variables

Store sensitive configuration in `.env` (never commit):
```bash
WAPPA_API_KEY=your_api_key
# Google Calendar OAuth (if using)
GOOGLE_OAUTH_CLIENT_ID=your_client_id
GOOGLE_OAUTH_CLIENT_SECRET=your_client_secret
```

## Special Considerations

### Google Calendar Integration

The project includes plans for Google Calendar integration (see `.docs/plans/google-calendar/`). Key aspects:
- **OAuth Flow**: Stores user tokens in `users/google_calendar/{user_wa_id}/token.json`
- **Service Pattern**: Follows authenticator → api_client → orchestrator pattern
- **WhatsApp Integration**: Send OAuth URLs via WhatsApp for user authentication
- **FastAPI Routes**: Uses `/google-calendar` prefix for REST endpoints

### Working with Agency Swarm Agents

When adding new agents:
1. Create agent using `Agent` class with clear instructions
2. Define tools using `@function_tool` decorator (preferred) or `BaseTool` classes
3. Configure `ModelSettings` for temperature and other model parameters
4. Set up communication flows using `>` operator (e.g., `ceo > developer`)
5. Integrate with Wappa by calling `await agency.get_response()` in event handler
6. Implement per-user thread persistence for conversation continuity
7. Use `MasterContext` for data sharing between agents if needed

**Example: Multi-Agent Setup with Tools**
```python
from agency_swarm import Agent, Agency, function_tool, ModelSettings
from pydantic import BaseModel, Field

# Define tool
class SearchArgs(BaseModel):
    query: str = Field(..., description="Search query")

@function_tool
async def search_tool(args: SearchArgs) -> str:
    """Search for information."""
    # Implement search logic
    return f"Search results for: {args.query}"

# Create agents
researcher = Agent(
    name="Researcher",
    instructions="You research topics and gather information.",
    tools=[search_tool],
    model_settings=ModelSettings(temperature=0.2),
)

writer = Agent(
    name="Writer",
    instructions="You write clear, concise content based on research.",
    tools=[],
    model_settings=ModelSettings(temperature=0.7),
)

# Create agency with communication flow
agency = Agency(
    researcher,  # Entry point
    communication_flows=[
        researcher > writer,  # Researcher can delegate to writer
    ],
    shared_instructions="Produce high-quality content.",
)

# Use in Wappa handler
async def process_message(self, webhook):
    response = await agency.get_response(message=webhook.message.text)
    await self.messenger.send_text(response.final_output, webhook.user.user_id)
```

### Extending MasterEventHandler

To add new message processing logic:
1. Extend `process_message()` in `app/master_event.py`
2. Parse message intent/commands
3. Route to appropriate service or agent
4. Handle async responses properly
5. Use `self.messenger` for all WhatsApp interactions
