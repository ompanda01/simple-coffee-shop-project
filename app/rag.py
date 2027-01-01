from app import db 
from google import genai
import math 

client = genai.Client()


documents = []
vectors = []


# load doucoments to databse (docker).  (line-16 to 18) formating in one one line one one row.  and store in a empty list docs = []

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
    global documents , vectors 

    documents = load_documents()
    vectors = []

    try:
        result= client.models.embed_content(
            model="gemini-embedding-001",
            contents=documents
        )
        for item in result.embeddings:
            vectors.append(item.values)
    except Exception as f :
        print("gemimni not working , kavi is now offline", f)



# ye first a , b hai a question hai question meiin 768 vectos hai aur b ein b 768 hai quetion wali main a per nomed ollama mene jo lik tu hun wo bana deti hain upar mtlb 1 vector mein coffe , sandwith rehegha aur 768 b rehegha. use badd wo dot mein * honghe sum b hoga rehgha
# next size_a mein 768 vectors ka khud khud ko * karegi ase 768 hoga.aur ase size_b hoga dono ka sum last ko niklega .uske badd sqat lagne se % hoga phir ayegi numbers.
# last mein return hoga dot mein jitni value / ize_a ka sqat aur size_b ka sqat dono * honghe last mein / hoga aur sab number a jayegi. top 3 hi bas jo hoga wo hi ayegha aur sab katt jayegi 
def similarity(a , b):
    dot = sum(y * z for y , z in zip(a , b )) 
    size_a = math.sqrt(sum(y * y for y in a ))
    size_b = math.sqrt(sum(z * z for z in b ))

    return dot/ (size_a * size_b)



def search(question , top_k=3):

    result = client.models.embed_content(
        model="gemini-embedding-001",
        contents=question
    )
    q_vector= result.embeddings[0].values

    scored = []
    
    for doc , vec in zip(documents , vectors):
        scored.append((similarity(q_vector , vec), doc))

    scored.sort(reverse=True)
    return scored [:top_k]


def answer(question):
    found = search(question)

    context =""

    for score , doc in found : 
        context += "-" + doc  + "\n"


    prompt= f"""

    you are the assistant of Brew-heaven coffee shop.
    and your name is kavi . Answer only using the menu below.
    if the item is not in the menu , sey we don't have it . 
    keep the answer short and friendly.


    Menu: 
    {context}
    Question: {question}"""



    response = client.interactions.create(
        model="gemini-helium",
        input=prompt,
        store=False,
        generation_config={"thinking_level": "minimal"}
    )

    return  response.output_text
   