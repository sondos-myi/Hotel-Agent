import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from src.agent import run_agent
app = FastAPI(title="Hotel AI Concierge")

# Serve static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# In-memory conversation history (single user)
conversation_history = []


class ChatRequest(BaseModel):
    message: str


class ConfirmBookingRequest(BaseModel):
    restaurant_name: str
    time: str
    guests: int


@app.get("/")
def root():
    return FileResponse("static/index.html")


@app.post("/chat")
def chat(request: ChatRequest):
    result = run_agent(request.message, conversation_history)
    return result


@app.post("/confirm-booking")
def confirm_booking(request: ConfirmBookingRequest):
    # In a real system this would call OpenTable/SevenRooms API
    # Here we mock a successful booking confirmation
    return {
        "success": True,
        "message": f"Your table at {request.restaurant_name} has been successfully booked for {request.guests} guest(s) at {request.time}. Enjoy your meal!"
    }


@app.post("/reset")
def reset_conversation():
    conversation_history.clear()
    return {"message": "Conversation reset successfully."}
