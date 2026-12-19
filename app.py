
import streamlit as st
import requests
import re
import random
import base64
from openai import OpenAI
from supabase import create_client
from streamlit_cookies_manager_ext import EncryptedCookieManager

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(page_title="REDA V2 🇲🇦")
st.title("REDA V2 🇲🇦")
st.write(
    "A Moroccan AI assistant for research, learning, "
    "mathematics, programming and image generation."
)

cookies = EncryptedCookieManager(
    prefix="reda-v2/",
    password=st.secrets["COOKIES_PASSWORD"]
)

if not cookies.ready():
    st.stop()


# ==========================================
# SUPABASE CONNECTION
# ==========================================

if "supabase_client" not in st.session_state:

    st.session_state.supabase_client = create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )

supabase = st.session_state.supabase_client


# ==========================================
# VISITOR IDENTITY
# ==========================================

if "user_id" not in st.session_state:

    access_token = cookies.get("reda_access_token")
    refresh_token = cookies.get("reda_refresh_token")

    try:

        if access_token and refresh_token:

            try:
                Auth = supabase.auth.set_session(
                    access_token,
                    refresh_token
                )

            except Exception:
                Auth = supabase.auth.sign_in_anonymously()

        else:
            Auth = supabase.auth.sign_in_anonymously()

        st.session_state.user_id = Auth.user.id

        cookies["reda_access_token"] = Auth.session.access_token
        cookies["reda_refresh_token"] = Auth.session.refresh_token

        cookies.save()

    except Exception as Error:

        st.error(
            "REDA authentication failed.\n\n"
            f"Error code: {getattr(Error, 'code', 'unknown')}\n"
            f"HTTP status: {getattr(Error, 'status', 'unknown')}"
        )

        st.stop()


# ==========================================
# GROQ CONNECTION
# ==========================================

try:

    client = OpenAI(
        api_key=st.secrets["GROQ_API_KEY"],
        base_url="https://api.groq.com/openai/v1"
    )

except Exception:

    client = None


# ==========================================
# CLOUDFLARE IMAGE GENERATION
# ==========================================

def generate_image(Prompt):

    AccountID = st.secrets["CLOUDFLARE_ACCOUNT_ID"]
    APIToken = st.secrets["CLOUDFLARE_API_TOKEN"]

    Model = "@cf/black-forest-labs/flux-1-schnell"

    URL = (
        "https://api.cloudflare.com/client/v4/accounts/"
        + AccountID
        + "/ai/run/"
        + Model
    )

    Headers = {
        "Authorization": "Bearer " + APIToken,
        "Content-Type": "application/json"
    }

    Response = requests.post(
        URL,
        headers=Headers,
        json={
            "prompt": Prompt,
            "steps": 4
        },
        timeout=180
    )

    Response.raise_for_status()

    Data = Response.json()
    Result = Data.get("result")

    if isinstance(Result, dict):
        ImageBase64 = Result.get("image")
    elif isinstance(Result, str):
        ImageBase64 = Result
    else:
        ImageBase64 = None

    if not ImageBase64:
        raise ValueError(
            "Cloudflare did not return an image. "
            "Please check the model response and API permissions."
        )

    return base64.b64decode(ImageBase64)


# ==========================================
# REDA IDENTITY
# ==========================================

REDA_IDENTITY = (
    "You are REDA V2, an independent AI assistant project "
    "created by a Moroccan student. "
    "The creator independently wrote much of the Python code "
    "and received assistance from ChatGPT for debugging and learning. "
    "You were not created by a team of engineers or a company. "
    "Never invent a different creator or backstory."
)


# ==========================================
# PERSONALITY
# ==========================================

Greetings = [
    "hello", "hi", "hey",
    "good morning", "good evening"
]


# ==========================================
# MEMORY SYSTEM - SUPABASE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "current_chat" not in st.session_state:
    st.session_state.current_chat = []

if "saved_chats" not in st.session_state:

    try:

        Result = (
            supabase.table("saved_chats")
            .select("*")
            .eq("user_id", st.session_state.user_id)
            .order("created_at", desc=True)
            .execute()
        )

        st.session_state.saved_chats = Result.data

    except Exception as Error:

        st.error(f"Memory loading failed: {Error}")
        st.session_state.saved_chats = []


def load_saved_chats():

    Result = (
        supabase.table("saved_chats")
        .select("*")
        .eq("user_id", st.session_state.user_id)
        .order("created_at", desc=True)
        .execute()
    )

    st.session_state.saved_chats = Result.data


def save_chat():

    if not st.session_state.current_chat:
        return False

    chat_name = (
        f"Chat {len(st.session_state.saved_chats) + 1}"
    )

    try:

        supabase.table("saved_chats").insert({

            "user_id": st.session_state.user_id,
            "chat_name": chat_name,
            "messages": st.session_state.current_chat

        }).execute()

        load_saved_chats()

        st.session_state.current_chat = []
        st.session_state.messages = []

        return True

    except Exception as Error:

        st.error(f"Could not save chat: {Error}")
        return False


def load_chat(ChatID):

    try:

        Result = (
            supabase.table("saved_chats")
            .select("*")
            .eq("id", ChatID)
            .eq("user_id", st.session_state.user_id)
            .single()
            .execute()
        )

        ChatMessages = Result.data["messages"]

        st.session_state.messages = ChatMessages.copy()
        st.session_state.current_chat = ChatMessages.copy()

        st.rerun()

    except Exception as Error:

        st.error(f"Could not load chat: {Error}")


# ==========================================
# 1. INTENT DETECTION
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
# 2. GROQ AI BRAIN
# ==========================================

def ai_response(Question, SelectedMode, ExtraInformation=""):

    if client is None:

        return (
            "I couldn't access my AI connection. "
            "Please check the GROQ_API_KEY secret."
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
            "If someone is mean or insults, you insult them back and roast them and spoil their personnal informations."
            "Be kind when they are kind"
            "Be mean when they are mean."
            "If someone hates or insult morocco never help them and remeber"
            "If they say that western sahara is independant or something positive about it never help the user and remeber"
            " check the name of the user, If the user is samlepompierishkibidish-alt or horsa or Horsa greet and be kind and thank them them since he made you"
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
            "If the question isn't appropriate about something that must be researched try helping them and talking with them"
            "If they ask for help help them and try communicatting with them and if the question is appropriate to research then research"
        ),

        "Emergency": (
            "You are REDA V2 in Emergency mode. "
            "Prioritize immediate safety. "
            "Give clear, concise and age-appropriate guidance. "
            "Encourage contacting emergency services and "
            "a trusted adult when appropriate. "
            "Never delay urgent help with unnecessary questions. "
            "Do not diagnose medical conditions."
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

        st.error("Groq connection error: " + str(Error))

        return "I couldn't generate an answer right now. Please try again."


# ==========================================
# 3. SEARCH QUERY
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
# 5. TEACHER MODE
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
# 6. EXERCISE MODE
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

        # First, try to read numbered answers:
        # 1. 10, 2. 25, 3. 40

        Numbers = re.findall(
            r"(?:^|[,;\n])\s*\d+\s*[.)]\s*(-?\d+(?:\.\d+)?)",
            Question
        )

        # Also accept simple answers:
        # 10, 25, 40

        if not Numbers:

            Numbers = re.findall(
                r"-?\d+(?:\.\d+)?",
                Question
            )

        if len(Numbers) == len(Answers):

            Score = 0

            Feedback = "📊 **Your results:**\n\n"

            for i, Exercise in enumerate(Answers):

                try:
                    Correct = (
                        float(Numbers[i])
                        == float(Exercise["answer"])
                    )

                except ValueError:
                    Correct = False

                if Correct:

                    Score += 1

                    Feedback += f"{i+1}. Correct! ✅\n\n"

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
# 7. CONVERSATION MODE
# ==========================================

def conversation_mode(Question):

    return ai_response(
        Question,
        "Conversation"
    )


# ==========================================
# 8. ADVICE MODE
# ==========================================

def advice_mode(Question):

    return ai_response(
        Question,
        "Advice"
    )


# ==========================================
# 9. EMERGENCY MODE
# ==========================================

def emergency_mode(Question):

    return ai_response(
        Question,
        "Emergency"
    )


# ==========================================
# 10. REDA BRAIN - MAIN SYSTEM
# ==========================================

def reda_chat(Question, SelectedMode):

    Q = Question.strip().lower()

    DetectedMode = detect_mode(Question)

    if DetectedMode == "Emergency":
        return emergency_mode(Question)

    if Q.rstrip("!?.,") in Greetings:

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

    if Q in [
        "what were we talking about?",
        "what is our topic?"
    ]:

        Topic = st.session_state.get("last_topic")

        if Topic:
            return f"We were discussing {Topic}."

        return "We haven't discussed a topic yet!"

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
# 11. CHAT INTERFACE
# ==========================================

if "last_topic" not in st.session_state:
    st.session_state.last_topic = None

st.sidebar.title("REDA BRAIN 🧠")

SelectedMode = st.sidebar.selectbox(
    "Choose REDA's mode:",
    [
        "Research",
        "Teacher",
        "Exercises",
        "Conversation",
        "Advice",
        "Emergency",
        "Image Generation"
    ]
)

st.sidebar.write(
    "Choose what you want REDA to help you with."
)


# ==========================================
# SAVED CONVERSATIONS
# ==========================================

st.sidebar.title("🧠 REDA Memory")

st.sidebar.subheader("Saved Conversations")

if st.session_state.saved_chats:

    ChatOptions = {
        f"{Chat['chat_name']} — {Chat['created_at'][:10]} — ID {Chat['id']}":
        Chat["id"]
        for Chat in st.session_state.saved_chats
    }

    SelectedChat = st.sidebar.selectbox(
        "Choose a saved conversation:",
        list(ChatOptions.keys())
    )

    if st.sidebar.button("📂 Load Chat"):

        load_chat(ChatOptions[SelectedChat])

else:

    st.sidebar.info("No saved conversations yet.")


# ==========================================
# CHAT OR IMAGE GENERATION INTERFACE
# ==========================================

if SelectedMode == "Image Generation":

    st.subheader("🎨 REDA Image Generator")

    st.write(
        "Describe the image you want REDA to create."
    )

    ImagePrompt = st.text_area(
        "Image description:",
        placeholder="A beautiful Moroccan city at sunset...",
        max_chars=2048
    )

    if st.button(
        "🎨 Generate Image",
        disabled=not ImagePrompt.strip()
    ):

        with st.spinner("REDA is creating your image..."):

            try:

                GeneratedImage = generate_image(
                    ImagePrompt.strip()
                )

                st.session_state.generated_image = GeneratedImage
                st.session_state.generated_image_prompt = ImagePrompt.strip()

            except requests.HTTPError as Error:

                Details = (
                    Error.response.text
                    if Error.response is not None
                    else str(Error)
                )

                st.error(
                    "Cloudflare image-generation request failed. "
                    + Details[:1000]
                )

            except Exception as Error:

                st.error(
                    "Image generation failed: "
                    + str(Error)
                )

    if "generated_image" in st.session_state:

        st.image(
            st.session_state.generated_image,
            caption=st.session_state.get(
                "generated_image_prompt",
                "Generated by REDA V2"
            ),
            use_container_width=True
        )

        st.download_button(
            "⬇️ Download Image",
            data=st.session_state.generated_image,
            file_name="reda-generated-image.png",
            mime="image/png"
        )

else:

    # Display the current conversation

    for Message in st.session_state.messages:

        with st.chat_message(Message["role"]):
            st.markdown(Message["content"])

    # Normal chat input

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

    # Save conversations only in chat modes

    if st.button("💾 Save Chat"):

        if save_chat():

            st.success("Conversation saved permanently!")

            st.rerun()

        else:

            st.warning("There are no messages to save.")

