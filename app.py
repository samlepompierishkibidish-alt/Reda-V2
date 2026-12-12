
import streamlit as st
import requests
import re
import random
from openai import OpenAI

client = OpenAI(api_key=st.secrets["OPENAI_API_KEY"])
# ==========================================
# REDA V2 - SMART ASSISTANT
# Made in Morocco 🇲🇦
# ==========================================

st.set_page_config(page_title="REDA V2 🇲🇦")

st.title("REDA V2 🇲🇦")
st.write("A smart assistant made in Morocco.")

# ==========================================
# 1. PERSONALITY
# ==========================================

Greetings = [
    "hello", "hi", "hey",
    "good morning", "good evening"
]

# ==========================================
# 2. REDA BRAIN - INTENT DETECTION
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
# 3. SEARCH QUERY
# ==========================================

def improve_search_query(Question):

    Q = Question.lower().strip().rstrip("?!.")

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
# 4. WIKIPEDIA RESEARCH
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

    # Find the best article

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

    # Retrieve article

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
# 5. TEACHER MODE
# ==========================================

def teacher_mode(Question):

    Title, Information = wikipedia_search(Question)

    if not Information:
        return "I couldn't find a lesson about that topic."

    return (
        f"📚 **Let's learn about {Title}!**\n\n"
        "**Introduction**\n\n"
        f"{Information[:2500]}\n\n"
        "**What you should remember:**\n\n"
        "1. Read the explanation carefully.\n"
        "2. Identify the most important ideas.\n"
        "3. Ask me if something is unclear.\n\n"
        "Would you like exercises about this lesson?"
    )


# ==========================================
# 6. EXERCISE MODE
# ==========================================

def exercise_mode(Question):

    Q = Question.lower()

    # Mathematics exercises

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
            Message += f"**{i}.** {Exercise['question']} = ?\n\n"

        Message += (
            "Send your answers like this:\n"
            "`1. 10, 2. 25, 3. 40`"
        )

        return Message

    # Check mathematics answers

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
                    Feedback += f"{i+1}. Correct! ✅\n\n"
                else:
                    Feedback += (
                        f"{i+1}. Not quite. "
                        f"The answer is {Exercise['answer']}.\n\n"
                    )

            Feedback += f"**Your score: {Score}/{len(Answers)}**"

            del st.session_state.exercise_answers

            return Feedback

    return (
        "📝 **Exercise mode activated!**\n\n"
        "Tell me the subject you want to practise.\n\n"
        "For example:\n"
        "- Give me mathematics exercises.\n"
        "- Quiz me about physics.\n"
        "- Test me on Python loops.\n\n"
        "I can currently generate and correct basic "
        "mathematics exercises. Other subjects need "
        "more exercise-generation features."
    )


# ==========================================
# 7. CONVERSATION MODE
# ==========================================

def conversation_mode(Question):

    Q = Question.lower().strip()

    if Q in Greetings:
        return "Hello! What's on your mind today?"

    if Q in ["how are you", "how are you?"]:
        return "I'm functioning properly! How are you doing?"

    if any(word in Q for word in [
        "i am bored", "i'm bored", "bored"
    ]):
        return (
            "Let's find something interesting to talk about! "
            "What have you been doing today?"
        )

    if any(word in Q for word in [
        "interesting", "cool", "amazing"
    ]):
        return "Glad you find it interesting! What do you think about it?"

    if any(word in Q for word in [
        "sad", "upset", "stressed", "worried"
    ]):
        return (
            "I'm sorry things feel difficult right now. "
            "Would you like to tell me what's happening? "
            "I can listen and help you think through it."
        )

    if Q in ["thank you", "thanks"]:
        return "You're welcome! What shall we talk about next?"

    return (
        "That's interesting! Tell me a little more. "
        "I'd like to understand what you mean."
    )


# ==========================================
# 8. ADVICE MODE
# ==========================================

def advice_mode(Question):

    Q = Question.lower()

    if any(word in Q for word in [
        "school", "study", "homework", "exam"
    ]):
        return (
            "📚 **My advice:**\n\n"
            "1. Start with the most important task.\n"
            "2. Divide large tasks into smaller steps.\n"
            "3. Take short breaks.\n"
            "4. Review what you learned.\n\n"
            "Remember: progress matters more than perfection!"
        )

    if any(word in Q for word in [
        "friend", "friendship", "argument"
    ]):
        return (
            "💡 **My advice:**\n\n"
            "Try to understand both sides of the situation. "
            "Communicate calmly and respectfully. "
            "If someone is treating you badly, speak with "
            "a trusted person."
        )

    if any(word in Q for word in [
        "programming", "coding", "code", "developer"
    ]):
        return (
            "💻 **My advice:**\n\n"
            "Build small projects, practise regularly, "
            "and understand your mistakes instead of "
            "just copying solutions. Debugging is part "
            "of learning!"
        )

    return (
        "💡 I can help you think through your situation.\n\n"
        "Tell me what happened, what you are trying to decide, "
        "and what makes the decision difficult."
    )


# ==========================================
# 9. EMERGENCY MODE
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
# 10. REDA BRAIN - MAIN SYSTEM
# ==========================================

def reda_chat(Question, SelectedMode):

    Q = Question.strip().lower()

    # Emergency detection always has priority

    DetectedMode = detect_mode(Question)

    if DetectedMode == "Emergency":
        return emergency_mode(Question)

    # Personality

    if Q in Greetings:
        return random.choice([
            "Hello! How can I help you?",
            "Greetings! REDA V2 is ready!",
            "Hello there! What would you like to do?"
        ])

    if Q in ["who are you", "who are you?"]:
        return "I am REDA V2, a smart assistant made in Morocco! 🇲🇦"

    if Q in ["what is your name", "what's your name"]:
        return "My name is REDA V2!"

    if Q in ["thank you", "thanks"]:
        return "You're welcome! Happy to help."

    # Mathematics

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

    if Q in ["what were we talking about?", "what is our topic?"]:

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
            return "I couldn't find relevant information."

        st.session_state.last_topic = Title

        return (
            f"🔎 **I found information about {Title}.**\n\n"
            f"{Information[:3500]}\n\n"
            "Source: Wikipedia"
        )

    except requests.RequestException:
        return (
            "I couldn't connect to Wikipedia. "
            "Please check your internet connection."
        )

    except (KeyError, ValueError, TypeError):
        return "I couldn't understand the information received."


# ==========================================
# 11. CHAT INTERFACE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_topic" not in st.session_state:
    st.session_state.last_topic = None

# Mode selector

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

    Answer = reda_chat(Question, SelectedMode)

    st.session_state.messages.append({
        "role": "assistant",
        "content": Answer
    })

    with st.chat_message("assistant"):
        st.markdown(Answer)
