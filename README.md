## zhiM-backend（FastAPI）

### 运行环境
- Python：建议 3.9+（你当前机器是 3.8.1，也可以先跑通骨架，但后续依赖可能要求更高版本）

### 本地启动
在 `zhiM-backend` 目录下：

```bash
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

启动后：
- API 文档：`http://localhost:8000/docs`
- 健康检查：`GET /health`

### 目录结构
- `app/main.py`：FastAPI 入口、路由注册、CORS
- `app/api/*.py`：各业务模块接口（知识点、练习、错题、答疑等）
- `app/schemas/*.py`：Pydantic 入参/出参模型

