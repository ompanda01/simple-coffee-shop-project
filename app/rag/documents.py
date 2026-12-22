from app import db 


def load_doucoments():
    rows  = db.run_query(
        "SELECT name , category , price , size , is_vegan , caffeine_mg  FROM menu_item"
        ).rows
    
    docs = []

    for r in rows: 
        vegan = "vegan" if r["is_vegan"] else "not vegan"
        docs.append(f"{r['name']}: {r['category']},₹{r['price']} ,{r['size']} , {vegan} , {r['caffeine_mg']} mg caffeine")

    return docs 
