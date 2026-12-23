"""Case Study ke 4 test sawal: 3 ke jawab document mein hain, 1 ka nahi."""
from assistant import ask, build_index, load_index

QUESTIONS = [
    "Kya purani noting badli ja sakti hai?",
    "Jo cheez GeM par milti hai, use kahan se kharidna chahiye?",
    "Payment kab hoga?",
    "Chhutti (leave) ke liye application kaise dein?",
]

if __name__ == "__main__":
    build_index()
    index = load_index()
    print(f"\nIndex method: {index['method']}\n")
    for i, q in enumerate(QUESTIONS, 1):
        print(f"Sawal {i}: {q}")
        print(f"Jawab {i}: {ask(q, index)}\n")
