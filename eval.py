#!/usr/bin/env python3
import json, os, re, random
import pandas as pd
from tqdm.auto import tqdm

from langchain_groq import ChatGroq
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_chroma import Chroma
from langchain_core.documents import Document

random.seed(42)

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0,
    max_tokens=1000,
    api_key=os.environ["GROQ_API_KEY"],
)

def call_llm(prompt: str) -> str:
    return llm.invoke(prompt).content

#importing from chroma db to avoid re-indexing each time almost blew pc
emb = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
db = Chroma(
    collection_name="my_app_docs",
    embedding_function=emb,
    persist_directory="./chroma_langchain_db/",
)
got = db.get(include=["documents", "metadatas"])
docs_processed = [
    Document(page_content=t, metadata=m)
    for t, m in zip(got["documents"], got["metadatas"])
]

print(f"Loaded {len(docs_processed)} chunks from Chroma")

QA_generation_prompt = """
Your task is to write a factoid question and an answer given a context.
Your factoid question should be answerable with a specific, concise piece of factual information from the context.
Your factoid question should be formulated in the same style as questions users could ask in a search engine.
This means that your factoid question MUST NOT mention something like "according to the passage" or "context".

Provide your answer as follows:

Output:::
Factoid question: (your factoid question)
Answer: (your answer to the factoid question)

Now here is the context.

Context: {context}\n
Output:::"""

N_gen = 50
outputs = []
for ctx in tqdm(random.sample(docs_processed, N_gen), desc="generating Q/A"):
    out = call_llm(QA_generation_prompt.format(context=ctx.page_content))
    try:
        q = out.split("Factoid question:")[1].split("Answer:")[0].strip()
        a = out.split("Answer:")[1].strip()
        assert q and len(a) < 300, "bad pair"
        outputs.append({
            "question": q,
            "answer": a,
            "context": ctx.page_content,
            "id_chunk": ctx.metadata["id_chunk"],
        })
    except Exception as e:
        print("skip:", e)
print(f"Generated {len(outputs)} Q/A pairs")

question_groundedness_critique_prompt = """
You will be given a context and a question.
Your task is to provide a 'total rating' scoring how well one can answer the given question unambiguously with the given context.
Give your answer on a scale of 1 to 5, where 1 means that the question is not answerable at all given the context, and 5 means that the question is clearly and unambiguously answerable with the context.

Provide your answer as follows:

Answer:::
Evaluation: (your rationale for the rating, as a text)
Total rating: (your rating, as a number between 1 and 5)

You MUST provide values for 'Evaluation:' and 'Total rating:' in your answer.

Now here are the question and context.

Question: {question}\n
Context: {context}\n
Answer::: """

question_standalone_critique_prompt = """
You will be given a question.
Your task is to provide a 'total rating' representing how context-independent this question is.
Give your answer on a scale of 1 to 5, where 1 means that the question depends on additional information to be understood, and 5 means that the question makes sense by itself.
For instance, if the question refers to a particular setting, like 'in the context' or 'in the document', the rating must be 1.
The questions can contain obscure technical nouns or acronyms and still be a 5: it must simply be clear to an operator what the question is about.

Provide your answer as follows:

Answer:::
Evaluation: (your rationale for the rating, as a text)
Total rating: (your rating, as a number between 1 and 5)

You MUST provide values for 'Evaluation:' and 'Total rating:' in your answer.

Now here is the question.

Question: {question}\n
Answer::: """

def parse_rating(text: str):
    m = re.search(r"(?i)total\s+rating\s*:?\s*\**\s*([1-5])", text)
    m2 = re.search(r"(?i)Evaluation\s*:\s*(.*?)(?:\n\s*\**Total\s*rating|$)", text, re.S)
    return (
        int(m.group(1)) if m else None,
        m2.group(1).strip() if m2 else text,
    )

dropped = 0
for output in tqdm(outputs, desc="critiquing Q/A"):
    evaluations = {
        "groundedness": call_llm(
            question_groundedness_critique_prompt.format(
                context=output["context"], question=output["question"]
            )
        ),
        "standalone": call_llm(
            question_standalone_critique_prompt.format(question=output["question"])
        ),
    }
    for crit, ev in evaluations.items():
        score, rationale = parse_rating(ev)
        if score is None:
            dropped += 1
            continue
        output[f"{crit}_score"] = score
        output[f"{crit}_eval"] = rationale

print(f"Dropped {dropped} unparseable ratings")

eval_set = [
    o for o in outputs
    if o.get("groundedness_score", 0) >= 4 and o.get("standalone_score", 0) >= 3
]
print(f"Kept {len(eval_set)}/{len(outputs)} Q/A pairs")
with open("eval_set.json", "w") as f:
    json.dump(eval_set, f, indent=2, ensure_ascii=False)

retriever = db.as_retriever(search_kwargs={"k": 4})

rag_prompt = ChatPromptTemplate.from_template(
    """Answer the question using ONLY the context below.
If the answer isn't in the context, say "I don't know".

Context:
{context}

Question: {question}
Answer:"""
)

def fmt(ds):
    return "\n\n".join(d.page_content for d in ds)

judge_prompt = ChatPromptTemplate.from_template(
    """Is the prediction semantically consistent with the reference answer?
Question: {question}
Reference: {reference}
Prediction: {prediction}
Reply strictly "yes" or "no"."""
)
judge = judge_prompt | llm | StrOutputParser()
answer_chain = rag_prompt | llm | StrOutputParser()

rows = []
for item in tqdm(eval_set, desc="RAG eval"):
    pred_docs = retriever.invoke(item["question"])
    pred = answer_chain.invoke({
        "context": fmt(pred_docs),
        "question": item["question"],
    })
    hit = any(d.metadata.get("id_chunk") == item["id_chunk"] for d in pred_docs)
    verdict = judge.invoke({
        "question": item["question"],
        "reference": item["answer"],
        "prediction": pred,
    }).strip().lower()

    rows.append({
        "question": item["question"],
        "reference": item["answer"],
        "prediction": pred,
        "correct": verdict.startswith("yes"),
        "retrieval_hit": hit,
    })

df = pd.DataFrame(rows)
print("\n=== METRICS ===")
print(f"Answer accuracy (LLM-judge): {df['correct'].mean():.2%}")
print(f"Retrieval recall@4:          {df['retrieval_hit'].mean():.2%}")
df.to_csv("rag_eval_results.csv", index=False)
print("Saved → rag_eval_results.csv")
