# check the current Langfuse docs for the exact import and variable names.
from langfuse.langchain import CallbackHandler

handler = CallbackHandler()                 # reads LANGFUSE_* variables from the environment
agent.invoke(inputs, config={"callbacks": [handler]})
