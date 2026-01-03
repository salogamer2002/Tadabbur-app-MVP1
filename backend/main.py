import json

def make_ws_payload(message_type: str, content: str):
    """
    Wraps any server message in JSON safely.
    message_type: 'echo', 'summary', 'error', etc.
    content: the string message
    """
    return json.dumps({
        "type": message_type,
        "content": content
    })


import tiktoken


try:
    enc = tiktoken.encoding_for_model("gpt-4o-mini")
except Exception:
    enc = tiktoken.get_encoding("cl100k_base")

session_summaries = {}  # stores list of summaries per session

import os
import json
from pydoc import text
import re
from dotenv import load_dotenv
from pathlib import Path
load_dotenv()

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel
from typing import List, Optional
from tools.audio_playback import (
    play_quran_audio,
    parse_quran_audio_request,
    get_available_reciters,
    InvalidSurahError,
    InvalidAyahError,
    QuranAPIError
)
from tools.verse_reader import (
    fetch_quran_verse,
    parse_verse_request,
    get_verse_range,
    InvalidSurahError,
    InvalidAyahError,
    QuranVerseAPIError
)
from agents import Runner
from agents import Agent, InputGuardrailTripwireTriggered, OutputGuardrailTripwireTriggered, SQLiteSession
import agent as agent_module
import story_agent as story_module
import sqlite3
import logging
import secrets
from agents import ItemHelpers
from api import (
    auth_router,
    notif_router,
    bookmark_router,
    profile_router,
    feedback_router,
    
)
from reflection_api import reflection_router
from reset_password_api import password_reset_router
from quran_api import quran_router , parah_router, story_router
from reset_password_api import password_reset_router
from reflection_api import reflection_router
from database import init_db_pool, close_db_pool, create_tables
from fastapi.security import HTTPBearer
# =========== Title Agent ============
from title_agent import title_agent

import pprint
pp = pprint.PrettyPrinter(indent=2)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
TESTING_MODE = False





# ------------------- APP CONFIG -------------------

app = FastAPI(title="Tadabbur Agent API",
              description= "Backend API for Quranic Tadabbur Agent Application",
              version="1.0.0")

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title="Tadabbur Agent API",
        version="1.0.0",
        description="Backend API for Quranic Tadabbur Agent Application",
        routes=app.routes,
    )
    openapi_schema["components"]["securitySchemes"] = {
        "bearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }
    }
    openapi_schema["security"] = [{"bearerAuth": []}]
    app.openapi_schema = openapi_schema
    return app.openapi_schema
app.openapi = custom_openapi


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

<<<<<<< HEAD
API_KEY = os.getenv("CHAT_API_KEY")
# -------------------- TOKEN UTILS --------------------
import tiktoken

# Choose a tokenizer that always works (gpt-4o-mini or cl100k_base)
try:
    enc = tiktoken.encoding_for_model("gpt-4o-mini")
except Exception:
    enc = tiktoken.get_encoding("cl100k_base")

def approx_token_count(text):
    if text is None:
        return 0
    if not isinstance(text, str):
        try:
            text = str(text)
        except:
            return 0
    try:
        return len(enc.encode(text))
    except:
        return len(text.split())



# ================== MODEL CONTEXT LIMITS ====================
# Full context = 256k → Safe limit = 75% → 192k for summarization
MODEL_CONTEXT_LIMITS = {
    "kimi-k2-instruct-0905": 256000,   # 256k tokens
    "gpt-oss-20b": 200000,
    "deepseek-v3p1-terminus": 80000,
}

# ------------------- SESSION CODE -------------------

=======
>>>>>>> 310f9a88994a3f7b268a1fda3fb46fdbefd95add

@app.on_event("startup")
async def startup_event():
    """Initialize database pool on startup"""
    await init_db_pool()

@app.on_event("shutdown")
async def shutdown_event():
    """Close database pool on shutdown"""
    await close_db_pool()


# ================= Routes =================
app.include_router(auth_router)
app.include_router(password_reset_router)
app.include_router(notif_router)
app.include_router(bookmark_router)
app.include_router(profile_router)
app.include_router(feedback_router)
app.include_router(quran_router)
app.include_router(parah_router)
app.include_router(story_router)
app.include_router(reflection_router)



API_KEY = os.getenv("CHAT_API_KEY")


# ------------------- SESSION CODE -------------------

DB_PATH = "message_data.db"

def init_db():
    """Initialize clean database schema"""
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        
        # Drop old tables if they exist
        c.execute("DROP TABLE IF EXISTS agent_messages")
        c.execute("DROP TABLE IF EXISTS agent_sessions")
        
        # Create NEW clean schema
        c.execute('''
            CREATE TABLE agent_sessions (
                session_id TEXT PRIMARY KEY,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        c.execute('''
            CREATE TABLE agent_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES agent_sessions(session_id)
            )
        ''')
        c.execute('CREATE INDEX IF NOT EXISTS idx_session_time ON agent_messages(session_id, created_at)')
        c.execute('''
    CREATE TABLE IF NOT EXISTS agent_summaries (
        session_id TEXT NOT NULL,
        block_num INTEGER NOT NULL,
        summary TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (session_id, block_num)
    )
''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS agent_token_counter (
                    session_id TEXT PRIMARY KEY,
                    tokens INTEGER NOT NULL DEFAULT 0,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
        c.execute('''
            CREATE TABLE IF NOT EXISTS agent_cumulative (
                session_id TEXT PRIMARY KEY,
                summary TEXT NOT NULL,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        


    
        
        
        
        conn.commit()
    
    logger.info("✅ Database initialized with clean schema")
async def summarize_messages(messages, active_agent, model_key):
    """
    Summarizes a list of messages via your model.
    """
    combined_text = " ".join([m['content'] for m in messages])
    if not combined_text:
        return ""
    summary_prompt = f"📝Summarize the following conversation briefly and concisely while preserving meaning::\n{combined_text}"
    summary = await generate_block_summary(
        [{"role": "user", "content": summary_prompt}],
        active_agent,
        model_key
    )
    return summary


def generate_session_id() -> str:
    """Generate unique session ID"""
    return f"sess_{secrets.token_hex(6)}"


def ensure_session_exists(session_id: str):
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("""
            INSERT OR IGNORE INTO agent_sessions (session_id, created_at, updated_at)
            VALUES (?, datetime('now'), datetime('now'))
        """, (session_id,))
        conn.commit()

init_db()

def clean_message_content(content: str) -> str:
    """Clean message content from role prefixes and conversation format"""
    if not content:
        return ""
    
    content = content.strip()
    
    # Remove ALL role prefixes recursively
    prev_content = ""
    while prev_content != content:
        prev_content = content
        content = re.sub(r'^(user|assistant):\s*', '', content, flags=re.IGNORECASE | re.MULTILINE)
        content = content.strip()
    
    # If multi-line with conversation format, extract LAST user input only
    if '\n' in content:
        lines = content.split('\n')
        
        # Check if conversation format exists
        has_roles = any(
            re.match(r'^(user|assistant):\s*', line.strip(), re.IGNORECASE)
            for line in lines
        )
        
        if has_roles:
            # Find the LAST user message
            for i in range(len(lines) - 1, -1, -1):
                line = lines[i].strip()
                if re.match(r'^user:\s*', line, re.IGNORECASE):
                    clean_line = re.sub(r'^user:\s*', '', line, flags=re.IGNORECASE)
                    return clean_line.strip()
            
            # If no "user:" found, return first non-empty line without role prefix
            for line in lines:
                cleaned = re.sub(r'^(user|assistant):\s*', '', line.strip(), flags=re.IGNORECASE)
                if cleaned:
                    return cleaned
    
    return content.strip()

def save_message_to_db(session_id: str, role: str, content: str):
    """Save ONLY clean role + content"""
    content = content.strip()
    if not content or role not in ["user", "assistant"]:
        return

    # Clean content - remove any role prefixes
    clean_content = clean_message_content(content)
    if not clean_content:
        return

    try:
        with sqlite3.connect(DB_PATH) as conn:
            c = conn.cursor()
            
            # Check for duplicates
            c.execute("""
                SELECT 1 FROM agent_messages 
                WHERE session_id = ? AND role = ? AND content = ? 
                AND created_at > datetime('now', '-10 seconds')
            """, (session_id, role, clean_content))
            
            if c.fetchone():
                logger.info(f"⚠️ Duplicate {role} message skipped")
                return
            
            # Ensure session exists
            ensure_session_exists(session_id)
            
            # Insert clean message
            c.execute("""
                INSERT INTO agent_messages (session_id, role, content, created_at)
                VALUES (?, ?, ?, datetime('now'))
            """, (session_id, role, clean_content))
            
            # Update session timestamp
            c.execute("""
                UPDATE agent_sessions 
                SET updated_at = datetime('now') 
                WHERE session_id = ?
            """, (session_id,))
            
            conn.commit()
            
        logger.info(f"✅ Saved {role}: {clean_content[:50]}...")
    except Exception as e:
        logger.error(f"❌ DB Save failed: {e}")


def get_chat_messages(session_id: str):
    """Get clean chat messages - direct from columns"""
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("""
            SELECT role, content 
            FROM agent_messages 
            WHERE session_id = ? 
            ORDER BY created_at ASC
        """, (session_id,))
        
        messages = []
        for role, content in c.fetchall():
            if role in ["user", "assistant"] and content.strip():
                messages.append({
                    "role": role,
                    "content": content.strip()
                })
        
        logger.info(f"✅ Loaded {len(messages)} messages for {session_id}")
        return messages
def save_summary(session_id: str, block_num: int, summary: str):
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("""
            INSERT OR REPLACE INTO agent_summaries (session_id, block_num, summary, created_at)
            VALUES (?, ?, ?, datetime('now'))
        """, (session_id, block_num, summary))
        conn.commit()



def load_cumulative_summary(session_id: str) -> str:
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("""
            SELECT summary FROM agent_cumulative WHERE session_id = ?
        """, (session_id,))
        row = c.fetchone()
        return row[0] if row else ""



def load_summaries(session_id: str):
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("""
            SELECT block_num, summary FROM agent_summaries
            WHERE session_id = ?
            ORDER BY block_num ASC
        """, (session_id,))
        return {row[0]: row[1] for row in c.fetchall()}
def load_token_count(session_id: str) -> int:
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("SELECT tokens FROM agent_token_counter WHERE session_id=?", (session_id,))
        row = c.fetchone()
        return row[0] if row else 0


def save_token_count(session_id: str, count: int):
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("""
            INSERT OR REPLACE INTO agent_token_counter (session_id, tokens, updated_at)
            VALUES (?, ?, datetime('now'))
        """, (session_id, count))
        conn.commit()

async def generate_block_summary(messages, active_agent, session_model_key):
    """
    Generate summary using SAME LLM for fewer tokens + consistent recall.
    """
    if not messages:
        return ""

    # Build text for LLM to summarize
    text = "\n".join([f"{m['role']}: {m['content']}" for m in messages])

    cfg = agent_module.get_model_config(session_model_key)

    # Call the same LLM to generate an optimized block-summary
    res = await Runner.run(
            active_agent,
            (
                "You are compressing a block of chat history into an exact, faithful summary to be used as memory.\n"
                "Your rules:\n"
                "1. Do NOT add new information.\n"
                "2. Do NOT invent religious content, translations, tafsir, context, or meanings.\n"
                "3. Preserve every USER intent and every ASSISTANT reply meaningfully.\n"
                "4. Preserve early prompts — NEVER drop them.\n"
                "5. Remove filler words but keep the meaning EXACT.\n"
                "6. The goal is: If someone reads ONLY this summary, they can reconstruct the original conversation correctly.\n"
                "7. Make the summary extremely brief — compress aggressively without removing meaning.\n"
                "8. Aim for 1/4 length of the original block.\n"
                "Here is the block of messages to summarize:\n\n"
                f"{text}\n\n"
                "Return a concise but complete block summary that contains ALL user requests and ALL assistant answers."
            ),
            run_config=cfg
        )


    # Print summary in console for debugging
    summary = res.final_output.strip()
    print("\n================ SUMMARY GENERATED ================\n")
    print(summary)
    print("\n===================================================\n")
    logger.info("📌 BLOCK SUMMARY GENERATED:\n" + summary)

    return summary




def get_all_sessions_from_db():
    """Get all sessions with clean data"""
    import datetime
    
    with sqlite3.connect(DB_PATH) as conn:
        c = conn.cursor()
        c.execute("""
            SELECT s.session_id, s.created_at, s.updated_at 
            FROM agent_sessions s
            WHERE EXISTS (
                SELECT 1 FROM agent_messages m 
                WHERE m.session_id = s.session_id
            )
            ORDER BY s.updated_at DESC
        """)
        
        sessions = []
        today = datetime.date.today()
        
        for sid, created_at, updated_at in c.fetchall():
            # Get first user message for title
            c.execute("""
                SELECT content FROM agent_messages 
                WHERE session_id = ? AND role = 'user' 
                ORDER BY created_at ASC LIMIT 1
            """, (sid,))
            
            user_row = c.fetchone()
            if not user_row:
                continue
            
            user_msg = user_row[0]
            title = "Quranic Reflection"
            
            try:
                result = Runner.run_sync(
                    title_agent, 
                    f"Create a beautiful short title for: {user_msg[:80]}"
                )
                smart = result.final_output.strip().strip('"\'')
                if smart and 5 < len(smart) < 60:
                    title = smart
            except Exception as e:
                logger.error(f"Title generation failed: {e}")
                title = user_msg[:50] + "..." if len(user_msg) > 50 else user_msg
            
            # Get first assistant response for description
            c.execute("""
                SELECT content FROM agent_messages 
                WHERE session_id = ? AND role = 'assistant' 
                ORDER BY created_at ASC LIMIT 1
            """, (sid,))
            
            desc_row = c.fetchone()
            description = desc_row[0][:100] + "..." if desc_row else "New conversation"
            
            # Format date
            try:
                date_obj = datetime.datetime.fromisoformat(updated_at.replace('Z', '+00:00')).date()
                if date_obj == today:
                    display_date = "Today"
                elif date_obj == today - datetime.timedelta(days=1):
                    display_date = "Yesterday"
                else:
                    display_date = date_obj.strftime("%b %d")
            except:
                display_date = "Recently"
            
            # Get message count
            c.execute("""
                SELECT COUNT(*) FROM agent_messages WHERE session_id = ?
            """, (sid,))
            msg_count = c.fetchone()[0]
            
            sessions.append({
                "session_id": sid,
                "title": title,
                "description": description,
                "created_at": display_date,
                "date": display_date,
                "language": "english",
                "message_count": msg_count
            })
        
        logger.info(f"✅ Found {len(sessions)} sessions")
        return sessions
    

# ------------------- OPTIONAL HTTP ENDPOINT -------------------
class Message(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    messages: List[Message]


@app.post("/api/chat")
async def chat(req: ChatRequest, authorization: str | None = Header(None)):
    conversation = "\n".join([f"{m.role}: {m.content}" for m in req.messages])
    try:
        logger.info("hey")
        result = await Runner.run(
            agent_module.agent,
            conversation,
            run_config=getattr(agent_module, "config", None)
        )

        reply_text = getattr(result, "final_output", None) or getattr(result, "output_text", None) or str(result)
        return {"reply": reply_text}

    except InputGuardrailTripwireTriggered as e:
        msg = getattr(e.guardrail_result, "output_info",
                      "Sorry, your question seems unrelated to the Quranic context.")
        return {"reply": msg}

    except OutputGuardrailTripwireTriggered as e:
        msg = getattr(e.guardrail_result, "output_info",
                      "Sorry, I can only respond within Quranic context.")
        return {"reply": msg}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Utility: normalize agent names to avoid minor mismatches (STREAMING)
def _normalize_name(name: Optional[str]) -> Optional[str]:
    if not name:
        return None
    return "".join(c for c in name.lower() if c.isalnum())


# Helper: try to map an agent name to the actual Agent object using configured handoffs (STREAMING)
def _map_name_to_agent(name: Optional[str]):
    if not name:
        return None
    normalized = _normalize_name(name)
    # Check known modules (main agent has handoffs list containing mapping dicts)
    try:
        handoff_entries = getattr(agent_module.agent, "handoffs", None) or []
        for entry in handoff_entries:
            if isinstance(entry, dict):
                for k, v in entry.items():
                    if _normalize_name(k) == normalized:
                        return v
    except Exception:
        pass
    # fallback modules
    if _normalize_name(getattr(story_module, "story_agent", None).name if getattr(story_module, "story_agent", None) else None) == normalized:
        return getattr(story_module, "story_agent", None)
    # try Tafsir agent
    try:
        taf = getattr(agent_module, "Tafsir_Agent", None) or getattr(agent_module, "Tafsir_Agent", None)
    except Exception:
        taf = None
    # If tafser agent exists in module scope under tafseer_agent module
    import tafseer_agent as taf_mod
    try:
        if _normalize_name(getattr(taf_mod, "Tafsir_Agent", None).name if getattr(taf_mod, "Tafsir_Agent", None) else None) == normalized:
            return getattr(taf_mod, "Tafsir_Agent", None)
    except Exception:
        pass
    return None
async def build_cumulative_summary(session_id, active_agent, model_key):
    summaries = session_summaries.get(session_id, [])
    if len(summaries) <= 1:
        return summaries[0] if summaries else ""

    text = "\n".join(summaries)
    merged = await summarize_messages(
        [{"role": "user", "content": text}],
        active_agent,
        model_key
    )
    return merged
import json
from fastapi import WebSocket, WebSocketDisconnect
import uuid

MAX_TOKENS = 200  # token limit


async def handle_user_messages(websocket: WebSocket, current_session, current_agent_name, session_model_key):
    """
    Handles session-init, cumulative summary, and token counting safely.
    """
    context_summary = ""
    current_tokens = 0
    cumulative_summary = ""
    message_buffer = []

    while True:
        try:
            raw_data = await websocket.receive_text()
            data = json.loads(raw_data)
        except WebSocketDisconnect:
            logger.info(f"Client disconnected: {session_id}")
            break
        except Exception as e:
            logger.error(f"Error parsing websocket data: {e}")
            continue

        # ===== SESSION INIT =====
        if data.get("type") == "session-init":
            requested_session_id = data.get("session_id", "").strip()

            if not requested_session_id or requested_session_id == "new":
                session_id = str(uuid.uuid4())
                ensure_session_exists(session_id)
                logger.info(f"New session created: {session_id}")
            else:
                session_id = requested_session_id
                ensure_session_exists(session_id)
                logger.info(f"Session resumed: {session_id}")

            current_session.clear()
            current_session.extend(session_summaries[session_id])

            # Send ack to frontend
            try:
                await websocket.send_json({
                    "type": "session_id",
                    "status": "acknowledged",
                    "session_id": session_id,
                    "current_agent": current_agent_name,
                    "current_model": session_model_key
                })
            except WebSocketDisconnect:
                logger.info(f"Client disconnected before receiving session ack: {session_id}")

            continue  # ✅ valid here


        # ===== NORMAL MESSAGE HANDLING =====
        user_message = data.get("content", "").strip()
        if not user_message:
            continue

        # store, buffer, summarize...

        # Store user message
        current_session.append({"role": "user", "content": user_message})

        # Token buffering
        tokens_in_message = len(user_message.split())
        current_tokens += tokens_in_message
        message_buffer.append(user_message)

        # Generate cumulative summary
        if current_tokens >= MAX_TOKENS:
            combined_text = " ".join(message_buffer)
            cumulative_summary += f" {combined_text[:MAX_TOKENS]}…"
            message_buffer = []
            current_tokens = 0

            # Store assistant summary
            current_session.append({"role": "assistant", "content": cumulative_summary.strip()})

            # Send summary safely
            try:
                await websocket.send_text(make_ws_payload("summary", cumulative_summary.strip()))

            except WebSocketDisconnect:
                logger.info("Client disconnected before receiving summary")
                break

        # Optional echo back to client
        try:
            await websocket.send_text(make_ws_payload("echo", f"Server received: {user_message}"))

        except WebSocketDisconnect:
            logger.info("Client disconnected before receiving response")
            break

# helpers.py (or same file, above websocket)
import uuid

MAX_TOKENS = 200  # your token limit

def process_user_message(user_message: str, current_session: list, message_buffer: list, cumulative_summary: str):
    """
    Processes a user message:
    - Adds to session
    - Updates buffer and cumulative summary
    Returns:
        - updated message_buffer
        - updated cumulative_summary
        - summary_to_send (str or None)
    """
    if not user_message:
        return message_buffer, cumulative_summary, None

    # Store user message
    current_session.append({"role": "user", "content": user_message})

    # Add to buffer
    message_buffer.append(user_message)
    total_tokens = sum(len(m.split()) for m in message_buffer)

    summary_to_send = None
    if total_tokens >= MAX_TOKENS:
        combined_text = " ".join(message_buffer)
        cumulative_summary += f" {combined_text[:MAX_TOKENS]}…"
        message_buffer = []
        # Store assistant summary
        current_session.append({"role": "assistant", "content": cumulative_summary.strip()})
        summary_to_send = cumulative_summary.strip()

    return message_buffer, cumulative_summary, summary_to_send


def handle_session_init(requested_session_id: str, current_session: list, session_summaries: dict):
    """
    Handles creating or resuming a session.
    Returns: session_id, updated current_session
    """
    if not requested_session_id or requested_session_id.lower() == "new":
        session_id = str(uuid.uuid4())
        if session_id not in session_summaries:
            session_summaries[session_id] = []
    else:
        session_id = requested_session_id
        if session_id not in session_summaries:
            session_summaries[session_id] = []

    # Update current session reference
    current_session.clear()
    current_session.extend(session_summaries[session_id])

    return session_id, current_session
def ensure_session_exists(session_id: str):
    if session_id not in session_summaries:
        session_summaries[session_id] = []


@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):

     # ===== SESSION START =====
    # Get session_id from query params or headers
    # safe initialization
    import uuid
    session_model_key = "gpt-oss-20b"

    current_agent_name = "QuranTadabburAgent"  # string name
    active_agent = agent_module.AGENTS[current_agent_name]  # ✅ actual Agent instance

    # normalized name for any internal usage
    current_agent_normalized = "".join(c for c in current_agent_name.lower() if c.isalnum())
    current_session = []


    session_id = websocket.headers.get("session-id") or websocket.query_params.get("session_id")
    if not session_id:
        import uuid
        session_id = str(uuid.uuid4())  # generate new session_id if none provided

    # Initialize session in global dictionary
    ensure_session_exists(session_id)
    current_session = session_summaries[session_id]
    session_data = {"context_summary": "", "message_buffer": []}

    MAX_TOKENS = 200
    current_tokens = 0
    cumulative_summary = ""
    message_buffer = []
    last_saved_message = {}
        # 🔥 ensure output variables ALWAYS exist
    final_output = ""
    cleaned_output = ""

    # ===== SESSION END =====

    await websocket.accept()
    session_data = {
    "context_summary": "",  # cumulative summary of all previous blocks
    "message_buffer": [],   # current block buffer
    "token_count": 0,       # count tokens in current block
    "block_num": 0          # track block number for summary
     }      
    logger.info(f"WebSocket connected successfully. Session ID: {session_id}")

    

    try:
        async def summarize_block(text, active_agent_name, model_key):
            if not text.strip():
                return ""

            # Get the actual Agent instance from the registry
            agent = agent_module.AGENTS.get(active_agent_name)
            if agent is None:
                raise ValueError(f"Unknown agent: {active_agent_name}")

            prompt = (
                "Summarize the following conversation. Compress it but keep the meaning. "
                "Write the summary as ONE short, clear paragraph. "
                "Include BOTH what the user asked AND what the assistant replied. "
                "When discussing any surah, ayah, or Islamic topic, do NOT only mention the name—"
                "also summarize the meaning, including any relevant points related to Qur'an, tafsir, "
                "tadabbur, authentic hadith, or explanations mentioned in the conversation. "
                "Keep the summary very short, neutral, and clear. "
                "Do NOT use bullet points, lists, or headings. "
                "Only produce one flowing paragraph:\n\n"
                f"{text}\n\n"
                "Provide the summary now."
            )

            cfg = agent_module.get_model_config(model_key)

            # ✅ Runner.run now receives the actual Agent instance
            result = await Runner.run(
                agent,
                prompt,
                run_config=cfg
            )

            return result.final_output.strip()


        while True:
            raw_data = await websocket.receive_text()
            data = json.loads(raw_data)
            print(f"received: {data}")

            if data.get("type") == "audio_request":
                surah = data.get("surah")
                ayah = data.get("ayah")
                reciter = data.get("reciter", "alafasy")
                
                logger.info(f"🎵 Audio request: Surah {surah}, Ayah {ayah}, Reciter: {reciter}")
                
                try:
                    # Call the main function
                    audio_result = await play_quran_audio(
                        surah=surah,
                        ayah=ayah,
                        reciter=reciter
                    )
                    
                    if audio_result.get("success"):
                        # Send success response
                        await websocket.send_json({
                            "type": "audio_response",
                            "status": "success",
                            "data": audio_result
                        })
                        logger.info("✅ Audio data sent successfully")
                    else:
                        # Send error response
                        error_msg = audio_result.get("error", "Failed to fetch audio")
                        await websocket.send_json({
                            "type": "audio_response",
                            "status": "error",
                            "message": error_msg
                        })
                        logger.error(f"❌ Audio fetch failed: {error_msg}")
                
                except (InvalidSurahError, InvalidAyahError) as e:
                    # Validation errors
                    await websocket.send_json({
                        "type": "audio_response",
                        "status": "error",
                        "message": str(e)
                    })
                    logger.warning(f"⚠️ Validation error: {e}")
                
                except QuranAPIError as e:
                    # API errors
                    await websocket.send_json({
                        "type": "audio_response",
                        "status": "error",
                        "message": f"API error: {str(e)}"
                    })
                    logger.error(f"❌ API error: {e}")
                
                except Exception as e:
                    # Unexpected errors
                    logger.exception("Unexpected audio error")
                    await websocket.send_json({
                        "type": "audio_response",
                        "status": "error",
                        "message": "An unexpected error occurred"
                    })
                
                continue
            

            # ============ Verse Reading =============

            if data.get("type") == "verse_request":
                surah = data.get("surah")
                ayah = data.get("ayah")
                include_audio = data.get("include_audio", False)
                
                logger.info(f"📖 Verse request: Surah {surah}, Ayah {ayah}, Audio: {include_audio}")
                
                try:
                    verse_result = await fetch_quran_verse(
                        surah=surah, 
                        ayah=ayah,
                        include_audio=include_audio
                    )
                    
                    if verse_result.get("success"):
                        await websocket.send_json({
                            "type": "verse_response",
                            "status": "success",
                            "data": verse_result
                        })
                        logger.info(f"✅ Verse data sent: {surah}:{ayah}")
                    else:
                        await websocket.send_json({
                            "type": "verse_response",
                            "status": "error",
                            "message": "Failed to fetch verse"
                        })
                
                except (InvalidSurahError, InvalidAyahError) as e:
                    await websocket.send_json({
                        "type": "verse_response",
                        "status": "error",
                        "message": str(e)
                    })
                    logger.warning(f"⚠️ Validation error: {e}")
                
                except QuranVerseAPIError as e:
                    await websocket.send_json({
                        "type": "verse_response",
                        "status": "error",
                        "message": f"API error: {str(e)}"
                    })
                    logger.error(f"❌ API error: {e}")
                
                except Exception as e:
                    logger.exception("Unexpected verse error")
                    await websocket.send_json({
                        "type": "verse_response",
                        "status": "error",
                        "message": "An unexpected error occurred"
                    })
                
                continue
            
            # ========== SESsION CODE START ==========
            # SESSION INIT 
            if data.get("type") == "session-init":
                requested_session_id = data.get("session_id", "").strip()

                if not requested_session_id or requested_session_id == "new":
                    # Create brand new session
                    session_id = generate_session_id()
                    session_id, current_session = handle_session_init(requested_session_id, current_session, session_summaries)
                    logger.info(f"Session started/resumed: {session_id}")
                    await websocket.send_json({
                        "type": "session_id",
                        "status": "acknowledged",
                        "session_id": session_id,
                        "current_agent": current_agent_name,
                        "current_model": session_model_key
                    })
                    continue
                else:
                    # Resume existing session
                    session_id = requested_session_id
                    ensure_session_exists(session_id)
                    logger.info(f"Session resumed: {session_id}")

                # Send confirmation — this unblocks frontend
                await websocket.send_json({
                    "type": "session_id",
                    "status": "acknowledged",
                    "session_id": session_id,
                    "current_agent": current_agent_name,
                    "current_model": session_model_key
                })

                continue  
            
            # For normal messages
            user_message = data.get("content", "")
            message_buffer, cumulative_summary, summary_to_send = process_user_message(
                user_message, current_session, message_buffer, cumulative_summary
            )

            if summary_to_send:
                try:
                    await websocket.send_text(f"Summary so far: {summary_to_send}")
                except WebSocketDisconnect:
                    logger.info(f"Client disconnected before receiving summary: {session_id}")
                    break

            # Optional echo
            try:
                await websocket.send_text(make_ws_payload("echo", f"Server received: {user_message}"))

            except WebSocketDisconnect:
                logger.info(f"Client disconnected before receiving response: {session_id}")
                break

            if data.get("type") == "session_id":
                # check if frontend sent empty session_id (new chat request)

                frontend_session_id = data.get("session_id", "").strip()

                if not frontend_session_id:
                    # generate new session ID 
                    session_id = generate_session_id()

                    ensure_session_exists(session_id)

                    await websocket.send_json({
                        "type": "session_id",
                        "status": "acknowledged",
                        "session_id": session_id
                    })
                    logger.info(f"New session created {session_id}")
                else:
                    # use existing session id from frontend

                    session_id = frontend_session_id
                    ensure_session_exists(session_id)

                    await websocket.send_json({
                        "type": "session_id",
                        "status": "acknowledged",
                        "session_id": session_id
                    })

                continue
            # Handle CHAT HISTORY request

            if data.get("type") in ["like", "dislike", "report_content"]:
                feedback_type = data["type"]                    # "like" / "dislike" / "report_content"
                index = data.get("index")
                sess_id = data.get("session_id") or session_id  # Use provided session_id or current session_id

                # Validation
                if not sess_id:
                    await websocket.send_json({"type": "error", "message": "session_id missing"})
                    continue
                if not isinstance(index, int) or index < 0:
                    await websocket.send_json({"type": "error", "message": "invalid index"})
                    continue

                # Save to PostgreSQL (Supabase)
                try:
                    conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
                    await conn.execute(
                        """
                        INSERT INTO content_feedback (session_id, item_index, feedback_type)
                        VALUES ($1, $2, $3)
                        ON CONFLICT (session_id, item_index, feedback_type) DO NOTHING
                        """,
                        sess_id, index, feedback_type
                    )
                    await conn.close()

                    # Success response
                    await websocket.send_json({
                        "type": "feedback_ack",
                        "status": "success",
                        "action": feedback_type,
                        "index": index
                    })

                    # Optional: 10+ reports pe alert
                    if feedback_type == "report_content":
                        conn = await asyncpg.connect(os.getenv("DATABASE_URL"))
                        reports = await conn.fetchval(
                            "SELECT COUNT(*) FROM content_feedback WHERE item_index = $1 AND feedback_type = 'report_content'",
                            index
                        )
                        await conn.close()
                        if reports and reports > 10:
                            await websocket.send_json({
                                "type": "content_reported",
                                "index": index,
                                "reports": reports
                            })

                except Exception as e:
                    logger.error(f"Feedback save failed: {e}")
                    await websocket.send_json({
                        "type": "error",
                        "message": "feedback save failed"
                    })

                continue  



            if data.get("type") == "chat_history":
                try:
                    sessions_list = get_all_sessions_from_db()

                    await websocket.send_json({
                        "type": "chat_history",
                        "status":"acknowledged",
                        "chat_history": sessions_list
                    })
                    logger.info(f"Sent {len(sessions_list)} sessions to frontend")
                except Exception as e:
                    logger.error(f"Error fetching chat history: {e}")

                    await websocket.send_json({
                        "type": "chat_history",
                        "status": "non-acknowledged",
                        "chat_history": [],
                        "error": str(e)
                    })
                continue

            # Handle Get SPECIFIC REQUEST

            # Handle Get SPECIFIC REQUEST

            if data.get("type") == "get_chat":
                requested_session_id = data.get("session_id", "")

                if not requested_session_id:
                    await websocket.send_json({
                        "type": "get_chat",
                        "status": "non-acknowledged",
                        "error": "session_id is required"
                    })
                    continue
                    
                try:
                    # Get chat messages
                    messages = get_chat_messages(requested_session_id)
                    
                    # DEBUG: Log what we're sending
                    logger.info(f"📤 Sending chat history for {requested_session_id}:")
                    for i, msg in enumerate(messages):
                        logger.info(f"  {i+1}. [{msg['role']}]: {msg['content'][:50]}...")
                    
                    #  VALIDATE: Check for role errors
                    for msg in messages:
                            role = msg.get("role", "user")
                            content = msg.get("content", "").strip()
                            if not content:
                                continue

                            # Initialize session tracking
                            if session_id not in last_saved_message:
                                last_saved_message[session_id] = {"user": "", "assistant": ""}

                            if role == "user":
                                if content != last_saved_message[session_id]["user"]:
                                    save_message_to_db(session_id, "user", content)
                                    last_saved_message[session_id]["user"] = content
                                    logger.info(f"💾 User message saved: '{content[:50]}...'")
                                else:
                                    logger.info("⚠️ Duplicate user message skipped")

                                # Add to token buffer
                                if cleaned_output not in last_saved_message[session_id].get("assistant", ""):
                                      current_tokens += approx_token_count(cleaned_output)


                            elif role == "assistant":
                                if content != last_saved_message[session_id]["assistant"]:
                                    save_message_to_db(session_id, "assistant", content)
                                    last_saved_message[session_id]["assistant"] = content
                                    logger.info(f"💾 Assistant message saved: '{content[:50]}...'")
                                    # Add to session buffer for summarization
                            if session_id not in session_summaries:
                                ensure_session_exists(session_id)

                            session_data = session_summaries[session_id]
                            if "message_buffer" not in session_data:
                                session_data["message_buffer"] = []
                            if "token_count" not in session_data:
                                session_data["token_count"] = 0
                            if "context_summary" not in session_data:
                                session_data["context_summary"] = ""  # cumulative summary

                            # Append assistant message
                            session_data["message_buffer"].append(f"assistant: {content}")
                            session_data["token_count"] += approx_token_count(content)

                            print(f"[TOKENS] Buffer now has {session_data['token_count']} tokens")

                            # If buffer reached summary limit
                            if session_data["token_count"] >= MAX_TOKENS:
                                print("\n====================")
                                print("🔄 BLOCK SUMMARY TRIGGERED")
                                print("====================\n")

                                raw_block = "\n".join(
                                    f"{m['role']}: {m['content']}" 
                                    for m in session_data["message_buffer"]
                                    if isinstance(m, dict) and "role" in m and "content" in m
                                )

                                block_summary = await summarize_block(raw_block, active_agent, session_model_key)

                                print("📦 Block Summary:")
                                print(block_summary)
                                print("\n")

                                # Merge cumulative summary
                                if session_data["context_summary"]:
                                    merged = session_data["context_summary"] + "\n" + block_summary
                                    cumulative = await summarize_block(merged, current_agent_name, session_model_key)
                                else:
                                    cumulative = block_summary

                                session_data["context_summary"] = cumulative
                                print("🧠 Cumulative Summary:")
                                print(cumulative)
                                print("\n--------------------\n")

                                # Reset buffer
                                session_data["message_buffer"] = []
                                session_data["token_count"] = 0
                                print("🔁 Buffer reset to 0 tokens.\n")



                                    
                    
                    # switch to this session
                    session_id = requested_session_id
                    ensure_session_exists(session_id)
                    
                    await websocket.send_json({
                        "type": "get_chat",
                        "status": "acknowledged",
                        "session_id": session_id,
                        "chat_history": messages
                    })
                    logger.info(f"✅ Loaded chat: {session_id} with {len(messages)} messages")
                    
                except Exception as e:
                    logger.exception(f"❌ Error loading chat: {e}")
                    await websocket.send_json({
                        "type": "get_chat",
                        "status": "non-acknowledged",
                        "session_id": requested_session_id,
                        "error": str(e)
                    })
                continue

            if data.get("type") == "message":
                if not session_id:
                    await websocket.send_json({
                        "type": "error",
                        "message": "Session not initialized!"
                    })
                    continue

                messages = data.get("messages", [])
                if not messages:
                    continue

            # ======= SESSION CODE END ============

            # ============================= MODEL SELECTION HANDLER =============================
            if data.get("type") == "model-selection":
                requested_model = data.get("model")  # e.g., "kimi-k2-instruct-0905", "deepseek-v3p1-terminus"

                # Validate against supported models
                if requested_model in agent_module.SUPPORTED_MODELS:
                    session_model_key = requested_model
                    model_info = agent_module.SUPPORTED_MODELS[requested_model]

                    await websocket.send_json({
                        "type": "model-selection",
                        "status": "acknowledged",
                        "model": requested_model,
                        "display_name": model_info["name"] 
                    })
                    await websocket.send_json({
                        "type": "loading_message",
                        "content": f"Switched to **{model_info['name']}**"
                    })
                    logger.info(f"Model switched to: {requested_model} ({model_info['name']})")
                else:
                    await websocket.send_json({
                        "type": "model-selection",
                        "status": "not-acknowledged",
                        "model": requested_model,
                        "error": "This model is not supported.",
                        "available": list(agent_module.SUPPORTED_MODELS.keys())
                    })
                continue  # Skip to next message

            # === AGENT SWITCH ===
            if data.get("type") == "agent":
                agent_name = data.get("agent")
                mapped = _map_name_to_agent(agent_name)
                if mapped:
                    active_agent = mapped
                    active_config = getattr(mapped, "config", active_config)
                    current_agent_name = getattr(mapped, "name", agent_name)
                elif agent_name == "story-telling":
                    active_agent = story_module.story_agent
                    active_config = getattr(story_module, "config", None)
                    current_agent_name = "Quran Storyteller"
                else:
                    active_agent = agent_module.agent
                    active_config = getattr(agent_module, "config", None)
                    current_agent_name = "Quran Tadabbur Agent"

                current_agent_normalized = _normalize_name(current_agent_name)
                await websocket.send_json({
                    "type": "loading_message",
                    "content": f"Switched to **{current_agent_name}** mode"
                })
                continue

            # === MAIN CHAT MESSAGE ===
            messages = data.get("messages", [])
            if not messages:
                continue

<<<<<<< HEAD
            latest_message = messages[-1]["content"].strip()
            if not latest_message:
                continue
=======
                if latest_message.strip():
                    latest_message_lower = latest_message.lower()
                    
                    # Enhanced audio keyword detection
                    audio_keywords = [
                        "listen", "play", "recite", "audio", "hear",
                         "recitation", "tilawat"
                    ]
                    
                    is_audio_request = any(
                        keyword in latest_message_lower 
                        for keyword in audio_keywords
                    )
                    
                    if is_audio_request:
                        logger.info(f"🎵 Audio keyword detected: '{latest_message[:50]}'")
                        
                        # Try to parse the request
                        parsed = parse_quran_audio_request(latest_message)
                        
                        if parsed:
                            logger.info(f"✅ Parsed request: {parsed}")
                            
                            # Send parsed data to frontend
                            await websocket.send_json({
                                "type": "open_audio_dialog",
                                "parsed_request": parsed,
                                "original_message": latest_message,
                                "available_reciters": get_available_reciters()
                            })
                            
                            logger.info("⏭️ Audio dialog triggered, skipping normal chat")
                            continue
                        else:
                            # Could not parse, open dialog with defaults
                            logger.warning("⚠️ Could not parse audio request, using defaults")
                            await websocket.send_json({
                                "type": "open_audio_dialog",
                                "parsed_request": {"surah": 1, "ayah": None},
                                "original_message": latest_message,
                                "available_reciters": get_available_reciters(),
                                "note": "Please specify surah and ayah number"
                            })
                            continue
                
                if latest_message.strip():
                    latest_message_lower = latest_message.lower()
                    
                    # Verse keyword detection
                    verse_keywords = [
                        "verse", "ayah", "read verse", "show verse",
                        "display verse", "surah", "reading verse"
                    ]
                    
                    is_verse_request = any(
                        keyword in latest_message_lower 
                        for keyword in verse_keywords
                    )
                    
                    if is_verse_request:
                        logger.info(f"📖 Verse keyword detected: '{latest_message[:50]}'")
                        
                        parsed = parse_verse_request(latest_message)
                        
                        if parsed:
                            logger.info(f"✅ Parsed verse request: {parsed}")
                            
                            await websocket.send_json({
                                "type": "open_verse_dialog",
                                "parsed_request": parsed,
                                "original_message": latest_message
                            })
                            
                            logger.info("⏭️ Verse dialog triggered")
                            continue
                        else:
                            logger.warning("⚠️ Could not parse verse request")
                            await websocket.send_json({
                                "type": "open_verse_dialog",
                                "parsed_request": {"surah": 1, "ayah": 1},
                                "original_message": latest_message,
                                "note": "Please specify surah and ayah number"
                            })
                            continue


                if latest_message.strip() and session_id:
>>>>>>> 310f9a88994a3f7b268a1fda3fb46fdbefd95add

            # Initialize tracking if session not in last_saved_message
            
            if session_id not in last_saved_message:
                last_saved_message[session_id] = {}

            # Compare with last user message in session
            last_user_msg = last_saved_message[session_id].get("user", "")

            # Only skip exact duplicates
            MAX_BUFFER_TOKENS = 500  # or whatever limit you want

            if latest_message != last_user_msg:
                # Save to DB
                save_message_to_db(session_id, "user", latest_message)
                session_data["message_buffer"].append({
                    "role": "user",
                    "content": latest_message
                })

                session_data["token_count"] += approx_token_count(latest_message)

                print(f"[TOKENS] Buffer now has {session_data['token_count']} tokens")

                if session_data["token_count"] >= MAX_BUFFER_TOKENS:
                    # Prepare raw block
                    raw_block = "\n".join(
                        f"{m['role']}: {m['content']}" 
                        for m in session_data["message_buffer"]
                        if isinstance(m, dict) and "role" in m and "content" in m
                    )

                    # Generate block summary
                    block_summary = await summarize_block(
                        raw_block,
                        active_agent_name=current_agent_name,
                        model_key=session_model_key
                    )

                    print("\n====================")
                    print("🔄 BLOCK SUMMARY TRIGGERED")
                    print("====================\n")
                    print("📦 Block Summary:")
                    print(block_summary)
                    print("\n")

                    # Merge with cumulative summary
                    if session_data["context_summary"]:
                        merged = session_data["context_summary"] + "\n" + block_summary
                        cumulative = await summarize_block(merged, current_agent_name, session_model_key)
                    else:
                        cumulative = block_summary

                    session_data["context_summary"] = cumulative
                    print("🧠 Cumulative Summary:")
                    print(cumulative)
                    print("\n--------------------\n")

                    # Reset buffer
                    session_data["message_buffer"] = []
                    session_data["token_count"] = 0
                    print("🔁 Buffer reset to 0 tokens.\n")


                last_saved_message[session_id]["user"] = latest_message
                logger.info(f"💾 User message saved: '{latest_message[:50]}...'")

                # Append to message buffer
                

                # Update token count
               

                # 🔔 Send live token update to frontend
                await websocket.send_json({
                    "type": "token_update",
                    "tokens": current_tokens,
                    "limit": MAX_TOKENS
                })
            else:
                logger.info("⚠️ Duplicate user message skipped")

               


                # if latest_message.strip() and session_id:
               
            if len(messages) == 1 and messages[0]["role"] == "user":
                try:
                    temp_config = agent_module.get_model_config(session_model_key)
                    result = await Runner.run(
                        title_agent,
                        f"Generate a short title for this first message: {messages[0]['content']}",
                        run_config=temp_config
                    )
                    smart_title = result.final_output.strip()
                    if smart_title and len(smart_title) > 3:
                        await websocket.send_json({
                            "type": "chat_title",
                            "title": smart_title
                        })
                    else:
                        await websocket.send_json({"type": "chat_title", "title": "Quranic Reflection"})
                        logger.info(f"Live title sent: {smart_title}")
                except:
                    await websocket.send_json({"type": "chat_title", "title": "Quranic Reflection"})
              
            pass

            logger.info(f"[{current_agent_name}] Session: {session_id} | Message: {latest_message[:50]} ...")

            run_result = None


            conversation = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
            logger.info(f"[{current_agent_name}] Processing with model: {session_model_key}")


            dynamic_config = agent_module.get_model_config(session_model_key)
            base_config = getattr(active_agent, "config", None) or agent_module.config
            if base_config and hasattr(base_config, "model_settings"):
                dynamic_config.model_settings = base_config.model_settings

<<<<<<< HEAD
            # Show initial thinking
            # await websocket.send_json({
            #     "type": "loading_message",
            #     "content": "Thinking deeply about your question..."
            # })
            # === PATCH: BLOCK-BASED SUMMARY SYSTEM (REWRITTEN) ===
            # === PATCH: BLOCK-BASED SUMMARY SYSTEM (COMMENTED IN DETAIL) ===
            context_summary = session_data.get("context_summary", "")
            

            # ==========================
            # TOKEN-BASED SUMMARIZATION
            # ==========================

            



            # ===== BUILD CONVERSATION SENT TO MODEL =====


            cumulative_summary = await build_cumulative_summary(
                    session_id,
=======
                print("Conversation", conversation)
                run_result = Runner.run_streamed(
>>>>>>> 310f9a88994a3f7b268a1fda3fb46fdbefd95add
                    active_agent,
                    session_model_key
                )

            conversation = ""

            # Add cumulative summary ONLY to backend prompt — never to frontend.
            if cumulative_summary:
                conversation += f"Previous context summary:\n{cumulative_summary}\n\n"
            session_data["message_buffer"].append({
                    "role": "user",
                    "content": latest_message
                })
            # Ensure cleaned_output is defined
            if 'cleaned_output' not in locals():
                cleaned_output = final_output.strip() if final_output else ""

            session_data["message_buffer"].append({
                    "role": "assistant",
                    "content": cleaned_output
                })


            conversation = ""
            for m in session_data["message_buffer"]:
                if isinstance(m, dict) and "role" in m and "content" in m:
                    conversation += f"{m['role']}: {m['content']}\n"
                else:
                    # Optional: skip or log invalid entries
                    print("Skipping invalid message:", m)



            logger.info("🧠 Final conversation sent to model:")
            logger.info(conversation)
            conversation = ""

            # Add cumulative summary if exists
            if cumulative_summary:
                conversation += f"Previous context summary:\n{cumulative_summary}\n\n"

            # Convert session message buffer into dialogue text
            for m in session_data["message_buffer"]:
                conversation += f"{m['role']}: {m['content']}\n"

            logger.info("🧠 Final conversation sent to model:")
            logger.info(conversation)


            run_result = Runner.run_streamed(
                active_agent,
                conversation,
                run_config=dynamic_config,
                session=None
            )

            final_text = ""
            async for event in run_result.stream_events():

                # # === LLM TOKEN STREAMING ====
                if event.type == "raw_response_event":
                    delta = getattr(event.data, "delta", None) or getattr(event.data, "text", None)
                    if delta and delta.strip():
                        # Block raw tool call JSON
                        if not (delta.strip().startswith("{") and ("name" in delta or "arguments" in delta)):
                            # await websocket.send_json({
                            #     "type": "assistance_response_chunk",
                            #     "content": delta
                            # })
                            
                            final_text += delta
                    continue

                # === AGENT HAND-OFF ===
                elif event.type == "agent_updated_stream_event":
                    new_name = None
                    try:
                        obj = getattr(event, "new_agent", None)
                        new_name = getattr(obj, "name", None) if obj else getattr(event.data, "new_agent_name", None)
                    except:
                        pass
                    if new_name and _normalize_name(new_name) != current_agent_normalized:
                        mapped = _map_name_to_agent(new_name)
                        if mapped:
                            active_agent = mapped
                            active_config = getattr(mapped, "config", active_config)
                            current_agent_name = getattr(mapped, "name", new_name)
                        else:
                            current_agent_name = new_name
                        current_agent_normalized = _normalize_name(current_agent_name)

                        await websocket.send_json({
                            "type": "loading_message",
                            "content": f"Handing to expert..**"
                        })
                    continue

                # === TOOL CALL & OUTPUT ===
                elif event.type == "run_item_stream_event":
                    item = event.item
                    itype = getattr(item, "type", None)

                elif event.type == "tool_call_item":
                    await websocket.send_json({
                        "type": "loading_message",
                        "content": "Searching authentic Quranic sources..."
                    })

                elif event.type == "tool_call_output_item":
                    output = getattr(event.item, "output", "")
                    if isinstance(output, str) and output.strip():
                        await websocket.send_json({
                            "type": "assistance_response_chunk",
                            "content": output
                        })

                elif event.type == "message_output_item":
                    try:
                        text = ItemHelpers.text_message_output(event.item)
                    except:
                        text = str(event.item)
                    if text and text.strip():
                        await websocket.send_json({
                            "type": "assistance_response_chunk",
                            "content": text
                        })
                    

            final_output = (
                getattr(run_result, "final_output", None) or
                getattr(run_result, "output_text", None) or
                getattr(run_result, "assistance_response", None) or
                ""
            )
            if final_output and isinstance(final_output, str) and final_output.strip():
                if session_id:
                    cleaned_output = clean_message_content(final_output.strip())
                    if cleaned_output not in last_saved_message[session_id].get("assistant", ""):
                        current_tokens += approx_token_count(cleaned_output)
                    cleaned_output = clean_message_content(final_output.strip())

                    # ⭐ INSERT YOUR SUMMARIZATION BLOCK HERE
                    content = cleaned_output

                    # Append new assistant message
                    session_data["message_buffer"].append({"role": "assistant", "content": content})
                    session_data["token_count"] += approx_token_count(content)

                    print(f"[TOKENS] Buffer now has {session_data['token_count']} tokens")

                    # If buffer reached the block summary limit
                    if session_data["token_count"] >= MAX_TOKENS:
                        print("\n====================")
                        print("🔄 BLOCK SUMMARY TRIGGERED")
                        print("====================\n")

                        # Combine buffer messages into raw text
                        raw_block = "\n".join(
                            m["content"] for m in session_data["message_buffer"]
                            if isinstance(m, dict) and "content" in m
                        )

                        # Summarize current block
                        block_summary = await summarize_block(raw_block, current_agent_name, session_model_key)
                        print("📦 Block Summary:")
                        print(block_summary, "\n")

                        # Merge with existing cumulative summary
                        if session_data["context_summary"]:
                            merged = session_data["context_summary"] + "\n" + block_summary
                            cumulative = await summarize_block(merged, current_agent_name, session_model_key)
                        else:
                            cumulative = block_summary

                        session_data["context_summary"] = cumulative
                        print("🧠 Cumulative Summary:")
                        print(cumulative, "\n--------------------\n")

                        # Reset buffer and token count for next block
                        session_data["message_buffer"] = []
                        session_data["token_count"] = 0
                        print("🔁 Buffer and token count reset to 0 for next block.\n")

                    # ⭐ END OF INSERTED BLOCK

                    # Continue original code
                    
                save_message_to_db(session_id, "assistant", cleaned_output)


                await websocket.send_json({
                    "type": "assistance_response",
                    "content": final_output.strip(),
                    "final": True
                })
                last_saved_message[session_id]["assistant"] = cleaned_output

            await websocket.send_json({"type": "streaming_end"})
            await websocket.send_json({"type": "run_complete"}) 

    except InputGuardrailTripwireTriggered as e:
                            msg = getattr(e.guardrail_result, "output_info", None)

                            # If guardrail didn't provide a message → use fallback agent
                            if not msg or not msg.strip():
                                logger.info("Input guardrail triggered → trying fallback agent")

                                # Choose correct fallback agent based on current active agent
                                if getattr(active_agent, "name", "").startswith("QuranTadabburAgent"):
                                    fallback_agent = getattr(agent_module, "fallback_agent", None)
                                elif "Story" in getattr(active_agent, "name", "") or getattr(active_agent, "name", "") == "QuranStoryTeller":
                                    fallback_agent = getattr(story_module, "fallback_agent", None)
                                else:
                                    fallback_agent = getattr(agent_module, "fallback_agent", None)

                                if fallback_agent:
                                    try:
                                        fallback_result = await Runner.run(
                                            fallback_agent,
                                            conversation,
                                            run_config=active_config or dynamic_config
                                        )
                                        msg = getattr(fallback_result, "final_output", None) or \
                                            getattr(fallback_result, "output_text", None) or \
                                            "I'm sorry, I can't assist with that topic."
                                    except Exception as fallback_err:
                                        logger.error(f"Fallback agent failed: {fallback_err}")
                                        msg = "I'm sorry, I can't assist with that topic."
                                else:
                                    msg = "This question is outside my allowed scope."
                            if msg and msg.strip() and session_id:
                                save_message_to_db(session_id, "assistant", msg.strip())
                                logger.info(f"Guardrail/Fallback response saved")

                            # Send final response 
                            await websocket.send_json({
                                "type": "assistance_response",
                                "content": msg.strip()
                            })
                            await websocket.send_json({"type": "streaming_end"})
                            await websocket.send_json({"type": "run_complete"})

    except OutputGuardrailTripwireTriggered as e:
                msg = getattr(e.guardrail_result, "output_info",
                              "Sorry, I can only respond within the context of the Quran and authentic Islamic sources.")
                if msg and msg.strip() and session_id:
                    save_message_to_db(session_id, "assistant", msg.strip())
                    logger.info(f"💾 Output guardrail response saved")

                await websocket.send_json({
                    "type": "assistance_response",
                    "content": msg.strip()
                })
                await websocket.send_json({"type": "streaming_end"})
                await websocket.send_json({"type": "run_complete"})

    except WebSocketDisconnect:
                logger.info("Client disconnected")
    
    except Exception as e:
                logger.exception("Streaming error")
                await websocket.send_json({"type": "assistance_response", "content": "Sorry, something went wrong."})
                await websocket.send_json({"type": "streaming_end"})
                await websocket.send_json({"type": "run_complete"})

    except WebSocketDisconnect:
        logger.info("WebSocket closed")
    except Exception as e:
        logger.exception("WebSocket error")
# ------------------- APP RUNNER -------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
