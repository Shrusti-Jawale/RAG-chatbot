import json, os

def get_file(session_id):
    return f"chat_{session_id}.json"


def load_history(session_id):
    file = get_file(session_id)

    if not os.path.exists(file):
        return []

    try:
        with open(file, "r") as f:
            return json.load(f)
    except:
        return []


def add_chat(question, answer, person, session_id):
    file = get_file(session_id)
    history = load_history(session_id)

    history.append({
        "question": question,
        "answer": answer,
        "person": person
    })

    with open(file, "w") as f:
        json.dump(history[-3:], f, indent=2)


def get_history(session_id):
    return load_history(session_id)