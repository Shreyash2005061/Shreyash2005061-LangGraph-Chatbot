import streamlit as st 
from langgraph_backend import chatbot
from langchain_core.messages import  HumanMessage
import uuid

#  *******************************uitility function******************************

def generate_thread_id():
     thread_id = uuid.uuid4()
     return thread_id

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
     st.session_state['chat_threads'] = []

if 'thread_names' not in st.session_state:
     st.session_state['thread_names'] = {}

for thread_number, thread_id in enumerate(st.session_state['chat_threads'], start=1):
     st.session_state['thread_names'].setdefault(
          thread_id, f'Conversation {thread_number}'
     )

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
        st.session_state['thread_names'][st.session_state['thread_id']] = (
            make_conversation_title(user_input)
        )

    #first add the massage to hsitory
    st.session_state['message_history'].append({'role': 'user','content': user_input})
    with st.chat_message('user'):
        st.text(user_input)

    CONFIG = {'configurable': {'thread_id': st.session_state['thread_id'] }}

    #first add the massage to hsitory
    with st.chat_message('assistant'):

         
        ai_message = st.write_stream(
            message_chunk.content for message_chunk, metadata in chatbot.stream(
                {'messages': [HumanMessage(content=user_input)]},
                config = CONFIG,
                stream_mode= 'messages'
            )
        )
    
    
    st.session_state['message_history'].append({'role': 'assistant','content': ai_message})
    st.rerun()

