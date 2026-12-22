import ollama
from app.rag.documents import load_doucoments
from app.rag.similarity import similarity


documents = [] # sentences
vectors = []     # marksheets


def build_index():
    global documents , vectors 

    documents = load_doucoments()


    vectors = ollama.embed(
        model="nomic-embed-text",
        input=documents
    )["embeddings"]


def search (question , top_k=3):
    q_vector = ollama.embed(
    model="nomic-embed-text",
    input=[question])["embeddings"][0]

    scored = []
    for doc, vec in zip(documents, vectors):
        scored.append((similarity(q_vector, vec), doc))

    scored.sort(reverse=True)
    return scored[:top_k]
