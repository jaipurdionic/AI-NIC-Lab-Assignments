# e-Office & GFR Policy Assistant — AI_NIC Case Study

**Jitendra Sharma** | GOT-A Artificial Intelligence Training (AI_NIC)

Ye ek offline RAG (Retrieval-Augmented Generation) assistant hai jo District
Officers ke liye banaya gaya hai. Ye internet ke bina, sirf CPU par chalta
hai. Koi external API use nahi hoti.

## Apne shabdon mein (samjhane ke liye)

- "Ye assistant internet ke bina, computer par hi chalta hai."
- "Jawab sirf diye gaye documents se aata hai, section ke saath."
- "Jawab document mein na ho to ye saaf mana kar deta hai, galat jawab nahi banata."

## Ye kaam kaise karta hai (saral bhasha mein)

1. **Documents:** `docs/` folder mein 2 sample policy document hain —
   ek e-Office file movement par, ek GFR kharid (purchase) par.
   Dono par saaf likha hai ki ye sample hain, asal circular nahi.
2. **Chhote hisse (chunks):** Har document ko section ke hisaab se toda
   jata hai (Section 1.1, 1.2, ... 2.5 — kul 10 hisse).
3. **Vector index:** Har hisse ko numbers ki list (vector/embedding) mein
   badal kar `index/vector_index.json` mein disk par save kiya jata hai.
   - Pehle local **Ollama** try hota hai — `nomic-embed-text` model,
     na mile to `all-minilm`. Ollama apne hi computer par chalta hai
     (localhost), ye internet/API nahi hai.
   - Ollama na mile to **TF-IDF** wala local tareeka chalta hai, sirf
     Python ki standard library se — isliye ye bina kuch install kiye
     bhi chal jata hai.
4. **Sawal par dhundhna (retrieval):** Sawal ka bhi vector banta hai aur
   sabse milta-julta section dhundha jata hai (cosine similarity).
5. **Jawab:** Ollama ka halka model `llama3.2:1b` mile to wo usi hisse se
   jawab banata hai; na mile to document ka hissa hi jawab ban jata hai.
   Har jawab ke neeche **source file aur section** likha aata hai.
6. **Mana karna:** Agar koi section sawal se kaafi nahi milta (score
   threshold se neeche), to assistant bilkul ye line bolta hai, kuch aur
   nahi jodta:

   > This information is not available in the provided circulars.

## Chalane ka tareeka

Python 3 chahiye, bas. Koi library install nahi karni.

```
python3 build_index.py
python3 ask.py "Payment kab hoga?"
python3 test_questions.py
```

## Ollama ke saath (asal setup, jab machine par ho)

1. Ollama install karo: https://ollama.com/download
   (Windows/Mac par installer, Linux par website par diya command.)
2. Model download karo (ek baar internet lagega, uske baad offline):
   ```
   ollama pull nomic-embed-text
   ollama pull llama3.2:1b
   ```
3. Phir wahi teen command upar wale chalao. Code apne aap Ollama
   pakad lega — index ka method `ollama:nomic-embed-text` dikhega aur
   jawab model banayega. Dhyaan rahe: index jis method se bana ho,
   sawal bhi usi method se chalta hai, isliye Ollama lagane ke baad
   `build_index.py` ek baar phir chalana.

> Note: Jis machine par ye Case Study test kiya gaya, wahan Ollama
> installed nahi tha, isliye test TF-IDF fallback se hue. Code Ollama
> ke liye poora taiyar hai — upar ke step se chal jayega.

## Test sawal aur natije

| # | Sawal | Natija |
|---|-------|--------|
| 1 | Kya purani noting badli ja sakti hai? | Jawab + Section 1.2 |
| 2 | Jo cheez GeM par milti hai, use kahan se kharidna chahiye? | Jawab + Section 2.3 |
| 3 | Payment kab hoga? | Jawab + Section 2.4 |
| 4 | Chhutti (leave) ke liye application kaise dein? | Exact mana wali line |

Poora output `test_questions.py` chalane par dikhta hai, aur notebook
(`JitendraSharma_CaseStudy.ipynb`) mein bhi wahi asal output rakha hai.

## Files

- `docs/sample_eoffice_policy.txt` — Sample Document 1 (e-Office)
- `docs/sample_gfr_purchase_policy.txt` — Sample Document 2 (GFR)
- `assistant.py` — poora logic (chunk, embedding, index, retrieval, jawab)
- `build_index.py` — Step 1: index banao
- `ask.py` — Step 2: sawal poochho
- `test_questions.py` — 4 test sawal
- `index/vector_index.json` — disk par save local vector index
- `JitendraSharma_CaseStudy.ipynb` — notebook roop, asal output ke saath
