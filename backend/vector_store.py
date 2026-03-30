import os
import time
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from langchain_community.embeddings import HuggingFaceEmbeddings


load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
INDEX_NAME = os.getenv("PINECONE_INDEX_NAME")

if not PINECONE_API_KEY or not INDEX_NAME:
    raise ValueError(" Missing Pinecone API Key or Index Name in .env file!")


embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

pc = Pinecone(api_key=PINECONE_API_KEY)


def setup_pinecone():
    try:
        existing_indexes = [idx.name for idx in pc.list_indexes()]
        
        if INDEX_NAME not in existing_indexes:
            print(f"Creating Index: {INDEX_NAME}")
            pc.create_index(
                name=INDEX_NAME,
                dimension=384,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region="us-east-1")
            )

            while not pc.describe_index(INDEX_NAME).status['ready']:
                time.sleep(2)

        return pc.Index(INDEX_NAME)

    except Exception as e:
        print(f" Pinecone Error: {e} ")
        return None


index = setup_pinecone()


def upsert_vectors(chunks, filename):
    vectors = []

    for i, chunk in enumerate(chunks):
        clean_name = chunk.metadata.get("person", "unknown").strip().lower()

        vectors.append({
            "id": f"{filename}_{i}",
            "values": embeddings.embed_query(chunk.page_content),
            "metadata": {
                "text": chunk.page_content,
                "source": filename,
                "person": clean_name
            }
        })

    index.upsert(vectors)

    print(f" Uploaded {len(vectors)} chunks for {clean_name} ")


def query_vectors(query, top_k=15, person_filter=None):

    query_embedding = embeddings.embed_query(query)

    filter_dict = None

    if person_filter and person_filter.lower() not in ["none", "unknown", ""]:
        target = person_filter.strip().lower()
        filter_dict = {"person": {"$eq": target}}
        print(f" Filter: {target} ")
    else:
        print("Global Search ")

    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True,
        filter=filter_dict
    )

    return results["matches"]



def get_candidate_names_from_docs(selected_docs):
    names = set()

    try:
        results = index.query(
            vector=[0] * 384,
            top_k=300,
            include_metadata=True
        )

        for m in results["matches"]:
            source = m["metadata"].get("source", "")
            person = m["metadata"].get("person", "")

            if selected_docs == ["ALL"]:
                if person:
                    names.add(person)

            elif selected_docs and source in selected_docs and person:
                names.add(person)

            elif not selected_docs:
                if person:
                    names.add(person)

    except Exception as e:
        print(f"Error fetching candidates: {e} ")

    print(f" Extracted Candidates: {list(names)} ")

    return list(names)