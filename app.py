import os
import streamlit as st
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.cross_encoders import HuggingFaceCrossEncoder

from auth import login_page
from indexing import trust_the_process
from register import register_page
from querying import v_store, load_docs, build_hybrid, query,rerank

from db import get_conn


@st.cache_resource
def get_embed():
    EMBEDDING = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    return EMBEDDING

def building_ret(embedding, collection):
    vdb = v_store(embedding, collection)
    docs = load_docs(vdb)
    if not docs:
        return None
    return rerank(build_hybrid(vdb, docs), get_cross_encoder())

@st.cache_resource
def get_cross_encoder():
    return HuggingFaceCrossEncoder(model_name="BAAI/bge-reranker-base")

def recall_page():

    EMBEDDING=get_embed()
    st.title("RECALL")
    if "user_id" not in st.session_state:
        st.session_state["user_id"] = None
    if "activate_convo_id" not in st.session_state:
        st.session_state["activate_convo_id"] = None
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "indexed" not in st.session_state:
        st.session_state.indexed = set()


    if "GROQ_API_KEY" in st.secrets and "GROQ_API_KEY" not in os.environ:
        os.environ["GROQ_API_KEY"] = st.secrets["GROQ_API_KEY"]

    llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0)

    rewrite_prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Rewrite the user's last message as a standalone question, using the chat history "
            "to resolve references like 'that' or 'the thing'. "
            "Keep the original language. If it is already standalone, return it unchanged. "
            "Return only the question, nothing else.",
        ),
        MessagesPlaceholder("history"),
        ("user", "{question}"),
    ])
    rewriter = rewrite_prompt | llm | StrOutputParser()

    qa_prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a study assistant.\n"
            "- For questions about the documents, answer using only the Context below.\n"
            "- For questions about the conversation itself (what was said or asked earlier), "
            "use the chat history, not the Context.\n"
            "- If you can't find the answer in the right source, say you don't know.\n\n"
            "Context:\n{context}",
        ),
        MessagesPlaceholder("history"),
        ("user", "{question}"),
    ])
    chain = qa_prompt | llm | StrOutputParser()

    for msg in st.session_state.messages:
        with st.chat_message(msg['role']):
            st.markdown(msg['content'])

    user_input = st.chat_input("", accept_file=True, file_type=["pdf"])

    collection = f"user_{st.session_state['user_id']}"
    if st.session_state.get("retriever_for") != collection:
        st.session_state["retriever"] = building_ret(EMBEDDING, collection)
        st.session_state["retriever_for"] = collection
    if user_input:
        id_usr = st.session_state.get("user_id")
        convo_id = st.session_state.get("activate_convo_id")


        uploaded_file=user_input.files[0] if user_input.files else None

        sources_val=uploaded_file.name if uploaded_file  else None

        # 1) index a new PDF
        if uploaded_file is not None and uploaded_file.name not in st.session_state.indexed:
            with st.spinner('processing'):

                chunks=trust_the_process(uploaded_file,collection,EMBEDDING)
                st.session_state["retriever"]=building_ret(EMBEDDING,collection)

            st.session_state.indexed.add(uploaded_file.name)


        #storing conversion subject to to get id_convo to later use for fetching messages
        if id_usr is not None:
            with get_conn() as conn:
                with conn.cursor() as curr:
                    if st.session_state['activate_convo_id'] is None:
                        curr.execute('''insert into conversation(id_usr,subject)values(%s,%s) returning id_convo''',
                                    (id_usr,'new chat'),
                        )
                        row=curr.fetchone()
                        if row is not None:
                            st.session_state['activate_convo_id']=row[0]
                    convo_id=st.session_state['activate_convo_id']
                    if user_input.text:
                        #now for messages to be stored
                        curr.execute('''insert into messages(id_convo,role,content,model,sources) values (%s,%s,%s,%s,%s) RETURNING content''',
                                    (convo_id,'user',user_input.text,llm.model_name,sources_val),
                                    )

        # 2) answer a question
        if user_input.text:


            st.session_state.messages.append({"role": "user", "content": user_input.text})
            with st.chat_message("user"):
                st.markdown(user_input.text)

            retriever=st.session_state.get("retriever")
            if retriever is None:
                answer="please upload a pdf first"
            else:
                standalone = rewriter.invoke({
                    "history": st.session_state.messages[:-1],
                    "question": user_input.text,
                })
                docs = query(retriever,standalone)
                context = "\n\n".join(d.page_content for d in docs)
                answer = chain.invoke({
                    "context": context,
                    "history": st.session_state.messages[:-1],
                    "question": user_input.text,
                })

            st.session_state.messages.append({"role": "assistant", "content": answer})
            with st.chat_message("assistant"):
                st.markdown(answer)
            if id_usr is not None and convo_id is not None:
                with get_conn()as conn:
                    with conn.cursor() as curr:
                        curr.execute(
                            '''INSERT INTO messages (id_convo,role,content,model,sources)VALUES(%s,%s,%s,%s,%s)''',
                                (convo_id,'assistant',answer,llm.model_name,sources_val),
                                )


    with st.sidebar:
        st.subheader("Chats")

        if st.button("New chat", key="btn_new_chat", type="primary", width="stretch"):
            st.session_state["activate_convo_id"] = None
            st.session_state.messages = []
            st.rerun()

        st.divider()

        id_usr = st.session_state.get("user_id")
        convos=[]
        if id_usr is not None:
            with get_conn() as conn:
                with conn.cursor() as curr:
                    curr.execute(
                        """
                        SELECT c.id_convo, c.subject, (
                            SELECT m.content
                            FROM messages m
                            WHERE m.id_convo = c.id_convo AND m.role = 'user'
                            ORDER BY m.id_msg ASC
                            LIMIT 1
                        ) AS first_prompt
                        FROM conversation c
                        WHERE c.id_usr = %s
                        ORDER BY c.id_convo DESC
                        """,
                        (id_usr,),
                    )
                    convos = curr.fetchall()

        active_id = st.session_state.get("activate_convo_id")

        for convo_id, subject, first_prompt in convos:
            if subject and subject.strip().lower() != "new chat":
                label = subject.strip()
            elif first_prompt:
                label = first_prompt.strip().replace("\n", " ")[:32]
            else:
                label = f"Chat #{convo_id}"

            if active_id == convo_id:
                label = f"▸ {label}"

            if st.button(
                label,
                key=f"convo_{convo_id}",
                type="tertiary",
                width="stretch",
            ):
                st.session_state["activate_convo_id"] = convo_id
                with get_conn() as conn:
                    with conn.cursor() as curr:
                        curr.execute(
                            """
                            SELECT role, content
                            FROM messages
                            WHERE id_convo = %s
                            ORDER BY id_msg ASC
                            """,
                            (convo_id,),
                        )
                        rows = curr.fetchall()

                st.session_state.messages = [
                    {"role": role, "content": content} for role, content in rows
                ]
                st.rerun()



def main():
    st.session_state.pop("runpage", None)

    if "page" not in st.session_state:
        st.session_state.page = "login"

    if st.session_state.page == "login":
        login_page()
    elif st.session_state.page == "register":
        register_page()
    elif st.session_state.page == "recall":
        recall_page()


if __name__ == "__main__":
    main()
