---
name: vector-memory
description: |
  向量记忆系统部署与管理。用于：(1) 部署 Qdrant 向量数据库 + 嵌入服务
  (2) 配置双写机制（向量库+文件兜底）
  (3) 语义搜索记忆
  (4) 管理备份
  触发条件：用户提到向量记忆、语义搜索、Qdrant、记忆导入、语义检索
---

# Vector Memory - 向量记忆系统

## 快速开始

### 部署服务

```bash
# 1. 创建工作目录
mkdir -p ~/memory-server && cd ~/memory-server

# 2. 创建 docker-compose.yml
cat > docker-compose.yml << 'EOF'
version: '3.8'
services:
  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
      - "6334:6334"
    volumes:
      - ./data:/qdrant/storage

  embed-server:
    image: ghcr.io/huggingface/text-embeddings-inference:latest
    ports:
      - "5001:80"
    environment:
      - MODEL_ID=BAAI/bge-small-zh-v1.5
EOF

# 3. 启动服务
docker-compose up -d
```

### 验证服务

```bash
# 检查 Qdrant
curl http://localhost:6333/collections

# 测试嵌入
curl -X POST http://localhost:5001/embed \
  -H "Content-Type: application/json" \
  -d '{"inputs":"测试文本"}'
```

## 核心概念

### 双写机制

- **写入**: 同时写 Qdrant（主）+ 文件（兜底），至少一个成功
- **读取**: 优先 Qdrant（语义搜索），失败则回退文件

### Agent 隔离

每个 Agent 独立 collection：
- `main_memories`
- `coder_memories`
- `finance_expert_memories`

## 常用操作

### 导入记忆到向量库

```python
import qdrant_client
from sentence_transformers import SentenceTransformer

# 初始化
client = qdrant_client.QdrantClient(host="localhost", port=6333)
model = SentenceTransformer("BAAI/bge-small-zh-v1.5")

# 读取记忆文件
with open("memory/2026-03-17.md") as f:
    content = f.read()

# 分段（按标题或段落）
chunks = content.split("\n## ")

# 批量写入
for i, chunk in enumerate(chunks):
    vectors = model.encode(chunk)
    client.upsert(
        collection_name="main_memories",
        points=[{
            "id": i,
            "vector": vectors.tolist(),
            "payload": {"text": chunk}
        }]
    )
```

### 语义搜索

```python
# 查询
query_vector = model.encode("用户投资偏好")
results = client.search(
    collection_name="main_memories",
    query_vector=query_vector.tolist(),
    limit=3
)

# 返回结果
for r in results:
    print(r.payload["text"])
```

## 备份策略

| 类型 | 频率 | 命令 |
|------|------|------|
| 日备份 | 每天 3:00 | `tar -czf memory_$(date +%Y%m%d).tar.gz memory/` |
| 周备份 | 每周日 | `tar -czf memory_w$(date +%Y%W).tar.gz memory/` |
| Qdrant | 每日 | `docker stop qdrant && tar -czf qdrant_data.tar.gz data/` |

## 故障排查

| 问题 | 解决方案 |
|------|---------|
| 端口冲突 | 修改 docker-compose.yml 端口映射 |
| 搜索无结果 | 检查是否已导入记忆 |
| 响应慢 | 首次启动需加载模型（5-10分钟） |
| 服务挂掉 | `cd ~/memory-server && docker-compose restart` |

## 相关文档

- [Qdrant 文档](https://qdrant.tech/documentation/)
- [BGE 模型](https://huggingface.co/BAAI/bge-small-zh-v1.5)
