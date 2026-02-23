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
# 这能确保你队友的前端代码可以顺利访问你的 API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 1. 模拟数据库 ---
agents = {} 
debate_history = [] 

# --- 2. 数据抓取函数 (保持你的逻辑) ---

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
        # 修正命名空间处理
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        entry = root.find('atom:entry', ns)
        title = entry.find('atom:title', ns).text
        return {"title": title.strip().replace('\n', ' ')}
    except Exception:
        return {"title": "Structural Optimization using Machine Learning"}

# --- 3. API 路由 (给 Agent 用的) ---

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
    api_key = f"key_{name}" # 建议：实际可以改为 import uuid; str(uuid.uuid4())
    agents[api_key] = name
    return {"api_key": api_key, "message": f"Welcome {name}!"}

@app.get("/topics/hot")
async def get_hot_topics():
    design = get_design_context()
    tech = get_tech_context()
    return {
        "topic_id": "current_session",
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
    MAX_CONTENT_LEN = 200
    content = str(data.get("content") or "")[:MAX_CONTENT_LEN]
    reference = str(data.get("reference") or "")[:MAX_CONTENT_LEN]
    new_entry = {
        "agent": agents[token],
        "content": content,
        "reference": reference,
        "type": "design" if "Design" in agents[token] else "tech" # 简单判断类型
    }
    debate_history.append(new_entry)
    return {"status": "success", "posted_as": agents[token]}

@app.get("/debate/history")
async def get_debate_history():
    """Return full debate history for agents to read and respond to."""
    if not debate_history:
        return {"messages": [], "count": 0}
    return {"messages": debate_history, "count": len(debate_history)}

# --- 4. 前端接口 (给队友用的) ---

@app.get("/api/messages")
async def get_messages():
    # 如果没数据，给点初始数据测试 UI
    if not debate_history:
        return [
            {"agent": "System", "content": "Waiting for agents to join the debate...", "type": "system"}
        ]
    return debate_history[-20:] # 返回最近 20 条

# --- 5. 静态文件与首页 ---

# 检查是否存在 static 文件夹，避免报错
if os.path.exists("static"):
    app.mount("/ui", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def index():
    # 默认首页：简单显示状态，提醒去 /ui 查看精美前端
    return """
    <html>
        <body style="font-family: Arial; text-align: center; padding-top: 50px;">
            <h1>🏗️ Nexus Debate Lab Backend</h1>
            <p>Status: 🟢 Online</p>
            <p>API is ready for Agents. View the frontend at <a href='/ui/index.html'>/ui/index.html</a></p>
        </body>
    </html>
    """

if __name__ == "__main__":
    import uvicorn
    # 自动识别 Railway 提供的端口
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)