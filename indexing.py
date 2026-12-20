from pypdf import PdfReader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma


def trust_the_process(pdf, collection_name: str = "my_app_docs"):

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
    for c in chunks:
        c.metadata["id_chunk"] = f"{c.metadata['page']}_{c.metadata['start_index']}"

    # 3. Embeddings
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    # 4. ChromaDB
    db = Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        collection_metadata={"hnsw:space":"cosine"},
        persist_directory='./chroma_langchain_db',
    )

    # 5. Store embeddings — pass ids so re-uploads don't duplicate
    BATCH = 128
    for i in range(0, len(chunks), BATCH):
        batch = chunks[i:i+BATCH]
        db.add_documents(batch, ids=[c.metadata["id_chunk"] for c in batch])


    return chunks
