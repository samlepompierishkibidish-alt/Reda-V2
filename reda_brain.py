
# ==========================================
# REDA V2 - AI BRAIN
# Made in Morocco 🇲🇦
# ==========================================

# 1. IDENTITY

REDA_NAME = "REDA"
REDA_VERSION = "2.0"
REDA_CREATOR = "Mohamed Houssam Reda"

print("REDA's brain is starting...")
print("Version:", REDA_VERSION)


# 2. SHORT-TERM MEMORY

Conversation = []

MAX_MEMORY = 20


def remember(Message):
    """Store a message in REDA's temporary memory."""

    Conversation.append(Message)

    # Keep only the latest 20 messages
    if len(Conversation) > MAX_MEMORY:
        Conversation.pop(0)


def show_memory():
    """Display everything in REDA's memory."""

    print("REDA's memory:", Conversation)


def get_memory():
    """Return a copy of REDA's memory."""

    return Conversation.copy()


def clear_memory():
    """Clear REDA's temporary memory."""

    Conversation.clear()
    print("REDA's memory has been cleared.")


# 3. RECEIVE USER MESSAGES

def receive_message():
    """Receive a message from the user."""

    Message = input("You: ")

    remember("User: " + Message)

    return Message


# 4. BASIC RESPONSE

def respond(Message):
    """Give REDA a basic response."""

    if not Message.strip():
        return "Please write something!"

    return "I received your message: " + Message


# 5. TESTING

if __name__ == "__main__":

    print("\nREDA is ready!")

    User_Message = receive_message()

    Response = respond(User_Message)

    print("REDA:", Response)

    print("\nMemory test:")
    show_memory()

