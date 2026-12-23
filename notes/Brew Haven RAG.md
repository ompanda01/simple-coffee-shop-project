# ☕ Brew Haven RAG

*🤖 Claude ne joda: poora flow*

```mermaid
flowchart LR
    A[(MySQL menu)] --> B[load_documents] --> C[build_index] --> D[search + similarity]
    Q[Question] --> D --> E[Top 3 items] --> F[answer: llama3.2] --> G[Jawab]
```

```python
from app import db
import ollama
import math

documents = []
vectors = []
```

Ham do empty list ready kiye jo ki niche kaam aayegi:

1. **Documents** - jis par hamara coffee ka menu hoga
2. **Vectors** - jis par hamara coffee menu ki vectors, mtlb number type ka aa jayega

---

## 📦 Step-1 : `load_documents`

> [!note] Assistant ke liye pehle database se data import karna hoga, `run_query` use kar ke.

1. **Docs** ek empty list banaya
2. **Vegan** isliye aisa rakha kyu ki AI samajh nehi pata ki 0, 1 kya hai, isliye vegan wali part aise rakha
3. Uske baad **append** kiya wohi docs ke sath, sab columns ke sath
4. Ab empty list mein data aa gaya, phir **return** kar diya docs ko

```python
def load_documents():
    rows = db.run_query(
    "SELECT name , category , price , size , is_vegan , caffeine_mg from menu_item ").rows

    docs = []

    for r in rows :
        vegan = "vegan" if r["is_vegan"] else "not_vegan"
        docs.append(f"{r['name']}: {r['category']} , ₹{r['price']} , {r['size']} , {vegan} , {r['caffeine_mg']} mg caffeine")


    return docs
```

✅ **Step-1 complete**

---

## 🔢 Step-2 : `build_index`

1. Hamne AI assistance RAG ke liye **build index** use kiye hain. Hamne upar mein pehle se documents and vectors ki empty list ki thi
2. Pehle **global** use kar ke function mein layenge
3. Phir documents mein upar wali function `load_documents()`
4. Phir hamko index ke liye **ollama** ki help lagegi
5. **Embeddings** isliye rakhe hain kyu ki menu ki numbers pehle se taiyar rahe

```python
def build_index():
    global documents , vectors

    documents = load_documents()

    vectors = ollama.embed(
        model="nomic-embed-text",
        input = documents
    )["embeddings"]
```

---

## 🧮 Step-3 : `similarity`

1. Uske baad ham **math** karenge, mtlb agar mene coffee likha to similarity wala function question and vector dono ka use kar ke coffee ka milta julta cheez mere ko reply karega
   > [!success] Claude ne joda: sahi ye hai
   > `similarity` khud reply nahi karta, wo sirf **score** deta hai. Reply Step-5 mein AI karta hai.
2. `def similarity` mein hamne **(a, b)** rakhe hain, iska mtlb a hai q_vector and b hai question
   > [!success] Claude ne joda: sahi ye hai
   > **a = question** (`q_vector`)
   > **b = menu item** ka vector (`vec`)
3. **Dot** mein hamne `y * z` mtlb question and q_vector ko `*` kare hain
   > [!success] Claude ne joda: sahi ye hai
   > `y * z` = question × **menu item**. `q_vector` khud hi question ka vector hai.
4. Hamne **zip** waha par isliye likha kyu ki waha par question ke sath vectors bhi aayein
5. Niche **size_a and size_b** mein: size_a mein `y * y` mtlb (question * question) and size_b mein `z * z` mtlb (vectors into vector)
6. Uske baad hamne **sum** kara dono number, uske baad **sqrt** (bargamula) use kiya
7. **Return** mein upar wala dot ke sath (size_a, size_b) ka bargamula nikalne ke baad uske return mein equal karenge
   > [!success] Claude ne joda: sahi ye hai
   > Return mein equal nahi, **bhaag (÷)** hota hai: `dot / (size_a * size_b)`
   > Bargamula pehle hi size_a aur size_b mein nikal chuka hai.

```python
def similarity(a , b):
    dot = sum(y * z for y , z in zip(a , b ))
    size_a = math.sqrt(sum(y * y for y in a ))
    size_b = math.sqrt(sum(z * z for z in b ))

    return dot/ (size_a * size_b)
```

---

## 🔍 Step-4 : `search`

1. Uske baad ham **search** wala function use karenge. Ham isliye use kar rahe hain ki AI ko true item mile. Agar hamne search nehi banayi hoti to AI ko menu nehi mil pata
2. Search mein ham **q_vector** use kare hain
3. q_vector mein hamne **embeddings** isliye banaye kyu ki jab question ka ollama number banata hai, tab embeddings uss number ko nikalta hai
4. Aur **`[0]`** ka kaam ye hai ki jab ollama number kar ke deta hai tab 2 list hoke aati hai, ye wo bahar wali list ko kaat deta hai taaki aasani ho similarity wali function mein
5. Next used a empty list **scored**
6. Hamne **zip** isliye rakha taaki waha par document and vectors ko cheezein merge kar de
   > [!success] Claude ne joda: sahi ye hai
   > Merge matlab yahan **jodi banana**. Dono list alag hi rehti hain, bas saath-saath aati hain.
7. Uske baad **append** hua, similarity wali function use hua `(q_vector, vec)` and **doc** use hua. Agar doc na likhe to AI samajh nehi pata ki ye kis ka vector hai
8. Niche scored wali list ko **sort** kiya bada number se pehle, aur return niche kiya **`[:top_k]`**, ye bas 3 cheezein deta hai ek baar mein. Upar hamne limit 3 rakhe hain

```python
def search(question , top_k=3):

    q_vector = ollama.embed(
        model="nomic-embed-text",
        input=[question])["embeddings"][0]

    scored = []

    for doc , vec in zip(documents , vectors):
        scored.append((similarity(q_vector , vec), doc))

    scored.sort(reverse=True)
    return scored [:top_k]
```

---

## 🤖 Step-5 : `answer`

> [!note] Hamne answer ki ek function banayi hai jaha par LLM ka use hua hai.

1. Pehle **found** use kar ke `search(question)` laya
2. Phir **context** `""` kar ke blank choda
3. Ye wala part top-3 items ko ek list jaisa text banata hai, taaki AI ko de sakein

```python
    for score , doc in found :
        context += "-" + doc  + "\n"
```

| Code | Kaam |
|---|---|
| `"-"` | aage dash lagao |
| `doc` | item ki line |
| `"\n"` | Enter dabao, nayi line par jao |
| `+=` | pehle wale text ke aage jodte jao |

4. Uske baad ham AI ko **prompt** denge
5. Niche **Menu** mein 3 context diya jata hai AI ko, mtlb LLM ko
   > [!info] Claude ne joda
   > `{context}` ki jagah top 3 items aur `{question}` ki jagah customer ka question aa jata hai.
6. Aur AI ko **question** bhi diya jata hai
7. Niche **response** mein jo ollama use hua hai wo LLM hai. Sab jaanne ke baad user ko return back karta hai msg, answer ke sath
8. **Return** mein response mein **message** mein mere paas jo ans aayega
9. **Content** mein jo mene prompt dala tha wo aayega
   > [!success] Claude ne joda: sahi ye hai
   > `return` wale content mein **AI ka jawab** aata hai, prompt nahi.
   > - Bhejte waqt: `"content" : prompt` = mera prompt
   > - Lete waqt: `response["message"]["content"]` = AI ka jawab

*🤖 Claude ne joda: `answer` ka poora code (meri rag.py se)*

```python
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
```

---

## 🖼️ Meri rag.py kaise chal rahi hai

*🤖 Claude ne joda: graphic aur neeche ki lines*

### Part 1: Server start hone par (ek baar)

```mermaid
flowchart TD
    A[("🗄️ MySQL menu<br/>20 items")] --> B["📄 load_documents<br/>har item ki ek line"]
    B --> C["🔢 build_index<br/>har line ke 768 numbers"]
    C --> D[("💾 RAM<br/>documents + vectors")]
    style A fill:#1e3a8a,color:#fff
    style B fill:#2563eb,color:#fff
    style C fill:#2563eb,color:#fff
    style D fill:#1e3a8a,color:#fff
```

Menu database se aaya, uske numbers bane, aur RAM mein rakh diye. Ab AI question ke liye **taiyar** hai.

### Part 2: Customer ne poocha "coffee hai?"

```mermaid
flowchart TD
    A["🙋 Customer<br/>coffee hai?"] --> B["🔢 search<br/>question ke 768 numbers"]
    R[("💾 RAM<br/>menu ke vectors")] --> C
    B --> C["🧮 similarity<br/>20 items se compare, 20 score"]
    C --> D["🏆 sort + top_k<br/>bada score upar, sirf 3 lo"]
    D --> E["📝 answer<br/>3 items + question = prompt"]
    E --> F["🤖 llama3.2<br/>prompt padh kar jawab likha"]
    F --> G["💬 Customer ko jawab"]
    style A fill:#15803d,color:#fff
    style R fill:#1e3a8a,color:#fff
    style B fill:#2563eb,color:#fff
    style C fill:#2563eb,color:#fff
    style D fill:#b45309,color:#fff
    style E fill:#7c3aed,color:#fff
    style F fill:#7c3aed,color:#fff
    style G fill:#15803d,color:#fff
```

1. **search** ne question ko numbers mein badla
2. **similarity** ne har menu item ko score diya
3. **sort + top_k** ne sabse zyada milne wale 3 items chune
4. **answer** ne wo 3 items aur question AI ko diye
5. **llama3.2** ne padh kar jawab likha

> [!tip] Yaad rakhne ke liye
> **R**etrieval = `search` ne dhoondha 🔍
> **A**ugmented = `prompt` mein menu joda 📝
> **G**eneration = `llama3.2` ne jawab likha 🤖
