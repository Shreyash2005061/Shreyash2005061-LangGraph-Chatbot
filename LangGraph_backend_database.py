import sqlite3

from dotenv import load_dotenv

load_dotenv()

from langgraph.graph import StateGraph,START,END
# from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama 
from langchain_core.messages import BaseMessage,HumanMessage
# from dotenv import load_dotenv
from typing import  TypedDict, Annotated
from pydantic import BaseModel,Field
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages


llm = ChatOllama(
    model="qwen2.5:latest"
)


class Chatstate(TypedDict):

    messages : Annotated[list[BaseMessage],add_messages]

def chat_node(state: Chatstate):
    messages = state["messages"]
    response = llm.invoke(messages)
    return {"messages": [response]}

conn = sqlite3.connect(database='chatbot.db', check_same_thread=False)
#checkpointer
checkpointer = SqliteSaver(conn=conn)
conn.execute(
    '''
    CREATE TABLE IF NOT EXISTS chat_thread_names (
        thread_id TEXT PRIMARY KEY,
        name TEXT NOT NULL
    )
    '''
)
conn.commit()

graph = StateGraph(Chatstate)
#add node 
graph.add_node('chat_node',chat_node)

#add edge
graph.add_edge(START,'chat_node')
graph.add_edge('chat_node',END)

chatbot = graph.compile(checkpointer=checkpointer)


def retrive_all_threads():
    all_threads = set()
    for checkpoint in checkpointer.list(None):
        all_threads.add(checkpoint.config['configurable']['thread_id'])

    return list(all_threads)


def retrieve_all_thread_names():
    rows = conn.execute('SELECT thread_id, name FROM chat_thread_names').fetchall()
    return {thread_id: name for thread_id, name in rows}


def save_thread_name(thread_id, name):
    conn.execute(
        '''
        INSERT INTO chat_thread_names (thread_id, name)
        VALUES (?, ?)
        ON CONFLICT(thread_id) DO UPDATE SET name = excluded.name
        ''',
        (str(thread_id), name),
    )
    conn.commit()
