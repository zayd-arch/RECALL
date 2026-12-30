import json
from datasets import load_dataset
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.retrievers.pinecone_hybrid_search import hash_text
from langchain_community.cross_encoders import HuggingFaceCrossEncoder
from querying import build_hybrid, v_store, query,rerank

NUM_QUESTIONS = 100   # raise this once it works

# load data
ds = load_dataset("DigiGreen/human_curated_qa_dataset", split='train')
docs = [Document(page_content=d, metadata={'crop_name': m})
        for d, m in zip(ds['answer'], ds['crop_name'])]
encoder=HuggingFaceCrossEncoder(model_name="BAAI/bge-reranker-base")
# index the answersi
embedding = HuggingFaceEmbeddings(model_name='all-MiniLM-L6-v2')
vdb = v_store(embedding, 'eval_collection')
retriever = build_hybrid(vdb, docs)
reranker=rerank(retriever,encoder)
# find the rank of the correct answer for each question
ranks = []
for i in range(NUM_QUESTIONS):
    results = query(reranker, ds['question'][i])   # best first
    hashed_results = [hash_text(doc.page_content) for doc in results]
    gold = hash_text(ds['answer'][i])

    if gold in hashed_results:
        ranks.append(hashed_results.index(gold) + 1)
    else:
        ranks.append(None)                          # not found

# metrics
def hitratek(ranks, k):
    hits = [r for r in ranks if r is not None and r <= k]
    return len(hits) / len(ranks)

def mrrk(ranks, k):
    total = sum(1 / r for r in ranks if r is not None and r <= k)
    return total / len(ranks)

print('ranks:', ranks)
for k in (1, 3, 5):
    print(f'k={k}  hit rate={hitratek(ranks, k):.3f}  MRR={mrrk(ranks, k):.3f}')
