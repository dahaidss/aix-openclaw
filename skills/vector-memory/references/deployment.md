# 向量记忆系统 - 部署脚本参考

## 完整部署脚本

### 1. 一键部署

```bash
#!/bin/bash
set -e

echo "=== 向量记忆系统部署 ==="

# 创建目录
mkdir -p ~/memory-server/data

# 创建 docker-compose
cat > ~/memory-server/docker-compose.yml << 'EOF'
version: '3.8'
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
EOF

cd ~/memory-server
docker-compose up -d

echo "等待服务启动..."
sleep 30

# 验证
echo "=== 验证服务 ==="
curl -s http://localhost:6333/collections | python3 -m json.tool
curl -s -X POST http://localhost:5001/embed \
  -H "Content-Type: application/json" \
  -d '{"inputs":"hello"}' | python3 -m json.tool

echo "=== 部署完成 ==="
echo "Qdrant: http://localhost:6333/dashboard"
echo "Embed: http://localhost:5001/docs"
```

### 2. Python 客户端库安装

```bash
pip install qdrant-client sentence-transformers
```

### 3. 记忆导入脚本

```python
#!/usr/bin/env python3
"""记忆导入工具"""

import os
import glob
import qdrant_client
from sentence_transformers import SentenceTransformer

QDRANT_HOST = "localhost"
QDRANT_PORT = 6333
MODEL_NAME = "BAAI/bge-small-zh-v1.5"
MEMORY_DIR = "/Users/muze/.openclaw/workspace/memory"

def init_collection(client, name: str):
    """初始化 collection"""
    from qdrant_client.models import Distance, VectorParams
    
    collections = client.get_collections().collections
    if not any(c.name == name for c in collections):
        client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=512, distance=Distance.COSINE)
        )
        print(f"Created collection: {name}")

def import_memories(agent_name: str = "main"):
    """导入记忆"""
    client = qdrant_client.QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
    model = SentenceTransformer(MODEL_NAME)
    
    collection_name = f"{agent_name}_memories"
    init_collection(client, collection_name)
    
    # 读取所有记忆文件
    memory_files = glob.glob(f"{MEMORY_DIR}/*.md")
    
    points = []
    for filepath in memory_files:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 按段落分割
        chunks = content.split("\n\n")
        for i, chunk in enumerate(chunks):
            if len(chunk.strip()) < 10:
                continue
            
            vector = model.encode(chunk).tolist()
            points.append({
                "id": f"{os.path.basename(filepath)}_{i}".replace('.md', ''),
                "vector": vector,
                "payload": {
                    "text": chunk,
                    "source": os.path.basename(filepath)
                }
            })
    
    if points:
        client.upsert(collection_name=collection_name, points=points)
        print(f"Imported {len(points)} chunks to {collection_name}")

if __name__ == "__main__":
    import sys
    agent = sys.argv[1] if len(sys.argv) > 1 else "main"
    import_memories(agent)
```

### 4. 语义搜索脚本

```python
#!/usr/bin/env python3
"""语义搜索工具"""

import qdrant_client
from sentence_transformers import SentenceTransformer

QDRANT_HOST = "localhost"
QDRANT_PORT = 6333
MODEL_NAME = "BAAI/bge-small-zh-v1.5"

def search_memories(query: str, agent_name: str = "main", top_k: int = 5):
    """语义搜索"""
    client = qdrant_client.QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)
    model = SentenceTransformer(MODEL_NAME)
    
    collection_name = f"{agent_name}_memories"
    query_vector = model.encode(query).tolist()
    
    results = client.search(
        collection_name=collection_name,
        query_vector=query_vector,
        limit=top_k
    )
    
    print(f"=== 搜索: {query} ===\n")
    for i, r in enumerate(results, 1):
        print(f"{i}. [Score: {r.score:.3f}]")
        print(f"   {r.payload['text'][:200]}...")
        if 'source' in r.payload:
            print(f"   (来源: {r.payload['source']})")
        print()

if __name__ == "__main__":
    import sys
    query = sys.argv[1] if len(sys.argv) > 1 else "投资偏好"
    agent = sys.argv[2] if len(sys.argv) > 2 else "main"
    search_memories(query, agent)
```

### 5. 备份脚本

```bash
#!/bin/bash
# 备份脚本 - 放入 crontab

BACKUP_DIR="$HOME/memory-backups"
MEMORY_DIR="$HOME/.openclaw/workspace/memory"
QDRANT_DIR="$HOME/memory-server/data"

mkdir -p "$BACKUP_DIR"/{daily,weekly,monthly}

# 日备份 (每天 3:00)
0 3 * * * tar -czf "$BACKUP_DIR/daily/memory_$(date +\%Y\%m\%d).tar.gz" -C "$HOME/.openclaw/workspace" memory/

# 周备份 (每周日 3:30)
0 3 * * 0 tar -czf "$BACKUP_DIR/weekly/memory_w$(date +\%Y\%W).tar.gz" -C "$HOME/.openclaw/workspace" memory/

# 月备份 (每月1日 4:00)
0 4 1 * * tar -czf "$BACKUP_DIR/monthly/memory_m$(date +\%Y\%m).tar.gz" -C "$HOME/.openclaw/workspace" memory/

# Qdrant 数据备份 (每周日)
0 3 * * 0 docker exec qdrant tar -czf /qdrant/storage/backup.tar.gz -C /qdrant/storage . && \
  docker cp qdrant:/qdrant/storage/backup.tar.gz "$BACKUP_DIR/weekly/qdrant_$(date +\%Y\%W).tar.gz"
```

## Docker 命令速查

```bash
# 启动/停止
docker-compose -f ~/memory-server/docker-compose.yml start
docker-compose -f ~/memory-server/docker-compose.yml stop

# 查看日志
docker-compose -f ~/memory-server/docker-compose.yml logs -f

# 重启
docker-compose -f ~/memory-server/docker-compose.yml restart

# 进入容器
docker exec -it qdrant /bin/bash
docker exec -it embed-server /bin/bash
```
