from app import db 
from google import genai
import math 
import os 
from dotenv import load_dotenv

documents = []
vectors = []

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

load_dotenv()



def load_documents():
    rows = db.run_query(
    "SELECT name , category , price , size , is_vegan , caffeine_mg , in_stock from menu_item ").rows

    docs = []

    for r in rows : 
        vegan = "vegan" if r["is_vegan"] else "not_vegan"
        stock = "available" if r["in_stock"] else "sold out"
        docs.append(f"{r['name']}: {r['category']} , ₹{r['price']} , {r['size']} , {vegan} ,{stock}, {r['caffeine_mg']} mg caffeine")

    return docs 


def build_index():
    global documents  ,  vectors 

    documents = load_documents()
    vectors = []

    try:
        result = client.models.embed_content(
            model="gemini-embedding-001",
            contents=documents
        )

        for item in result.embeddings :
            vectors.append(item.values)

    except Exception as f :
        print("gemini not working , kavi is  now  offline", f)


def similarity(a , b ):
    dot = sum( y * z for y , z in zip(a , b ))
    size_a = math.sqrt(sum(y * y for y in a))
    size_b = math.sqrt(sum(z * z for z in b))

    return dot / (size_a * size_b)


def search(question , top_k=3):


    result = client.models.embed_content(
        model="gemini-embedding-001",
        contents=question
    )

    q_vector = result.embeddings[0].values

    scored = []

    for doc , vec in zip(documents , vectors):
        scored.append((similarity(q_vector , vec), doc))


    scored.sort(reverse=True)
    return scored[:top_k]


def answer(question):
    found = search(question)

    context = ""

    for score , doc in found :
        context = context + "-" + doc + "\n"

    prompt = f"""

    you are the assistant of brew-havan coffee shop.
    and your name is Kavi. answer only using the menu below. if the item is not in the menu,
    sey we dont't have it.
    keep the answer short and friendly.


    Menu : {context}
    question : {question}"""


    response = client.interactions.create(
        model="gemini-helium",
        input=prompt,
        store=False,
        generation_config={"thinking_level" : "minimal"}
    )

    return response.output_text
