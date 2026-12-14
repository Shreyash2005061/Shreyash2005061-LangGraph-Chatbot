import importlib
import streamlit as st 
import langgraph_tool_backend as backend
from langchain_core.messages import  HumanMessage, AIMessage, ToolMessage
import uuid

if not hasattr(backend, 'retrieve_all_thread_names') or not hasattr(backend, 'save_thread_name'):
    backend = importlib.reload(backend)

chatbot = backend.chatbot
retrieve_all_threads = backend.retrieve_all_threads
retrieve_all_thread_names = backend.retrieve_all_thread_names
save_thread_name = backend.save_thread_name

#  *******************************uitility function******************************

def generate_thread_id():
     return str(uuid.uuid4())



def reset_chat():
     thread_id= generate_thread_id()
     st.session_state['thread_id'] = thread_id
     add_thread(st.session_state['thread_id'])
     st.session_state['message_history'] = []

def add_thread(thread_id):
     if thread_id not in st.session_state['chat_threads']:
          st.session_state['chat_threads'].append(thread_id)
     if thread_id not in st.session_state['thread_names']:
          thread_number = st.session_state['chat_threads'].index(thread_id) + 1
          st.session_state['thread_names'][thread_id] = f'Conversation {thread_number}'

def make_conversation_title(message):
     title = ' '.join(message.split()) or 'New Chat'
     if len(title) > 40:
          title = f'{title[:37].rstrip()}...'
     return title

def load_conversation(thread_id):
     return chatbot.get_state(
          config={'configurable': {'thread_id': thread_id}}
     ).values.get('messages', [])
     

#  *******************************session setup******************************

if  'message_history' not in st.session_state:
     st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
     st.session_state['thread_id'] = generate_thread_id()

if  'chat_threads' not in st.session_state:
     st.session_state['chat_threads'] = retrieve_all_threads()

st.session_state['thread_names'] = retrieve_all_thread_names()

for thread_number, thread_id in enumerate(st.session_state['chat_threads'], start=1):
     if thread_id not in st.session_state['thread_names']:
          messages = load_conversation(thread_id)
          first_user_message = next(
               (message.content for message in messages if isinstance(message, HumanMessage)),
               None,
          )
          if first_user_message:
               title = make_conversation_title(first_user_message)
               st.session_state['thread_names'][thread_id] = title
               save_thread_name(thread_id, title)
          else:
               st.session_state['thread_names'][thread_id] = f'Conversation {thread_number}'

add_thread(st.session_state['thread_id'])
     

# *******************************sidebar UI*********************************

st.sidebar.title('LangGrabh_chatbot')

if st.sidebar.button('New Chat'):
     reset_chat()

st.sidebar.header('My Conversations')

for thread_id in st.session_state['chat_threads'][::-1]:
    thread_name = st.session_state['thread_names'][thread_id]
    if st.sidebar.button(thread_name, key=f'conversation-{thread_id}'):
        st.session_state['thread_id'] = thread_id
        messages = load_conversation(thread_id)

        temp_messages = []

        for msg in messages:
            if isinstance(msg, HumanMessage):
                role = 'user'
            else:
                role = 'assistant'
            temp_messages.append({'role': role, 'content': msg.content})

        st.session_state['message_history'] = temp_messages


# *******************************main UI******************************


for message in st.session_state['message_history']:
     with st.chat_message(message['role']):
          st.text(message['content'])

user_input =  st.chat_input('Type here')

if user_input:

    if not st.session_state['message_history']:
        title = make_conversation_title(user_input)
        st.session_state['thread_names'][st.session_state['thread_id']] = title
        save_thread_name(st.session_state['thread_id'], title)

    #first add the massage to hsitory
    st.session_state['message_history'].append({'role': 'user','content': user_input})
    with st.chat_message('user'):
        st.text(user_input)

    CONFIG = {
         "configurable": {'thread_id': st.session_state["thread_id"] },
         "metadata": {
              "thread_id": st.session_state["thread_id"]
         },
     }

    # Assistant streaming block
    with st.chat_message("assistant"):
        # Use a mutable holder so the generator can set/modify it
        status_holder = {"box": None}

        def ai_only_stream():
            for message_chunk, metadata in chatbot.stream(
                {"messages": [HumanMessage(content=user_input)]},
                config=CONFIG,
                stream_mode="messages",
            ):
                # Lazily create & update the SAME status container when any tool runs
                if isinstance(message_chunk, ToolMessage):
                    tool_name = getattr(message_chunk, "name", "tool")
                    if status_holder["box"] is None:
                        status_holder["box"] = st.status(
                            f"🔧 Using `{tool_name}` …", expanded=True
                        )
                    else:
                        status_holder["box"].update(
                            label=f"🔧 Using `{tool_name}` …",
                            state="running",
                            expanded=True,
                        )

                # Stream ONLY assistant tokens
                if isinstance(message_chunk, AIMessage):
                    yield message_chunk.content

        ai_message = st.write_stream(ai_only_stream())

        # Finalize only if a tool was actually used
        if status_holder["box"] is not None:
            status_holder["box"].update(
                label="✅ Tool finished", state="complete", expanded=False
            )

    # Save assistant message
    st.session_state["message_history"].append(
        {"role": "assistant", "content": ai_message}
    )
    st.rerun()
