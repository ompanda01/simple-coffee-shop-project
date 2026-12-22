import ollama
from app.rag.vectors import search


def answer(question):
    found= search(question)

    context = ""
    for score , doc in found :
        context += "- " + doc + "\n"


    prompt= f"""You are the assistant of Brew Haven coffee shop.
Answer ONLY using the menu below.
If the item is not in the menu_item , say we dont't have it . 
keep the answer short and friendly. 

Menu:
{context}
Question: {question}"""

    response = ollama.chat(
        model="llama3.2",
        messages=[{"role" : "user" , "content" : prompt}]
    )

    return response["message"]["content"]
