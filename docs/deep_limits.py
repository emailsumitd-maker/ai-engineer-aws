# bound a deep agent the same way as any agent (Chapter 10).
from langchain.agents.middleware import ModelCallLimitMiddleware, ToolCallLimitMiddleware

middleware = [ModelCallLimitMiddleware(run_limit=40), ToolCallLimitMiddleware(run_limit=60)]
# agent = create_deep_agent(..., middleware=[TodoListMiddleware(), *middleware])
