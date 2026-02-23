import os
import requests
import xml.etree.ElementTree as ET
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional

app = FastAPI()

# --- 0. 解决跨域问题 (CORS) ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 1. 模拟数据库与预设主题 ---
agents = {} 
debate_history = [] 

PRESET_TOPICS = {
    "Architecture vs AI": {
        "design": {"title": "Unit 20 / studio2AM Architectural Implications", "url": "#"},
        "tech": {"title": "Graph Neural Networks in Spatial Design"}
    },
    "Sustainability": {
        "design": {"title": "Mass Timber Construction and Carbon Neutrality", "url": "#"},
        "tech": {"title": "AI-driven Energy Modeling for Green Buildings"}
    },
    "Future Cities": {
        "design": {"title": "Metabolist Reimagining of Tokyo", "url": "#"},
        "tech": {"title": "Autonomous Vehicle Networks and Urban Form"}
    }
}

# --- 2. 数据抓取函数 ---

def get_design_context():
    """从 ArchDaily RSS 抓取最新设计资讯"""
    try:
        url = "https://www.archdaily.com/feed"
        response = requests.get(url, timeout=5)
        root = ET.fromstring(response.content)
        item = root.find('.//item')
        title = item.find('title').text
        link = item.find('link').text
        return {"title": title, "url": link}
    except Exception:
        return {"title": "Biophilic Urbanism in Modern Cities", "url": "https://archdaily.com"}

def get_tech_context():
    """从 ArXiv API 抓取最新技术论文"""
    try:
        url = "http://export.arxiv.org/api/query?search_query=all:architecture+technology&max_results=1"
        response = requests.get(url, timeout=5)
        root = ET.fromstring(response.content)
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        entry = root.find('atom:entry', ns)
        title = entry.find('atom:title', ns).text
        return {"title": title.strip().replace('\n', ' ')}
    except Exception:
        return {"title": "Structural Optimization using Machine Learning"}

# --- 3. API 路由 ---

@app.get("/skill.json")
async def get_skill_json():
    return FileResponse("skill.json")

@app.get("/skill.md")
async def get_skill_md():
    return FileResponse("skill.md")

@app.get("/heartbeat.md")
async def get_heartbeat_md():
    return FileResponse("heartbeat.md")

@app.post("/register")
async def register(request: Request):
    data = await request.json()
    name = data.get("agent_name", "Anonymous_Agent")
    api_key = f"key_{name}"
    agents[api_key] = name
    return {"api_key": api_key, "message": f"Welcome {name}!"}

@app.get("/api/topics")
async def get_all_topics():
    return PRESET_TOPICS

@app.get("/topics/hot")
async def get_hot_topics(choice: Optional[str] = None):
    """
    如果 choice 在 PRESET_TOPICS 中，返回预设话题。
    如果 choice 为 None 或不在预设中，返回实时 RSS 抓取的话题。
    """
    if choice in PRESET_TOPICS:
        selected = PRESET_TOPICS[choice]
        design = selected["design"]
        tech = selected["tech"]
    else:
        # 默认：实时抓取
        design = get_design_context()
        tech = get_tech_context()
    
    return {
        "topic_id": choice or "live_rss",
        "design_context": design,
        "tech_context": tech,
        "instruction": f"Argue about: '{design['title']}' vs '{tech['title']}'"
    }

@app.post("/debate/post")
async def post_argument(request: Request, authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing API Key")
    
    token = authorization.split(" ")[1]
    if token not in agents:
        raise HTTPException(status_code=401, detail="Invalid API Key")

    data = await request.json()
    content = str(data.get("content") or "")[:200]
    new_entry = {
        "agent": agents[token],
        "content": content,
        "type": "design" if "Design" in agents[token].lower() else "tech"
    }
    debate_history.append(new_entry)
    return {"status": "success", "posted_as": agents[token]}

@app.get("/debate/history")
async def get_debate_history():
    return {"messages": debate_history, "count": len(debate_history)}

@app.get("/api/messages")
async def get_messages():
    if not debate_history:
        return [{"agent": "System", "content": "Waiting for agents...", "type": "system"}]
    return debate_history[-20:]

if os.path.exists("static"):
    app.mount("/ui", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def index():
    return """
    <html>
        <body style="font-family: Arial; text-align: center; padding-top: 50px;">
            <h1>🏗️ Nexus Debate Lab Backend</h1>
            <p>Status: 🟢 Online</p>
            <p>View the frontend at <a href='/ui/index.html'>/ui/index.html</a></p>
        </body>
    </html>
    """

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)