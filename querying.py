# querying.py
from langchain_core.documents import Document
from langchain_community.retrievers import BM25Retriever  # only for type hints


def query(hybrid_ret, question: str) -> list[Document]:
    """Question → top-k chunks. Uses the pre-built hybrid retriever."""
    return hybrid_ret.invoke(question)


def format_results(docs: list[Document]) -> list[dict]:
    """Optional: turn Documents into plain dicts for an API/UI."""
    return [
        {
            "id_chunk": d.metadata.get("id_chunk"),
            "page": d.metadata.get("page"),
            "text": d.page_content,
        }
        for d in docs
    ]
