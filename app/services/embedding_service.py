from sentence_transformers import SentenceTransformer

model = SentenceTransformer("BAAI/bge-m3")

def embed_keywords(keywords):

    if not keywords:
        return []

    vectors = model.encode(keywords)

    return vectors.tolist()

'''
def embed_keywords(keywords):

    if not keywords:
        return None

    text = " ".join(keywords)

    vector = model.encode(text)

    return vector.tolist()
'''

'''
def embed_keywords(keywords):

    if not keywords:
        return []

    vectors = model.encode(keywords)

    return [v.tolist() for v in vectors]

'''
def embed_text(text):

    vector = model.encode(text)

    return vector.tolist()


'''
import google.generativeai as genai

genai.configure(api_key="AIzaSyDPP6F_zKbk-5GEyUOKrvSxt6mflt2wXhs")

MODEL = "text-embedding-004"


def embed_keywords(keywords):

    if not keywords:
        return None

    text = ", ".join(keywords)

    try:

        res = genai.embed_content(
            model=MODEL,
            content=text,
            task_type="retrieval_document"
        )

        return res["embedding"]

    except Exception as e:

        print("⚠️ Embedding error:", e)
        return None


def embed_text(text):

    if not text:
        return None

    try:

        res = genai.embed_content(
            model=MODEL,
            content=text,
            task_type="retrieval_query"
        )

        return res["embedding"]

    except Exception as e:

        print("⚠️ Embedding error:", e)
        return None
'''




'''
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("BAAI/bge-m3")

def create_embedding(text: str):

    embedding = model.encode(
        text,
        normalize_embeddings=True
    )

    return embedding.tolist()
'''






'''
from sentence_transformers import SentenceTransformer

# model miễn phí chạy local
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def create_embedding(text: str):

    vector = model.encode(text)

    return vector.tolist()
'''