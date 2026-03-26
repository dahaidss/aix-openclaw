#!/usr/bin/env python3
"""
向量记忆系统管理脚本
用法:
  python vector_memory.py deploy    - 部署服务
  python vector_memory.py import    - 导入记忆
  python vector_memory.py search <query> - 语义搜索
  python vector_memory.py status   - 检查状态
"""

import os
import sys
import subprocess
import glob
import json
from pathlib import Path

QDRANT_HOST = os.environ.get("QDRANT_HOST", "localhost")
QDRANT_PORT = int(os.environ.get("QDRANT_PORT", "6333"))
MODEL_NAME = "BAAI/bge-small-zh-v1.5"
MEMORY_DIR = Path.home() / ".openclaw/workspace/memory"

def check_services():
    """检查服务状态"""
    import requests
    
    results = []
    
    # Check Qdrant
    try:
        r = requests.get(f"http://{QDRANT_HOST}:6333/", timeout=5)
        results.append(("Qdrant", "OK" if r.status_code == 200 else f"Error {r.status_code}"))
    except Exception as e:
        results.append(("Qdrant", f"❌ {e}"))
    
    # Check Embed Server
    try:
        r = requests.post(
            f"http://{QDRANT_HOST}:5001/embed",
            json={"inputs": "test"},
            timeout=10
        )
        results.append(("Embed Server", "OK" if r.status_code == 200 else f"Error {r.status_code}"))
    except Exception as e:
        results.append(("Embed Server", f"❌ {e}"))
    
    print("=== 服务状态 ===")
    for name, status in results:
        icon = "✅" if status == "OK" else "❌"
        print(f"{icon} {name}: {status}")
    
    return all(s == "OK" for _, s in results)

def deploy():
    """部署服务"""
    server_dir = Path.home() / "memory-server"
    server_dir.mkdir(exist_ok=True)
    
    compose_file = server_dir / "docker-compose.yml"
    compose_content = """version: '3.8'
services:
  qdrant:
    image: qdrant/qdrant:v1.7.0
    container_name: qdrant
    ports:
      - "6333:6333"
      - "6334:6334"
    volumes:
      - ./data:/qdrant/storage
    restart: unless-stopped

  embed-server:
    image: ghcr.io/huggingface/text-embeddings-inference:latest
    container_name: embed-server
    ports:
      - "5001:80"
    environment:
      - MODEL_ID=BAAI/bge-small-zh-v1.5
    volumes:
      - ./models:/data
    restart: unless-stopped
"""
    compose_file.write_text(compose_content)
    print(f"Created {compose_file}")
    
    print("Starting services...")
    subprocess.run(["docker-compose", "-f", str(compose_file), "up", "-d"], cwd=server_dir)
    print("✅ 部署完成")
    print("   Qdrant: http://localhost:6333/dashboard")
    print("   Embed API: http://localhost:5001/docs")

def import_memories(agent_name: str = "main"):
    """导入记忆到向量库"""
    try:
        from qdrant_client import QdrantClient
        from sentence_transformers import SentenceTransformer
    except ImportError:
        print("❌ 请先安装依赖: pip install qdrant-client sentence-transformers")
        return
    
    print(f"正在初始化 {agent_name}_memories...")
    
    client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
    model = SentenceTransformer(MODEL_NAME)
    
    # 创建 collection
    from qdrant_client.models import Distance, VectorParams
    try:
        client.create_collection(
            collection_name=f"{agent_name}_memories",
            vectors_config=VectorParams(size=512, distance=Distance.COSINE)
        )
        print(f"Created collection: {agent_name}_memories")
    except:
        pass  # 已存在
    
    # 读取记忆文件
    if not MEMORY_DIR.exists():
        print(f"❌ 记忆目录不存在: {MEMORY_DIR}")
        return
    
    memory_files = list(MEMORY_DIR.glob("*.md"))
    if not memory_files:
        print("❌ 没有找到记忆文件")
        return
    
    print(f"找到 {len(memory_files)} 个记忆文件")
    
    points = []
    for filepath in memory_files:
        content = filepath.read_text(encoding='utf-8')
        chunks = content.split("\n## ")
        
        for i, chunk in enumerate(chunks):
            if len(chunk.strip()) < 10:
                continue
            
            vector = model.encode(chunk).tolist()
            points.append({
                "id": f"{filepath.stem}_{i}",
                "vector": vector,
                "payload": {
                    "text": chunk,
                    "source": filepath.name
                }
            })
    
    if points:
        # Use REST API directly to avoid client version issues
        import requests
        url = f"http://{QDRANT_HOST}:{QDRANT_PORT}/collections/{agent_name}_memories/points"
        data = {"points": points}
        r = requests.put(url, json=data)
        if r.status_code == 200:
            print(f"✅ 已导入 {len(points)} 个片段到 {agent_name}_memories")
        else:
            print(f"❌ 导入失败: {r.text}")
            return
        print(f"✅ 已导入 {len(points)} 个片段到 {agent_name}_memories")
    else:
        print("⚠️ 没有可导入的内容")

def search_memories(query: str, agent_name: str = "main", top_k: int = 3):
    """语义搜索"""
    try:
        from qdrant_client import QdrantClient
        from sentence_transformers import SentenceTransformer
    except ImportError:
        print("❌ 请先安装依赖: pip install qdrant-client sentence-transformers")
        return
    
    client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
    model = SentenceTransformer(MODEL_NAME)
    
    collection_name = f"{agent_name}_memories"
    
    try:
        query_vector = model.encode(query).tolist()
        results = client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=top_k
        )
        
        print(f"=== 搜索: {query} ===\n")
        for i, r in enumerate(results, 1):
            print(f"{i}. [相似度: {r.score:.3f}]")
            text = r.payload.get('text', '')[:200]
            print(f"   {text}...")
            if 'source' in r.payload:
                print(f"   (来源: {r.payload['source']})")
            print()
    except Exception as e:
        print(f"❌ 搜索失败: {e}")

def list_collections():
    """列出所有 collections"""
    try:
        from qdrant_client import QdrantClient
    except ImportError:
        print("❌ 请先安装依赖: pip install qdrant-client")
        return
    
    client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
    collections = client.get_collections().collections
    
    print("=== Collections ===")
    for c in collections:
        info = client.get_collection(c.name)
        print(f"  • {c.name}: {info.points_count} points")

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    
    cmd = sys.argv[1]
    
    if cmd == "deploy":
        deploy()
    elif cmd == "import":
        agent = sys.argv[2] if len(sys.argv) > 2 else "main"
        import_memories(agent)
    elif cmd == "search":
        query = sys.argv[2] if len(sys.argv) > 2 else "投资偏好"
        agent = sys.argv[3] if len(sys.argv) > 3 else "main"
        search_memories(query, agent)
    elif cmd == "status":
        check_services()
    elif cmd == "list":
        list_collections()
    else:
        print(f"未知命令: {cmd}")
        print(__doc__)

if __name__ == "__main__":
    main()
