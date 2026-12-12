
import streamlit as st
import requests
import re
import random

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

def detect_intent(Question):
    Q = Question.lower().strip()

    if any(word in Q for word in [
        "every", "all", "list", "names of"
    ]):
        return "list"

    elif any(word in Q for word in [
        "why", "causes", "cause"
    ]):
        return "causes"

    elif any(word in Q for word in [
        "compare", "difference between"
    ]):
        return "comparison"

    elif any(word in Q for word in [
        "explain", "how does", "how do"
    ]):
        return "explanation"

    elif Q.startswith(("what is", "what are")):
        return "definition"

    return "general"


# ==========================================
# 2. IMPROVE SEARCH QUERY
# ==========================================


def improve_search_query(Question):
    Q = Question.lower().strip()
    Intent = detect_intent(Question)

    # Questions about composition
    Match = re.search(
        r"(?:what is\s+)?(.+?)\s+(?:is\s+)?made of(?:\s+what)?\s*\??$",
        Q
    )

    if Match:
        Topic = Match.group(1)
        Topic = re.sub(r"\b(a|an|the)\b", "", Topic).strip()
        return Topic + " structure composition"

    # List requests
    if Intent == "list":

        if "planet" in Q and "solar system" in Q:
            return "planets of the Solar System"

        Q = re.sub(r"\b(every|all)\b", "", Q)
        Q = re.sub(r"\blist\s+of\b|\bnames\s+of\b", "", Q)

        return "list of " + Q.strip()

    elif Intent == "causes":
        return "causes of " + Q.replace("why", "").strip()

    elif Intent == "comparison":
        return Q + " comparison"

    elif Intent == "explanation":
        return Q + " explanation"

    return Question



# ==========================================
# 3. WIKIPEDIA SEARCH
# ==========================================

def wikipedia_search(Question):

    URL = "https://en.wikipedia.org/w/api.php"

    Headers = {
        "User-Agent": "REDA-V2/1.0 (Educational Python Project)"
    }

    Intent = detect_intent(Question)
    SearchQuery = improve_search_query(Question)

    Parameters = {
        "action": "query",
        "list": "search",
        "srsearch": SearchQuery,
        "srlimit": 5,
        "format": "json"
    }

    Response = requests.get(
        URL,
        params=Parameters,
        headers=Headers,
        timeout=15
    )

    Response.raise_for_status()

    Data = Response.json()
    Results = Data["query"]["search"]

    if not Results:
        return "I couldn't find information about that."

    # Select the most relevant search result

    QuestionWords = set(
        re.findall(r"\b\w+\b", Question.lower())
    )

    StopWords = {
        "of", "in", "the", "a", "an",
        "is", "are", "list", "every", "all"
    }

    QuestionWords = {
        word.rstrip("s")
        for word in QuestionWords
        if word not in StopWords
    }

    BestResult = Results[0]
    BestScore = -1

    for Result in Results:

        TitleWords = set(
            re.findall(
                r"\b\w+\b",
                Result["title"].lower()
            )
        )

        TitleWords = {
            word.rstrip("s")
            for word in TitleWords
        }

        Score = len(QuestionWords & TitleWords)

        if Intent == "list" and Result["title"].lower().startswith("list of"):
            Score += 3

        if Score > BestScore:
            BestScore = Score
            BestResult = Result

    # Retrieve the full article

    ArticleParameters = {
        "action": "query",
        "prop": "extracts",
        "pageids": BestResult["pageid"],
        "exintro": False,
        "explaintext": True,
        "exchars": 10000,
        "format": "json"
    }

    ArticleResponse = requests.get(
        URL,
        params=ArticleParameters,
        headers=Headers,
        timeout=15
    )

    ArticleResponse.raise_for_status()

    ArticleData = ArticleResponse.json()
    Pages = ArticleData["query"]["pages"]

    for Page in Pages.values():

        Information = Page.get(
            "extract", "No information found."
        )

        Title = Page["title"]

        if Information:
            return (
                f"I found information about {Title}.\n\n"
                f"Here is what I learned:\n{Information}\n\n"
                "Source: Wikipedia"
            )

    return "I found the article, but it contains no information."


# ==========================================
# 4. REDA CHAT
# ==========================================

def reda_chat(Question):

    LowerQuestion = Question.strip().lower()

    # Greetings

    if LowerQuestion in Greetings:
        return random.choice([
            "Hello! How can I help you?",
            "Greetings! What would you like to learn?",
            "Hello there! REDA V2 is ready!"
        ])

    if LowerQuestion in ["how are you?", "how are you"]:
        return "I'm functioning properly! Ready to help."

    if LowerQuestion in ["thank you", "thanks"]:
        return "You're welcome! Happy to help."

    if LowerQuestion in ["who are you?", "who are you"]:
        return "I am REDA V2, a smart assistant made in Morocco!"

    if LowerQuestion in ["what is your name?", "what's your name?"]:
        return "My name is REDA V2!"

    # Basic conversation

    if LowerQuestion in [
        "what were we talking about?",
        "what did i ask you?",
        "what was my last question?"
    ]:
        Previous = st.session_state.get(
            "last_topic", None
        )

        if Previous:
            return f"We were discussing: {Previous}"

        return "We haven't discussed a topic yet!"

    # Mathematics

    Pattern = r"(\d+(?:\.\d+)?)\s*(times|multiplied by|plus|minus|divided by|\*|\+|-|/)\s*(\d+(?:\.\d+)?)"

    Match = re.search(Pattern, LowerQuestion)

    if Match:

        Number1 = float(Match.group(1))
        Operator = Match.group(2)
        Number2 = float(Match.group(3))

        if Operator in ["times", "multiplied by", "*"]:
            Answer = Number1 * Number2

        elif Operator in ["plus", "+"]:
            Answer = Number1 + Number2

        elif Operator in ["minus", "-"]:
            Answer = Number1 - Number2

        elif Operator in ["divided by", "/"]:

            if Number2 == 0:
                return "You cannot divide by zero!"

            Answer = Number1 / Number2

        return str(Answer)

    # Follow-up questions

    FollowUps = [
        "tell me more",
        "explain more",
        "why?",
        "why",
        "continue",
        "more information"
    ]

    if LowerQuestion in FollowUps:

        Previous = st.session_state.get(
            "last_topic", None
        )

        if Previous:
            Question = Previous

        else:
            return "What topic would you like me to explain?"

    # Wikipedia

    try:
        Answer = wikipedia_search(Question)

        st.session_state.last_topic = Question

        return Answer

    except requests.RequestException as Error:
        return f"Connection error: {Error}"

    except (KeyError, ValueError, TypeError):
        return "I couldn't understand the information received."


# ==========================================
# 5. CHAT INTERFACE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_topic" not in st.session_state:
    st.session_state.last_topic = None

# Display conversation history

for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# User input

Question = st.chat_input("Ask REDA something...")

if Question:

    st.session_state.messages.append({
        "role": "user",
        "content": Question
    })

    with st.chat_message("user"):
        st.markdown(Question)

    Answer = reda_chat(Question)

    st.session_state.messages.append({
        "role": "assistant",
        "content": Answer
    })

    with st.chat_message("assistant"):
        st.markdown(Answer)

