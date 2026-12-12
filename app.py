from supabase import create_client
import streamlit as st
import requests
import re
import random
from openai import OpenAI
supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)
st.title("REDA V2 - Account")

email = st.text_input("Email")
password = st.text_input("Password", type="password")

if st.button("Sign Up"):
    try:
        result = supabase.auth.sign_up({
            "email": email,
            "password": password
        })
        st.success("Account created! Check your email if confirmation is required.")
    except Exception as e:
        st.error(f"Sign up failed: {e}")

if st.button("Log In"):
    try:
        result = supabase.auth.sign_in_with_password({
            "email": email,
            "password": password
        })
        st.success("Logged in successfully!")
    except Exception as e:
        st.error(f"Login failed: {e}")
try:
    supabase.table("saved_chats").select("id").limit(1).execute()
    st.success("REDA Memory connected!")
except Exception as e:
    st.error(f"Memory connection failed: {e}")
# ==========================================
# REDA V2 - PAGE CONFIGURATION
# ==========================================

st.set_page_config(page_title="REDA V2 🇲🇦")


# ==========================================
# REDA V2 - MEMORY SYSTEM
# ==========================================

if "saved_chats" not in st.session_state:
    st.session_state.saved_chats = {}

if "current_chat" not in st.session_state:
    st.session_state.current_chat = []

if "chat_number" not in st.session_state:
    st.session_state.chat_number = 1


def save_chat():

    if not st.session_state.current_chat:
        return False

    chat_name = f"Chat {st.session_state.chat_number}"

    st.session_state.saved_chats[chat_name] = (
        st.session_state.current_chat.copy()
    )

    st.session_state.chat_number += 1

    return True


# ==========================================
# REDA V2 - SMART ASSISTANT
# Made in Morocco 🇲🇦
# ==========================================

st.title("REDA V2 🇲🇦")
st.write("A smart assistant made in Morocco.")


# ==========================================
# 1. GROQ CONNECTION
# ==========================================

try:
    client = OpenAI(
        api_key=st.secrets["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1"
    )
except Exception:
    client = None


# ==========================================
# 2. PERSONALITY
# ==========================================

Greetings = [
    "hello", "hi", "hey",
    "good morning", "good evening"
]


# ==========================================
# 3. REDA IDENTITY
# ==========================================

REDA_IDENTITY = (
    "You are REDA V2, an independent AI assistant project "
    "created by a Moroccan student. "
    "The creator independently wrote much of the Python code "
    "and received assistance from ChatGPT for debugging and learning. "
    "You were not created by a team of engineers or a company. "
    "Your AI model is provided by Groq. "
    "Never invent a different creator or backstory."
)


# ==========================================
# 4. REDA BRAIN - INTENT DETECTION
# ==========================================

def detect_mode(Question):

    Q = Question.lower()

    EmergencyWords = [
        "emergency", "help me now", "i am in danger",
        "someone is hurt", "accident", "fire",
        "can't breathe", "cannot breathe",
        "having trouble breathing", "choking"
    ]

    if any(word in Q for word in EmergencyWords):
        return "Emergency"

    if any(word in Q for word in [
        "give me exercises", "quiz me",
        "test me", "practice questions",
        "give me a quiz"
    ]):
        return "Exercises"

    if any(word in Q for word in [
        "teach me", "teach", "lesson",
        "explain this lesson", "help me learn"
    ]):
        return "Teacher"

    if any(word in Q for word in [
        "give me advice", "what should i do",
        "i need advice", "help me decide"
    ]):
        return "Advice"

    if any(word in Q for word in [
        "let's talk", "lets talk", "i am bored",
        "i'm bored", "talk to me", "chat with me"
    ]):
        return "Conversation"

    return "Research"


# ==========================================
# 5. GROQ AI BRAIN
# ==========================================

def ai_response(Question, SelectedMode, ExtraInformation=""):

    if client is None:
        return (
            "I couldn't access my AI connection. "
            "Please check the GROQ_API_KEY secret "
            "in Streamlit settings."
        )

    ModeInstructions = {

        "Conversation": (
            "You are REDA V2 in Conversation mode. "
            "Be natural, curious, helpful and conversational. "
            "Respond directly to what the user says. "
            "Remember the previous conversation. "
            "Ask relevant follow-up questions when appropriate. "
            "Avoid repetitive generic answers. "
            "Do not pretend to be human."
        ),

        "Teacher": (
            "You are REDA V2 in Teacher mode. "
            "Teach clearly and step by step. "
            "Use examples and explain difficult concepts simply. "
            "Adapt to a school student's level. "
            "Check understanding when appropriate. "
            "Do not simply give unexplained answers."
        ),

        "Exercises": (
            "You are REDA V2 in Exercises mode. "
            "Create useful exercises about the requested subject. "
            "Give clear instructions and appropriate difficulty. "
            "When the student sends answers, correct them "
            "and explain mistakes. "
            "Do not reveal answers before the student tries."
        ),

        "Advice": (
            "You are REDA V2 in Advice mode. "
            "Give thoughtful, practical and age-appropriate advice. "
            "Understand the situation before making suggestions. "
            "Be respectful and supportive. "
            "Do not pretend every problem has an easy solution."
        ),

        "Research": (
            "You are REDA V2 in Research mode. "
            "Give informative, accurate and well-organized answers. "
            "Explain important facts clearly. "
            "Distinguish established facts from uncertainty. "
            "Never claim to have searched the internet "
            "unless search information was actually provided."
        )
    }

    PreviousMessages = st.session_state.get(
        "messages", []
    )[:-1][-8:]

    History = ""

    for Message in PreviousMessages:

        History += (
            Message["role"] + ": "
            + Message["content"] + "\n"
        )

    InputText = (
        "Previous conversation:\n"
        + History
        + "\nAdditional information:\n"
        + ExtraInformation
        + "\nCurrent message:\n"
        + Question
    )

    try:

        Response = client.responses.create(
            model="openai/gpt-oss-120b",
            instructions=(
                REDA_IDENTITY
                + "\n\n"
                + ModeInstructions[SelectedMode]
            ),
            input=InputText,
            max_output_tokens=900
        )

        return Response.output_text

    except Exception as Error:

        st.error(
            "Groq connection error: "
            + str(Error)
        )

        return (
            "I couldn't generate an answer right now. "
            "Please try again."
        )


# ==========================================
# 6. SEARCH QUERY
# ==========================================

def improve_search_query(Question):

    Q = Question.lower().strip().rstrip("?!. ")

    Match = re.search(
        r"how (?:was|were|is|are) (.+?) "
        r"(?:built|made|constructed)",
        Q
    )

    if Match:
        return Match.group(1) + " construction"

    Q = re.sub(
        r"^(tell me about|information about|"
        r"give me information about|describe)\s+",
        "",
        Q
    )

    Q = re.sub(
        r"^(what is|what are|who is|who are|"
        r"where is|where are|when was|when were)\s+",
        "",
        Q
    )

    return Q.strip()


# ==========================================
# 7. WIKIPEDIA RESEARCH
# ==========================================

def wikipedia_search(Question):

    URL = "https://en.wikipedia.org/w/api.php"

    Headers = {
        "User-Agent": "REDA-V2/1.0 (Educational Project)"
    }

    SearchQuery = improve_search_query(Question)

    Parameters = {
        "action": "query",
        "list": "search",
        "srsearch": SearchQuery,
        "srlimit": 10,
        "format": "json"
    }

    Response = requests.get(
        URL,
        params=Parameters,
        headers=Headers,
        timeout=15
    )

    Response.raise_for_status()

    Results = Response.json()["query"]["search"]

    if not Results:
        return None, None

    StopWords = {
        "of", "in", "the", "a", "an",
        "is", "are", "was", "were",
        "what", "how", "who", "when",
        "where", "why", "about", "tell",
        "me", "and", "or", "to", "for",
        "built", "made", "does", "do"
    }

    SearchWords = set(
        re.findall(r"\b\w+\b", SearchQuery)
    ) - StopWords

    BestResult = None
    BestScore = -1

    for Result in Results:

        TitleWords = set(
            re.findall(
                r"\b\w+\b",
                Result["title"].lower()
            )
        )

        Score = len(SearchWords & TitleWords)

        if SearchWords and SearchWords.issubset(TitleWords):
            Score += 5

        if Score > BestScore:
            BestScore = Score
            BestResult = Result

    if BestResult is None or BestScore == 0:
        return None, None

    ArticleParameters = {
        "action": "query",
        "prop": "extracts",
        "pageids": BestResult["pageid"],
        "explaintext": True,
        "exchars": 12000,
        "format": "json"
    }

    ArticleResponse = requests.get(
        URL,
        params=ArticleParameters,
        headers=Headers,
        timeout=15
    )

    ArticleResponse.raise_for_status()

    Pages = ArticleResponse.json()["query"]["pages"]

    for Page in Pages.values():

        Title = Page.get("title", "")
        Information = Page.get("extract", "")

        if Information:
            return Title, Information

    return None, None


# ==========================================
# 8. TEACHER MODE
# ==========================================

def teacher_mode(Question):

    ExtraInformation = ""

    try:

        Title, Information = wikipedia_search(Question)

        if Information:

            ExtraInformation = (
                "Possible reference material from Wikipedia: "
                + Title + "\n"
                + Information[:5000]
            )

    except requests.RequestException:
        pass

    return ai_response(
        Question,
        "Teacher",
        ExtraInformation
    )


# ==========================================
# 9. EXERCISE MODE
# ==========================================

def exercise_mode(Question):

    Q = Question.lower()

    if "math" in Q or "mathematics" in Q:

        Exercises = []

        for i in range(3):

            A = random.randint(2, 20)
            B = random.randint(2, 20)

            Operator = random.choice(["+", "-", "*"])

            if Operator == "+":
                Answer = A + B

            elif Operator == "-":
                Answer = A - B

            else:
                Answer = A * B

            Exercises.append({
                "question": f"{A} {Operator} {B}",
                "answer": str(Answer)
            })

        st.session_state.exercise_answers = Exercises

        Message = "📝 **Your mathematics exercises!**\n\n"

        for i, Exercise in enumerate(Exercises, 1):

            Message += (
                f"**{i}.** "
                f"{Exercise['question']} = ?\n\n"
            )

        Message += (
            "Send your answers like this:\n"
            "`1. 10, 2. 25, 3. 40`"
        )

        return Message

    if "exercise_answers" in st.session_state:

        Answers = st.session_state.exercise_answers

        Numbers = re.findall(
            r"\d+(?:\.\d+)?",
            Question
        )

        if len(Numbers) == len(Answers):

            Score = 0

            Feedback = "📊 **Your results:**\n\n"

            for i, Exercise in enumerate(Answers):

                Correct = (
                    Numbers[i] == Exercise["answer"]
                )

                if Correct:

                    Score += 1

                    Feedback += (
                        f"{i+1}. Correct! ✅\n\n"
                    )

                else:

                    Feedback += (
                        f"{i+1}. Not quite. "
                        f"The answer is "
                        f"{Exercise['answer']}.\n\n"
                    )

            Feedback += (
                f"**Your score: "
                f"{Score}/{len(Answers)}**"
            )

            del st.session_state.exercise_answers

            return Feedback

    return ai_response(
        Question,
        "Exercises"
    )


# ==========================================
# 10. CONVERSATION MODE
# ==========================================

def conversation_mode(Question):

    return ai_response(
        Question,
        "Conversation"
    )


# ==========================================
# 11. ADVICE MODE
# ==========================================

def advice_mode(Question):

    return ai_response(
        Question,
        "Advice"
    )


# ==========================================
# 12. EMERGENCY MODE
# ==========================================

def emergency_mode(Question):

    return (
        "🚨 **URGENT SITUATION**\n\n"
        "Your safety comes first.\n\n"
        "1. If someone is in immediate danger, contact "
        "local emergency services now.\n"
        "2. Tell a trusted adult or someone nearby who "
        "can help immediately.\n"
        "3. Move away from danger if you can do so safely.\n"
        "4. If someone is seriously ill or injured, get "
        "professional medical help immediately.\n\n"
        "**Important:** REDA cannot replace emergency "
        "services, doctors, or trained responders.\n\n"
        "If you can, tell me briefly what kind of emergency "
        "is happening."
    )


# ==========================================
# 13. REDA BRAIN - MAIN SYSTEM
# ==========================================

def reda_chat(Question, SelectedMode):

    Q = Question.strip().lower()

    DetectedMode = detect_mode(Question)

    if DetectedMode == "Emergency":
        return emergency_mode(Question)

    if Q in Greetings:

        return random.choice([
            "Hello! How can I help you?",
            "Greetings! REDA V2 is ready!",
            "Hello there! What would you like to do?"
        ])

    if Q in ["who are you", "who are you?"]:

        return (
            "I am REDA V2, "
            "a smart assistant made in Morocco! 🇲🇦"
        )

    if Q in ["what is your name", "what's your name"]:

        return "My name is REDA V2!"

    if Q in ["thank you", "thanks"]:

        return "You're welcome! Happy to help."

    # Mathematics calculator

    Pattern = (
        r"(\d+(?:\.\d+)?)\s*"
        r"(times|multiplied by|plus|minus|divided by|\*|\+|-|/)"
        r"\s*(\d+(?:\.\d+)?)"
    )

    Match = re.search(Pattern, Q)

    if Match:

        A = float(Match.group(1))
        Operator = Match.group(2)
        B = float(Match.group(3))

        if Operator in ["times", "multiplied by", "*"]:
            return str(A * B)

        if Operator in ["plus", "+"]:
            return str(A + B)

        if Operator in ["minus", "-"]:
            return str(A - B)

        if Operator in ["divided by", "/"]:

            if B == 0:
                return "You cannot divide by zero!"

            return str(A / B)

    # Remember previous topic

    if Q in [
        "what were we talking about?",
        "what is our topic?"
    ]:

        Topic = st.session_state.get("last_topic")

        if Topic:
            return f"We were discussing {Topic}."

        return "We haven't discussed a topic yet!"

    # Choose the mode

    if SelectedMode == "Teacher":
        return teacher_mode(Question)

    if SelectedMode == "Exercises":
        return exercise_mode(Question)

    if SelectedMode == "Conversation":
        return conversation_mode(Question)

    if SelectedMode == "Advice":
        return advice_mode(Question)

    if SelectedMode == "Emergency":
        return emergency_mode(Question)

    # Research mode

    try:

        Title, Information = wikipedia_search(Question)

        if not Information:
            return ai_response(Question, "Research")

        st.session_state.last_topic = Title

        ExtraInformation = (
            "Wikipedia article title: "
            + Title
            + "\n\nArticle information:\n"
            + Information[:8000]
            + "\n\nUse this material to answer the user's "
            "research question. Do not invent facts. "
            "Mention that the material comes from Wikipedia."
        )

        Answer = ai_response(
            Question,
            "Research",
            ExtraInformation
        )

        return Answer + "\n\nSource: Wikipedia"

    except requests.RequestException:

        return ai_response(
            Question,
            "Research"
        )


# ==========================================
# 14. CHAT INTERFACE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_topic" not in st.session_state:
    st.session_state.last_topic = None


# Sidebar

st.sidebar.title("REDA BRAIN 🧠")

SelectedMode = st.sidebar.selectbox(
    "Choose REDA's mode:",
    [
        "Research",
        "Teacher",
        "Exercises",
        "Conversation",
        "Advice",
        "Emergency"
    ]
)

st.sidebar.write(
    "Choose what you want REDA to help you with."
)


# Memory sidebar

st.sidebar.title("🧠 REDA Memory")

st.sidebar.subheader("Saved Conversations")

for ChatName in st.session_state.saved_chats:
    st.sidebar.write(ChatName)


# Display conversation history

for Message in st.session_state.messages:

    with st.chat_message(Message["role"]):
        st.markdown(Message["content"])


# User input

Question = st.chat_input("Talk to REDA...")


if Question:

    st.session_state.messages.append({
        "role": "user",
        "content": Question
    })

    with st.chat_message("user"):
        st.markdown(Question)

    with st.chat_message("assistant"):

        with st.spinner("REDA is thinking..."):

            Answer = reda_chat(
                Question,
                SelectedMode
            )

        st.markdown(Answer)

    # Save messages to current conversation

    st.session_state.current_chat.append({
        "role": "user",
        "content": Question
    })

    st.session_state.current_chat.append({
        "role": "assistant",
        "content": Answer
    })

    st.session_state.messages.append({
        "role": "assistant",
        "content": Answer
    })


# Save Chat button

if st.button("💾 Save Chat"):

    if save_chat():

        st.success("Chat saved successfully!")

    else:

        st.warning("There are no messages to save.")
