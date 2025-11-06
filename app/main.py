from wappa import Wappa
from app.master_event import MasterEventHandler
from app.routes import create_calendar_router

# Initialize Wappa application
app = Wappa()

# Create event handler instance (needed for router integration)
event_handler = MasterEventHandler()

# Create and add Google Calendar OAuth router
calendar_router = create_calendar_router(event_handler)
app.add_router(
    calendar_router,
    prefix="/google-calendar",
    tags=["Google Calendar OAuth"]
)

# Set event handler for WhatsApp webhook processing
app.set_event_handler(event_handler)

if __name__ == "__main__":
    app.run()