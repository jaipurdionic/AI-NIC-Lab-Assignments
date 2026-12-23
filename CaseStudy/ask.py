"""Step 2: sawal poochho. Example: python3 ask.py "Payment kab hoga?" """
import sys
from assistant import ask

if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or input("Sawal likho: ")
    print(ask(question))
