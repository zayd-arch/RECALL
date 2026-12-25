
from langchain_core.documents import Document
from langchain_community.retrievers import BM25Retriever
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_classic.retrievers import EnsembleRetriever
from langchain_classic.retrievers.document_compressors import CrossEncoderReranker
from langchain_community.cross_encoders import HuggingFaceCrossEncoder
from langchain_classic.retrievers.contextual_compression import ContextualCompressionRetriever

embedding=HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")


def load_docs(vdb:Chroma)->list[Document]:
    raw =vdb.get(include=["documents","metadatas"])
    return [Document(page_content=t,metadata=m or {})
            for t,m in zip(raw["documents"],raw["metadatas"])
            ]


def build_hybrid(vdb:Chroma,docs:list[Document])->EnsembleRetriever:
    bm25_ret=BM25Retriever.from_documents(docs,k=10)
    return EnsembleRetriever(
        retrievers=[vdb.as_retriever(search_kwargs={'k':10}),bm25_ret],
        weights=[0.6,0.4],
    )

def rerank(hybrid_ret:EnsembleRetriever,model_name:str="BAAI/bge-reranker-v2-m3",top_n=5) -> ContextualCompressionRetriever:
    cross_encoder=HuggingFaceCrossEncoder(model_name=model_name)
    reranker=CrossEncoderReranker(model=cross_encoder,top_n=top_n)
    compression_retriever=ContextualCompressionRetriever(
        base_compressor=reranker,
        base_retriever=hybrid_ret,
    )
    return compression_retriever

def query(hybrid_ret, question: str) -> list[Document]:

    return hybrid_ret.invoke(question)


def format_results(docs: list[Document]) -> list[dict]:
    return [
        {
            "id_chunk" : d.metadata.get("id_chunk"),
            "page": d.metadata.get("page"),
            "text": d.page_content,
        }
        for d in docs
    ]

def v_store(embedding):
    vector_store=Chroma(
        collection_name="my_app_docs",
        embedding_function=embedding,
        persist_directory='./chroma_langchain_db',
        collection_metadata={"hnsw:space":"cosine"},
    )
    return vector_store

