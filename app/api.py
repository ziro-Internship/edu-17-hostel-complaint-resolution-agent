"""HTTP API and channel endpoints (Web Chat + WhatsApp webhook) for the agent.

Run: uvicorn app.api:app --reload
"""
from dotenv import load_dotenv
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from app.graph import build_graph, build_hostel_graph

load_dotenv()
app = FastAPI(title="Hostel Complaint Resolution Agent API")
graph = build_graph()
hostel_graph = build_hostel_graph()


class ChatIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=4000)


class ApproveIn(BaseModel):
    thread_id: str = Field(min_length=1, max_length=100)
    approve: bool


class WhatsAppIn(BaseModel):
    from_number: str = Field(min_length=5, max_length=25)
    message: str = Field(min_length=1, max_length=2000)


@app.get("/", response_class=HTMLResponse)
def web_chat_ui():
    """Minimal built-in web chat channel for testing the agent in a browser."""
    return """
    <!doctype html>
    <html lang="en">
    <head>
      <meta charset="utf-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1" />
      <title>Hostel Complaint Agent</title>
      <style>
        body { font-family: system-ui, sans-serif; max-width: 640px; margin: 2rem auto; padding: 0 1rem; background: #f8fafc; color: #0f172a; }
        h1 { font-size: 1.4rem; margin-bottom: 0.25rem; }
        #log { background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 1rem; min-height: 240px; max-height: 420px; overflow-y: auto; margin: 1rem 0; }
        .msg { margin: 0.5rem 0; padding: 0.6rem 0.8rem; border-radius: 8px; }
        .user { background: #e0f2fe; text-align: right; }
        .bot { background: #f1f5f9; }
        form { display: flex; gap: 0.5rem; }
        input { flex: 1; padding: 0.6rem; border: 1px solid #cbd5e1; border-radius: 6px; }
        button { padding: 0.6rem 1rem; background: #0284c7; color: #fff; border: none; border-radius: 6px; cursor: pointer; }
      </style>
    </head>
    <body>
      <h1>Hostel Complaint Resolution Agent</h1>
      <p>Send a hostel complaint (e.g., <em>"No water supply in bathroom since 6 AM."</em>).</p>
      <div id="log"></div>
      <form id="chat-form">
        <input id="phone" value="+919876543210" style="max-width: 150px;" />
        <input id="msg" placeholder="Type your complaint..." required />
        <button type="submit">Send</button>
      </form>
      <script>
        const log = document.getElementById('log');
        const form = document.getElementById('chat-form');
        function add(text, cls) {
          const d = document.createElement('div');
          d.className = 'msg ' + cls;
          d.textContent = text;
          log.appendChild(d);
          log.scrollTop = log.scrollHeight;
        }
        form.addEventListener('submit', async (e) => {
          e.preventDefault();
          const from_number = document.getElementById('phone').value.trim();
          const message = document.getElementById('msg').value.trim();
          if (!message) return;
          add(message, 'user');
          document.getElementById('msg').value = '';
          const res = await fetch('/whatsapp', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ from_number, message })
          });
          const data = await res.json();
          add(data.reply || 'No reply received.', 'bot');
        });
      </script>
    </body>
    </html>
    """


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/chat")
def chat(body: ChatIn):
    out = graph.invoke(
        {"messages": [HumanMessage(content=body.message)]},
        {"configurable": {"thread_id": body.thread_id}},
    )
    return {
        "reply": out["messages"][-1].content,
        "pending_action": out.get("pending_action"),
    }


@app.post("/approve")
def approve(body: ApproveIn):
    config = {"configurable": {"thread_id": body.thread_id}}
    if not body.approve:
        graph.update_state(config, {"pending_action": None})
        return {"reply": "Okay, I won't do that.", "pending_action": None}
    # Run the waiting tool call, then let the agent answer.
    graph.update_state(config, {"approved": True}, as_node="agent")
    out = graph.invoke(None, config)
    return {
        "reply": out["messages"][-1].content,
        "pending_action": out.get("pending_action"),
    }


@app.post("/whatsapp")
def whatsapp_json(body: WhatsAppIn):
    """JSON channel endpoint for WhatsApp / web chat testing."""
    config = {"configurable": {"thread_id": body.from_number}}
    initial_state = {
        "messages": [HumanMessage(content=body.message)],
        "whatsapp_number": body.from_number,
        "raw_message": body.message,
        "student_id": None,
        "hostel_block": None,
        "room_number": None,
        "category": None,
        "priority": None,
        "requires_human_approval": False,
        "policy_context": None,
        "ticket_id": None,
        "assigned_staff_id": None,
        "status": "open",
        "sla_due_at": None,
        "sla_breached": False,
        "pending_action": None,
        "approved": None,
        "final_reply": None,
    }
    out = hostel_graph.invoke(initial_state, config=config)
    reply = out.get("final_reply") or out.get("pending_action") or "Complaint received."
    return {
        "channel": "whatsapp",
        "from_number": body.from_number,
        "status": out.get("status"),
        "ticket_id": out.get("ticket_id"),
        "requires_human_approval": out.get("requires_human_approval", False),
        "reply": reply,
    }


@app.post("/whatsapp/webhook")
def whatsapp_twilio_webhook(From: str = Form(...), Body: str = Form(...)):
    """Form-encoded webhook compatible with Twilio WhatsApp Sandbox."""
    sender = From.replace("whatsapp:", "").strip()
    return whatsapp_json(WhatsAppIn(from_number=sender, message=Body))