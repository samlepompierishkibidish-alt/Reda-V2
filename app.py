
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
        "explain", "how does", "how do",
        "how was", "how were", "how is"
    ]):
        return "explanation"

    elif Q.startswith(("what is", "what are")):
        return "definition"

    return "general"


# ==========================================
# 2. UNDERSTAND THE SEARCH QUESTION
# ==========================================

def improve_search_query(Question):

    Q = Question.lower().strip()
    Q = Q.rstrip("?.!")

    # Example:
    # How was the Burj Khalifa built?
    # becomes:
    # burj khalifa construction

    Match = re.search(
        r"how (?:was|were|is|are) (.+?) "
        r"(?:built|made|constructed)",
        Q
    )

    if Match:
        return Match.group(1).strip() + " construction"

    # Example:
    # Tell me about Morocco
    # becomes:
    # morocco

    Q = re.sub(
        r"^(tell me about|information about|"
        r"give me information about|describe)\s+",
        "",
        Q
    )

    # Remove common question beginnings

    Q = re.sub(
        r"^(what is|what are|who is|who are)\s+",
        "",
        Q
    )

    Q = re.sub(
        r"^(where is|where are|when was|when were)\s+",
        "",
        Q
    )

    Intent = detect_intent(Question)

    if Intent == "list":

        Q = re.sub(r"\b(every|all)\b", "", Q)
        Q = re.sub(
            r"\blist\s+of\b|\bnames\s+of\b",
            "",
            Q
        )

        return "list of " + Q.strip()

    elif Intent == "causes":

        Q = re.sub(r"\bwhy\b", "", Q)
        return "causes of " + Q.strip()

    elif Intent == "comparison":

        return Q + " comparison"

    elif Intent == "explanation":

        return Q + " explanation"

    return Q.strip()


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

    Data = Response.json()
    Results = Data["query"]["search"]

    if not Results:
        return "I couldn't find information about that topic."

    # --------------------------------------
    # Select the most relevant article
    # --------------------------------------

    StopWords = {
        "of", "in", "the", "a", "an",
        "is", "are", "was", "were",
        "what", "how", "who", "when",
        "where", "why", "about", "tell",
        "me", "and", "or", "to", "for",
        "all", "every", "list", "built",
        "made", "does", "do"
    }

    SearchWords = set(
        re.findall(r"\b\w+\b", SearchQuery.lower())
    )

    SearchWords = {
        word.rstrip("s")
        for word in SearchWords
        if word not in StopWords
    }

    BestResult = None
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

        Score = len(SearchWords & TitleWords)

        # Give a bonus to titles containing the main topic

        if SearchWords and SearchWords.issubset(TitleWords):
            Score += 5

        if Intent == "list":
            if Result["title"].lower().startswith("list of"):
                Score += 3

        if Score > BestScore:
            BestScore = Score
            BestResult = Result

    if BestResult is None or BestScore == 0:
        return "I couldn't find a relevant article."

    # --------------------------------------
    # Retrieve the article
    # --------------------------------------

    ArticleParameters = {
        "action": "query",
        "prop": "extracts",
        "pageids": BestResult["pageid"],
        "exintro": False,
        "explaintext": True,
        "exchars": 15000,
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

        Information = Page.get("extract", "")
        Title = Page.get("title", "Unknown topic")

        if not Information:
            continue

        # ----------------------------------
        # Find paragraphs relevant to question
        # ----------------------------------

        Paragraphs = re.split(
            r"\n\s*\n",
            Information
        )

        QuestionWords = set(
            re.findall(
                r"\b\w+\b",
                Question.lower()
            )
        )

        QuestionWords -= StopWords

        ScoredParagraphs = []

        for Paragraph in Paragraphs:

            Paragraph = Paragraph.strip()

            if len(Paragraph) < 100:
                continue

            ParagraphWords = set(
                re.findall(
                    r"\b\w+\b",
                    Paragraph.lower()
                )
            )

            Score = len(
                QuestionWords & ParagraphWords
            )

            # Construction-related questions

            if "construction" in SearchQuery:
                ConstructionWords = {
                    "construction", "built",
                    "building", "concrete",
                    "engineer", "design",
                    "tower", "architect",
                    "steel", "foundation"
                }

                Score += len(
                    ConstructionWords & ParagraphWords
                )

            ScoredParagraphs.append(
                (Score, Paragraph)
            )

        # Sort the most relevant paragraphs first

        ScoredParagraphs.sort(
            key=lambda Item: Item[0],
            reverse=True
        )

        RelevantParagraphs = [
            Paragraph
            for Score, Paragraph in ScoredParagraphs[:3]
            if Score > 0
        ]

        if not RelevantParagraphs:
            RelevantParagraphs = Paragraphs[:3]

        Answer = "\n\n".join(
            RelevantParagraphs
        )

        # Keep the response readable

        Answer = Answer[:3500]

        return (
            f"I found information about {Title}.\n\n"
            f"{Answer}\n\n"
            "Source: Wikipedia"
        )

    return "I found the article, but it contains no information."


# ==========================================
# 4. CONVERSATION MEMORY
# ==========================================

def extract_topic(Question):

    Q = Question.strip().rstrip("?.!")

    # Example:
    # How was Burj Khalifa built?
    # Topic: Burj Khalifa

    Match = re.search(
        r"how (?:was|were|is|are) (.+?) "
        r"(?:built|made|constructed)",
        Q,
        re.IGNORECASE
    )

    if Match:
        return Match.group(1).strip()

    # Extract subjects after "of" or "about"

    Match = re.search(
        r"\b(?:of|about)\s+(.+)$",
        Q,
        re.IGNORECASE
    )

    if Match:
        return Match.group(1).strip()

    # Remove common question beginnings

    Q = re.sub(
        r"^(tell me about|information about|describe|explain)\s+",
        "",
        Q,
        flags=re.IGNORECASE
    )

    Q = re.sub(
        r"^(what is|what are|who is|who are)\s+",
        "",
        Q,
        flags=re.IGNORECASE
    )

    return Q.strip()


def resolve_follow_up(Question, PreviousTopic):

    Q = Question.strip().lower()

    if not PreviousTopic:
        return Question, False

    # Requests for more information

    MoreQuestions = [
        "tell me more",
        "explain more",
        "continue",
        "more information"
    ]

    if Q in MoreQuestions:
        return f"tell me more about {PreviousTopic}", True

    # Questions about something belonging to the topic

    Match = re.search(
        r"^(?:what about|what is|what are|and)\s+"
        r"(?:its|their|his|her)\s+(.+?)\??$",
        Q
    )

    if Match:
        Subject = Match.group(1)
        return f"{Subject} of {PreviousTopic}", True

    # Questions about common properties

    Match = re.fullmatch(
        r"(?:what is |what are |and )?(?:the )?"
        r"(population|capital|currency|history|location|"
        r"climate|area|language|purpose|function|height|"
        r"size|designer|architect|date|cost)\??",
        Q
    )

    if Match:
        Subject = Match.group(1)
        return f"{Subject} of {PreviousTopic}", True

    # Questions using pronouns

    if re.fullmatch(r"how tall is it\??", Q):
        return f"height of {PreviousTopic}", True

    if re.fullmatch(r"where is it\??", Q):
        return f"location of {PreviousTopic}", True

    if re.fullmatch(r"when was it built\??", Q):
        return f"construction date of {PreviousTopic}", True

    if re.fullmatch(r"who designed it\??", Q):
        return f"designer of {PreviousTopic}", True

    if Q in ["why", "why?"]:
        return f"why {PreviousTopic}", True

    return Question, False


# ==========================================
# 5. REDA CHAT
# ==========================================

def reda_chat(Question):

    OriginalQuestion = Question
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

    # --------------------------------------
    # Conversation memory
    # --------------------------------------

    if LowerQuestion in [
        "what were we talking about?",
        "what did i ask you?",
        "what was my last question?"
    ]:

        Previous = st.session_state.get("last_topic")
        LastQuestion = st.session_state.get("last_question")

        if "last question" in LowerQuestion or "what did i ask" in LowerQuestion:

            if LastQuestion:
                return f"Your last question was: {LastQuestion}"

        if Previous:
            return f"We were discussing: {Previous}"

        return "We haven't discussed a topic yet!"

    # --------------------------------------
    # Mathematics
    # --------------------------------------

    Pattern = (
        r"(\d+(?:\.\d+)?)\s*"
        r"(times|multiplied by|plus|minus|divided by|\*|\+|-|/)"
        r"\s*(\d+(?:\.\d+)?)"
    )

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

    # --------------------------------------
    # Understand follow-up questions
    # --------------------------------------

    PreviousTopic = st.session_state.get("last_topic")

    Question, IsFollowUp = resolve_follow_up(
        Question,
        PreviousTopic
    )

    # --------------------------------------
    # Search for information
    # --------------------------------------

    try:

        Answer = wikipedia_search(Question)

        if not IsFollowUp:
            st.session_state.last_topic = extract_topic(
                OriginalQuestion
            )

        st.session_state.last_question = OriginalQuestion

        return Answer

    except requests.RequestException:
        return (
            "I couldn't connect to Wikipedia. "
            "Please check your internet connection."
        )

    except (KeyError, ValueError, TypeError):
        return "I couldn't understand the information received."


# ==========================================
# 6. CHAT INTERFACE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_topic" not in st.session_state:
    st.session_state.last_topic = None

if "last_question" not in st.session_state:
    st.session_state.last_question = None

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
