from app import db 
import ollama 
import math 

documents = []
vectors = []


# load doucoments to databse (docker).  (line-16 to 18) formating in one one line one one row.  and store in a empty list docs = []

def load_documents():
    rows = db.run_query(
    "SELECT name , category , price , size , is_vegan , caffeine_mg from menu_item ").rows

    docs = []

    for r in rows : 
        vegan = "vegan" if r["is_vegan"] else "not_vegan"
        docs.append(f"{r['name']}: {r['category']} , ₹{r['price']} , {r['size']} , {vegan} , {r['caffeine_mg']} mg caffeine")


    return docs 



# build_index contain real doc to vectors numbers .the build_index send the doucoments-
#      to the nomic-embed-text and the ollama is converting doucoments to vectors. and store vector in vectore []. 
def build_index():
    global documents , vectors 

    documents = load_documents()

    vectors = ollama.embed(
        model="nomic-embed-text",
        input = documents
    )["embeddings"]


# this fuction indicates which 2 vectors are same. and the answer is one
# always remember the a side is alwsys q_vector , and the b side is vectors [].
# last return dot/(size_a * size_b)
# Similarity mein kya hota hai ki A, B mein A mein Q vector hote hain, B mein answer, matlab vectors, hota hai. Q vector question ke liye hai, vector wo numbers ke liye hai. Q vector kya karta hai ki Q vector mein copy dala, to vectors mein 760 vectors hain, to ye vectors hain, sab into hote hain. into hone ke baad jo result aata hai, wo fast rehta hai.
# whe i choose coffe then the a ois question and b is q_vector there are 768 something vectors the vectors and coffe(question) are
# * and + and the next step is step_a and size_a thr step a is (question * queation) and size_b mean (vectors * vectors)
def similarity(a , b):
    dot = sum(y * z for y , z in zip(a , b )) 
    size_a = math.sqrt(sum(y * y for y in a ))
    size_b = math.sqrt(sum(z * z for z in b ))

    return dot/ (size_a * size_b)


def search(question , top_k=3):

    q_vector = ollama.embed(
        model="nomic-embed-text",
        input=[question])["embeddings"][0]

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
    and your name is siri . Answer only using the menu below.
    if the item is not in the menu , sey we don,t have it . 
    keep the answer short and friendly.



    Menu: 
    {context}
    Question: {question}"""



    response = ollama.chat(
        model="llama3.2",
        messages=[{"role" : "user" , "content" : prompt}]

    )

    return  response["message"]["content"]

    