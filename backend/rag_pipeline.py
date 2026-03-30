import os
from langchain_groq import ChatGroq
from sentence_transformers import CrossEncoder
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from vector_store import upsert_vectors, query_vectors, get_candidate_names_from_docs
from chat_history import add_chat, get_history

from rank_bm25 import BM25Okapi

llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
rerank_model = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')


def process_pdf(file_path):
    loader = PyMuPDFLoader(file_path)
    docs = loader.load()
    
    first_page = docs[0].page_content[:1000]
    name_ext = llm.invoke(
        f"Extract the candidate's full name ONLY: {first_page}"
    ).content.strip().lower()

    clean_name = name_ext.replace("name:", "").replace("full name:", "").strip()

    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=150)
    chunks = splitter.split_documents(docs)

    for chunk in chunks:
        chunk.metadata["person"] = clean_name
        chunk.metadata["source"] = os.path.basename(file_path)

    upsert_vectors(chunks, os.path.basename(file_path))

    print(f"Database Updated for: {clean_name.upper()}")
    return clean_name


def rewrite_query(user_query, person):
    if person == "none":
        return user_query

    return llm.invoke(
        f"Improve this resume search query for {person}: {user_query}"
    ).content.strip()


def detect_query_type(query):
    q = query.lower()

    if ("candidate" in q or "candidates" in q) and ("name" in q or "list" in q):
        return "global"

    if "compare" in q or "difference" in q or "both" in q:
        return "multi"

    return "single"


def resolve_person(user_query, candidates, history):
    q = user_query.lower()

    for c in candidates:
        if c in q or c.split()[0] in q:
            return [c]

    if any(p in q.split() for p in ["they", "them"]):
        return candidates

    if any(p in q.split() for p in ["he", "she", "him", "her", "his"]):
        for h in reversed(history):
            if h.get("person"):
                return [h["person"]]

    if history:
        return [history[-1]["person"]]

    return ["none"]


def hybrid_search(query, person):
    matches = query_vectors(query, person_filter=person)

    if not matches:
        return []

    docs = [m["metadata"]["text"] for m in matches]

    tokenized_docs = [d.split() for d in docs]
    bm25 = BM25Okapi(tokenized_docs)
    bm25_scores = bm25.get_scores(query.split())

    combined = []
    for i, m in enumerate(matches):
        score = (0.6 * m["score"]) + (0.4 * bm25_scores[i])
        combined.append((score, docs[i]))

    combined.sort(key=lambda x: x[0], reverse=True)

    return [doc for _, doc in combined[:10]]


def ask_question(user_query, selected_docs=None, session_id="default"):

    print(f" Selected Docs: {selected_docs} ")

    if not selected_docs:
        print(" No selected_docs → using ALL resumes ")
        candidates = get_candidate_names_from_docs(["ALL"])
    else:
        candidates = get_candidate_names_from_docs(selected_docs)

    print(f" Candidates: {candidates} ")

    history = get_history(session_id)

    query_type = detect_query_type(user_query)

    
    if query_type == "global":
        return "Candidates:\n" + "\n".join([f"• {c.title()}" for c in candidates])

    
    persons = resolve_person(user_query, candidates, history)

    print(f" Targets: {persons} ")

    final_answers = []

    for person in persons:
        if person == "none":
            continue

        search_query = rewrite_query(user_query, person)
        print(f" Searching: {search_query} ")

        docs = hybrid_search(search_query, person)

        if not docs:
            print("Fallback: trying original query ")
            docs = hybrid_search(user_query, person)

        if not docs:
            print("No data found ")
            add_chat(user_query, "Information not available", person, session_id)
            continue

        scores = rerank_model.predict([(person, d) for d in docs])
        top_docs = sorted(zip(scores, docs), key=lambda x: x[0], reverse=True)[:5]

        context = "\n---\n".join([d for _, d in top_docs])

        response = llm.invoke(f"""
Answer professionally about {person}.

Rules:
- Use bullet points (•)
- Keep concise
- No markdown symbols
- If missing → "Information not available"

Context:
{context}

Question:
{user_query}
""").content.strip()

        final_answers.append(f"{person.title()}:\n{response}")

        add_chat(user_query, response, person, session_id)

    return "\n\n".join(final_answers) if final_answers else "Information not available"
