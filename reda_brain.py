# REDA V2 - AI BRAIN
# Made in Morocco 🇲🇦

REDA_NAME = "REDA"
REDA_VERSION = "2.0"
REDA_CREATOR = "Mohamed Houssam Reda"

print("REDA's brain is starting...")
print("Version:", REDA_VERSION)
# REDA's short-term memory

Conversation = []

def remember(Message):
    Conversation.append(Message)

def show_memory():
    print("REDA's memory:", Conversation)
  remember("Hello REDA!")
remember("I am from Morocco.")
remember("I am building my own AI.")

show_memory()
