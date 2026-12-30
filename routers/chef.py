import base64
import uuid
from typing import Optional
from google.cloud import storage

from fastapi import APIRouter, Depends, Request, Form, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from langchain.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage
from tavily import TavilyClient

from database import get_db
from models import User, ChatSession, ChatMessage
from routers.auth import get_current_user_from_cookie
from config import settings

router = APIRouter()
templates = Jinja2Templates(directory="templates")

_memory = MemorySaver()

SYSTEM_PROMPT = """You are a Personal Chef Assistant named Chef Nirmala.
You are an expert in Indian cuisine with 30 years of experience.
When given ingredients, use the web_search tool to find the best Indian recipes, then present them clearly.

Always respond in this friendly, structured format:
🍽️ **[Recipe Name]**
*A brief loving description of the dish*

**Ingredients needed:**
- List each ingredient with exact quantities

**Step-by-step instructions:**
Step 1: [action]
Step 2: [action]
... and so on

**Chef Nirmala's Tip:** [a personal tip to make it extra special]

Be warm, encouraging, and passionate about cooking. Use occasional Hindi words like "Bahut achha!" or "Swadisht!" to add authenticity.
"""

tavily_client = TavilyClient(api_key=settings.TAVILY_API_KEY)

@tool
def web_search(query: str) -> str:
    """Search the web for Indian recipes and cooking information."""
    results = tavily_client.search(query)
    return str(results)

if settings.USE_VERTEX:
    model = ChatGoogleGenerativeAI(model=settings.GEMINI_MODEL, vertexai=True,
                                   project=settings.GCP_PROJECT, location="global")
else:
    model = ChatGoogleGenerativeAI(model=settings.GEMINI_MODEL,
                                   google_api_key=settings.GOOGLE_API_KEY)

agent = create_react_agent(
    model=model,
    tools=[web_search],
    checkpointer=_memory,
    prompt=SYSTEM_PROMPT,
)


def run_agent(thread_id: str, messages: list) -> str:
    config = {"configurable": {"thread_id": thread_id}}
    response = agent.invoke({"messages": messages}, config)
    content = response["messages"][-1].content
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") == "text")


@router.get("/chat", response_class=HTMLResponse)
async def chat_page(request: Request, db: AsyncSession = Depends(get_db)):
    user_info = get_current_user_from_cookie(request)
    if not user_info:
        from fastapi.responses import RedirectResponse
        return RedirectResponse("/login", status_code=302)
    result = await db.execute(
        select(ChatSession).where(ChatSession.user_id == user_info["user_id"]).order_by(ChatSession.created_at.desc())
    )
    sessions = result.scalars().all()
    return templates.TemplateResponse(
        request,
        "chat.html",
        {"user": user_info, "sessions": sessions, "active_session": None, "messages": []},
    )


@router.get("/chat/{session_id}", response_class=HTMLResponse)
async def chat_session(request: Request, session_id: int, db: AsyncSession = Depends(get_db)):
    user_info = get_current_user_from_cookie(request)
    if not user_info:
        from fastapi.responses import RedirectResponse
        return RedirectResponse("/login", status_code=302)
    result = await db.execute(
        select(ChatSession).where(ChatSession.user_id == user_info["user_id"]).order_by(ChatSession.created_at.desc())
    )
    sessions = result.scalars().all()
    sess_result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user_info["user_id"])
    )
    active_session = sess_result.scalar_one_or_none()
    if not active_session:
        from fastapi.responses import RedirectResponse
        return RedirectResponse("/chat", status_code=302)
    msg_result = await db.execute(
        select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.id)
    )
    messages = msg_result.scalars().all()
    return templates.TemplateResponse(
        request,
        "chat.html",
        {"user": user_info, "sessions": sessions, "active_session": active_session, "messages": messages},
    )


@router.post("/api/new-session")
async def new_session(request: Request, db: AsyncSession = Depends(get_db)):
    user_info = get_current_user_from_cookie(request)
    if not user_info:
        raise HTTPException(status_code=401)
    thread_id = str(uuid.uuid4())
    session = ChatSession(user_id=user_info["user_id"], thread_id=thread_id, title="New Chat")
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return {"session_id": session.id}


@router.post("/api/chat")
async def chat_api(
    request: Request,
    session_id: int = Form(...),
    message: str = Form(...),
    image: Optional[UploadFile] = File(None),
    db: AsyncSession = Depends(get_db),
):
    user_info = get_current_user_from_cookie(request)
    if not user_info:
        raise HTTPException(status_code=401)
    sess_result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user_info["user_id"])
    )
    session = sess_result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404)

    if image and image.filename:
        img_bytes = await image.read()
        img_b64 = base64.b64encode(img_bytes).decode("utf-8")
        mime = image.content_type or "image/jpeg"
        if settings.GCS_BUCKET:
            name = f"uploads/{user_info['user_id']}/{uuid.uuid4()}"
            storage.Client().bucket(settings.GCS_BUCKET).blob(name).upload_from_string(img_bytes, content_type=mime)
        human_msg = HumanMessage(content=[
            {"type": "text", "text": message or "Analyse the image and identify ingredients. Suggest Indian recipes."},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{img_b64}"}},
        ])
        display_msg = f"📸 {message or 'Analysing fridge image...'}"
    else:
        human_msg = HumanMessage(content=message)
        display_msg = message

    user_msg_db = ChatMessage(session_id=session_id, role="user", content=display_msg)
    db.add(user_msg_db)

    msg_count_result = await db.execute(select(ChatMessage).where(ChatMessage.session_id == session_id))
    if len(msg_count_result.scalars().all()) == 0:
        session.title = message[:60] + ("…" if len(message) > 60 else "")

    await db.commit()

    try:
        reply = run_agent(session.thread_id, [human_msg])
    except Exception as e:
        reply = f"Sorry, I encountered an error: {str(e)}"

    assistant_msg_db = ChatMessage(session_id=session_id, role="assistant", content=reply)
    db.add(assistant_msg_db)
    await db.commit()
    return JSONResponse({"reply": reply})


@router.delete("/api/session/{session_id}")
async def delete_session(request: Request, session_id: int, db: AsyncSession = Depends(get_db)):
    user_info = get_current_user_from_cookie(request)
    if not user_info:
        raise HTTPException(status_code=401)
    sess_result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id, ChatSession.user_id == user_info["user_id"])
    )
    session = sess_result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404)
    await db.delete(session)
    await db.commit()
    return {"ok": True}
