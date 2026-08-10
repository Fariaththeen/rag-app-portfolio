import sys
from rag_app.pipeline import ask
import uuid

if __name__ == "__main__":
    # Generate a random session ID for this terminal session
    session_id = str(uuid.uuid4())
    
    print("=== Portfolio Chatbot ===")
    print("Type 'exit' to quit.\n")
    
    while True:
        question = input("You: ")
        if question.lower() in ['exit', 'quit']:
            break
            
        result = ask(question, session_id=session_id)
        
        print(f"\n[Rewritten Query]: {result['rewritten_question']}")
        print(f"Bot: {result['answer']}")
        
        print("\n--- Sources ---")
        for i, doc in enumerate(result['sources'], 1):
            print(f"  [{i}] {doc.metadata.get('source', '?')}")
        print("-" * 40 + "\n")