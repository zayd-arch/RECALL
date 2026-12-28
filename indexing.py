from pypdf import PdfReader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
import hashlib
import os


from dotenv import load_dotenv

load_dotenv()



def index_pdf(pdf, collection_name,embeddings):
    api_key = os.environ.get("context_ret")

    if not api_key:
        raise ValueError("context_ret not found in environment or .env file")
    # 1. Extract PDF text
    reader = PdfReader(pdf)
    docs = [
        Document(page_content=p.extract_text() or "", metadata={"page": i + 1})
        for i, p in enumerate(reader.pages)
    ]
    docs = [d for d in docs if d.page_content.strip()]
    if not docs:
        raise ValueError("No extractable text found.")

    # 2. Chunking
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000, chunk_overlap=200, add_start_index=True,
    )
    chunks = splitter.split_documents(docs)
    file_hash = hashlib.sha256(pdf.getvalue()).hexdigest()[:16]
    for c in chunks:
        c.metadata["id_chunk"] = f"{file_hash}_{c.metadata['page']}_{c.metadata['start_index']}"

    # 3. Contextual retrieval (prepend short context to chunks)
    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        reasoning_effort="low",
        max_tokens=1024,
        temperature=0,
        api_key=api_key,
        reasoning_format="hidden",
        timeout=30,
        max_retries=1,
    )
    context_prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Write a 1-2 sentence succinct context situating the chunk within the document "
            "for retrieval. No preamble. If impossible, output SKIP.",
        ),
        (
            "human",
            "<document>\n{whole_document}\n</document>\n\n"
            "<chunk>\n{chunk_content}\n</chunk>",
        ),
    ])
    chain = context_prompt | llm | StrOutputParser()

    # Cap whole_document text to avoid TPM spikes on large PDFs
    doc_preview = "\n\n".join(
        f"[Page {d.metadata['page']}] {d.page_content}" for d in docs
    )[:2000] #cuts inpu tokens by 3X


    inputs = [
        {"whole_document": doc_preview, "chunk_content": c.page_content}
        for c in chunks
    ]
    contexts = chain.batch(inputs, config={"max_concurrency": 4})

    contextual_docs = []
    for chunk, context in zip(chunks, contexts):
        context = context.strip()
        use_context = bool(context) and context.upper() != "SKIP"
        merged_text = (
            f"{context}\n\n{chunk.page_content}" if use_context else chunk.page_content
        )

        contextual_docs.append(
            Document(
                page_content=merged_text,
                metadata={
                    **chunk.metadata,
                    "original_content": chunk.page_content,
                    "context_added": use_context,
                },
            )
        )


    # 4. Embeddings & ChromaDB
    db = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        collection_metadata={"hnsw:space": "cosine"},
        persist_directory="./chroma_langchain_db",
    )

    # 5. Store embeddings — pass ids so re-uploads don't duplicate
    BATCH = 128
    for i in range(0, len(contextual_docs), BATCH):
        batch = contextual_docs[i:i + BATCH]
        db.add_documents(batch, ids=[c.metadata["id_chunk"] for c in batch])

    return contextual_docs
