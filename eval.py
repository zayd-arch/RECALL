#!/usr/bin/env python3

import json
import random
from tqdm.auto import tqdm
from langchain_groq import ChatGroq
from langchain_text_splitters import RecursiveCharacterTextSplitter
from  datasets import load_dataset
from langchain_community.document_loaders import PyPDFLoader
import os
import pandas as pd

llm=ChatGroq(model="openai/gpt-oss-120b",temperature=0,
               max_tokens=1000,
               api_key = os.environ.get("GROQ_API_KEY")
             )

docs = PyPDFLoader("HOML.pdf").load()

textsplitter=RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    add_start_index=True,
    separators=["\n\n","\n","."," ",""]
)
docs_processed=[]
for doc in docs:
    for chunk in textsplitter.split_documents([doc]):
        page = chunk.metadata.get("page", 0)
        chunk.metadata["chunk_id"] = (
            f"{chunk.metadata['source']}_p{page}_{chunk.metadata['start_index']}"
        )
        docs_processed.append(chunk)
#agents for question gen
def call_llm(prompt):
    return llm.invoke(prompt).content


#QA from huggin face documentation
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

#gen AQ couples

N_gen = 10
outputs = []

for ctx in tqdm(random.sample(docs_processed, N_gen)):
    out = call_llm(QA_generation_prompt.format(context=ctx.page_content))
    try:
        q = out.split("Factoid question:")[1].split("Answer:")[0].strip()
        a = out.split("Answer:")[1].strip()
        assert len(a) < 300 and q, "bad pair"
        outputs.append({
            "question": q,
            "answer": a,
            "context": ctx.page_content,
            "chunk_id": ctx.metadata["chunk_id"],   # ← key for Recall
            "source": ctx.metadata["source"],
        })
    except Exception as e:
        print("skip:", e)   # never use bare except here
#saving eval set

#with open("eval_set.json", "w") as f:
#    json.dump(outputs, f, indent=2)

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

question_relevance_critique_prompt = """
You will be given a question.
Your task is to provide a 'total rating' representing how useful this question can be to machine learning developers building NLP applications with the Hugging Face ecosystem.
Give your answer on a scale of 1 to 5, where 1 means that the question is not useful at all, and 5 means that the question is extremely useful.

Provide your answer as follows:

Answer:::
Evaluation: (your rationale for the rating, as a text)
Total rating: (your rating, as a number between 1 and 5)

You MUST provide values for 'Evaluation:' and 'Total rating:' in your answer.

Now here is the question.

Question: {question}\n
Answer::: """

question_standalone_critique_prompt = """
You will be given a question.
Your task is to provide a 'total rating' representing how context-independent this question is.
Give your answer on a scale of 1 to 5, where 1 means that the question depends on additional information to be understood, and 5 means that the question makes sense by itself.
For instance, if the question refers to a particular setting, like 'in the context' or 'in the document', the rating must be 1.
The questions can contain obscure technical nouns or acronyms like Gradio, Hub, Hugging Face or Space and still be a 5: it must simply be clear to an operator with access to documentation what the question is about.

For instance, "What is the name of the checkpoint from which the ViT model is imported?" should receive a 1, since there is an implicit mention of a context, thus the question is not independent from the context.

Provide your answer as follows:

Answer:::
Evaluation: (your rationale for the rating, as a text)
Total rating: (your rating, as a number between 1 and 5)

You MUST provide values for 'Evaluation:' and 'Total rating:' in your answer.

Now here is the question.

Question: {question}\n
Answer::: """

print("generation ciritiqu efor each qa")
for output in tqdm(outputs):
    evaluations={
        "groundedness":call_llm(
            question_groundedness_critique_prompt.format(context=output["context"],question=output["question"])
        ),
        "relevance":call_llm(
            question_relevance_critique_prompt.format(question=output["question"])
        ),
        "standalone":call_llm(
            question_standalone_critique_prompt.format(question=output["question"])
        ),
    }
    try:
        for critaire,evaluation in evaluations.items():
            score,eval=(
                int(evaluation.split("Total raing: ")[-1].strip()),

                evaluation.split("Total rating: ")[-2].split("Evaluation: ")[-1],
            )
            output.update(
                {
                    f"{critaire}_score":score,
                    f"{critaire}_eval":eval,
                }
    except Exception as e:
    continue

            )

#filtering bad qustions based on crtitque
