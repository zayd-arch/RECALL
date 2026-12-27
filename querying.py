
from langchain_core.documents import Document
from langchain_community.retrievers import BM25Retriever
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_classic.retrievers import EnsembleRetriever
from langchain_classic.retrievers.document_compressors import CrossEncoderReranker
from langchain_community.cross_encoders import HuggingFaceCrossEncoder
from langchain_classic.retrievers.contextual_compression import ContextualCompressionRetriever



def load_docs(vdb:Chroma)->list[Document]:
    raw =vdb.get(include=["documents","metadatas"])
    return [Document(page_content=t,metadata=m or {})
            for t,m in zip(raw["documents"],raw["metadatas"])
            ]


def build_hybrid(vdb:Chroma,docs:list[Document])->EnsembleRetriever:
    bm25_ret=BM25Retriever.from_documents(docs,k=6)
    return EnsembleRetriever(
        retrievers=[vdb.as_retriever(search_kwargs={'k':6}),bm25_ret],
        weights=[0.6,0.4],
    )

def rerank(hybrid_ret:EnsembleRetriever,cross_encoder,top_n=3) -> ContextualCompressionRetriever:
    compression_retriever=ContextualCompressionRetriever(
        base_compressor=CrossEncoderReranker(model=cross_encoder,top_n=top_n),
        base_retriever=hybrid_ret,
    )
    return compression_retriever

def query(ret, question: str) -> list[Document]:

    return ret.invoke(question)


def format_results(docs: list[Document]) -> list[dict]:
    return [
        {
            "id_chunk" : d.metadata.get("id_chunk"),
            "page": d.metadata.get("page"),
            "text": d.page_content,
        }
        for d in docs
    ]

def v_store(embedding,collection_name):
    vector_store=Chroma(
        collection_name=collection_name,
        embedding_function=embedding,
        persist_directory='./chroma_langchain_db',
        collection_metadata={"hnsw:space":"cosine"},
    )
    return vector_store

