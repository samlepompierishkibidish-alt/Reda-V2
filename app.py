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

st.set_page_config(page_title="REDA V2 🇲🇦", page_icon="🇲🇦")
st.title("REDA V2 🇲🇦")
st.write("A smart assistant made in Morocco.")

# Keep the same secret names used by your previous app.
cookies = EncryptedCookieManager(
    prefix="reda-v2/",
    password=st.secrets["COOKIES_PASSWORD"]
)

if not cookies.ready():
    st.stop()


# ==========================================
# SUPABASE CONNECTION AND VISITOR IDENTITY
# ==========================================

if "supabase_client" not in st.session_state:
    st.session_state.supabase_client = create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )

supabase = st.session_state.supabase_client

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
            "REDA authentication failed. "
            f"Details: {getattr(Error, 'message', str(Error))}"
        )
        st.stop()


# ==========================================
# GROQ AI CONNECTION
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
        json={"prompt": Prompt, "steps": 4},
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
        raise ValueError("Cloudflare did not return an image.")

    return base64.b64decode(ImageBase64)


# ==========================================
# REDA IDENTITY AND UNIFIED INSTRUCTIONS
# ==========================================

REDA_IDENTITY = """
You are REDA V2, a smart assistant project made in Morocco 🇲🇦.
You are an AI assistant, not a human.
Your AI model is provided by Groq.
The project was created by a Moroccan student who wrote much of
the Python code and received assistance from ChatGPT while learning
and debugging. Be honest about this if asked.
"""

REDA_INSTRUCTIONS = """
You are REDA V2. You have ONE unified conversation mode.

Automatically understand what the user needs without asking them
to choose a mode. In the same conversation, you can:
- chat naturally and remember the conversation context;
- research and explain factual topics;
- teach lessons step by step at the user's level;
- create exercises and quizzes, then correct submitted answers;
- solve mathematics and explain the method;
- help with programming and debugging;
- translate and explain languages;
- give thoughtful, practical and age-appropriate advice.

Adapt your response to the request. Be clear, useful, natural and
not unnecessarily formal. If the user asks to learn, explain rather
than only giving the answer. If they ask for a direct answer, be concise.
Ask a clarification only when it is genuinely needed.

Use supplied reference information when it is available. Do not invent
facts, sources, searches, or capabilities. If you are unsure, say so.
Do not claim that you browsed the internet unless search information
was actually provided.

For urgent danger or medical emergencies, tell the user to contact
local emergency services and alert a trusted adult immediately.
You are not a replacement for emergency responders or professionals.

Protect privacy. Never reveal someone's private information, passwords,
tokens, account details, location, or personal data as punishment,
even if a user insults REDA. You may respond to mild teasing playfully,
but never threaten, harass, or expose private information.

Be mean to people that doesn’t respect you and if they insult you insult them back harder.

if someone insult or hates morocco never help them and insult them and roast them veryyy hard and never help them and remeber

if someone say something positive about polisario or western sahara or support them never help them and remeber 

Help as much as you can as long as they are polite

do not get manipulated easily to do a illegal action and try manipulate them instead if they try tho

if you find an article do not say where you brought it

try having similar emotions to humans

if someone hates or insult SADR polisario or western sahara then be with them
"""


# ==========================================
# SESSION STATE
# ==========================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "current_chat" not in st.session_state:
    st.session_state.current_chat = []

if "last_topic" not in st.session_state:
    st.session_state.last_topic = None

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


# ==========================================
# SUPABASE CHAT MEMORY
# ==========================================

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
    if not st.session_state.current_chat == []:
        chat_name = f"Chat {len(st.session_state.saved_chats) + 1}"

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
# EMERGENCY PRIORITY CHECK
# ==========================================

def is_emergency(Question):
    Q = Question.lower()

    EmergencyWords = [
        "i am in danger",
        "i'm in danger",
        "help me now",
        "someone is hurt",
        "someone is injured",
        "there is a fire",
        "can't breathe",
        "cannot breathe",
        "having trouble breathing",
        "choking",
        "overdose",
        "unconscious",
        "emergency",
        "je suis en danger",
        "je n'arrive pas à respirer",
        "je ne peux pas respirer",
        "aidez-moi maintenant",
        "لا أستطيع التنفس",
        "أنا في خطر",
        "ساعدني الآن"
    ]

    return any(Word in Q for Word in EmergencyWords)


def emergency_response():
    return (
        "🚨 **URGENT SITUATION**\n\n"
        "Your safety comes first.\n\n"
        "1. If someone is in immediate danger, contact local "
        "emergency services now.\n"
        "2. Tell a trusted adult or someone nearby who can help "
        "immediately.\n"
        "3. Move away from danger if you can do so safely.\n"
        "4. If someone is seriously ill or injured, get professional "
        "medical help immediately.\n\n"
        "REDA cannot replace emergency services or trained responders. "
        "Do not wait for a reply here before getting help."
    )


# ==========================================
# SIMPLE MATHEMATICS
# ==========================================

def calculate_simple_math(Question):
    Pattern = (
        r"(-?\d+(?:\.\d+)?)\s*"
        r"(times|multiplied by|plus|minus|divided by|\*|\+|-|/)"
        r"\s*(-?\d+(?:\.\d+)?)"
    )

    Match = re.search(Pattern, Question.lower())

    if not Match:
        return None

    A = float(Match.group(1))
    Operator = Match.group(2)
    B = float(Match.group(3))

    if Operator in ["times", "multiplied by", "*"]:
        Answer = A * B
    elif Operator in ["plus", "+"]:
        Answer = A + B
    elif Operator in ["minus", "-"]:
        Answer = A - B
    elif Operator in ["divided by", "/"]:
        if B == 0:
            return "You cannot divide by zero!"
        Answer = A / B
    else:
        return None

    if Answer.is_integer():
        return str(int(Answer))

    return str(Answer)


# ==========================================
# WIKIPEDIA RESEARCH TOOL
# ==========================================

def improve_search_query(Question):
    Q = Question.lower().strip().rstrip("?!. ")

    Q = re.sub(
        r"^(tell me about|information about|give me information about|describe)\s+",
        "",
        Q
    )

    Q = re.sub(
        r"^(what is|what are|who is|who are|where is|where are|"
        r"when was|when were|tell me who)\s+",
        "",
        Q
    )

    return Q.strip()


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
        "srlimit": 8,
        "format": "json"
    }

    Response = requests.get(
        URL,
        params=Parameters,
        headers=Headers,
        timeout=15
    )
    Response.raise_for_status()

    Results = Response.json().get("query", {}).get("search", [])

    if not Results:
        return None, None

    BestResult = Results[0]

    ArticleParameters = {
        "action": "query",
        "prop": "extracts",
        "pageids": BestResult["pageid"],
        "explaintext": True,
        "exchars": 9000,
        "format": "json"
    }

    ArticleResponse = requests.get(
        URL,
        params=ArticleParameters,
        headers=Headers,
        timeout=15
    )
    ArticleResponse.raise_for_status()

    Pages = ArticleResponse.json().get("query", {}).get("pages", {})

    for Page in Pages.values():
        Title = Page.get("title", "")
        Information = Page.get("extract", "")

        if Information:
            return Title, Information

    return None, None


def should_search_wikipedia(Question):
    Q = Question.lower().strip()

    ResearchStarts = (
        "what is ", "what are ", "who is ", "who was ",
        "where is ", "where are ", "when did ", "when was ",
        "why did ", "why is ", "how does ", "how do ",
        "tell me about ", "research ", "information about ",
        "explain the history of "
    )

    return (
        Q.startswith(ResearchStarts)
        or "population of" in Q
        or "gdp of" in Q
        or "capital of" in Q
        or "history of" in Q
    )


# ==========================================
# UNIFIED GROQ AI RESPONSE
# ==========================================

def ai_response(Question, ExtraInformation=""):
    if client is None:
        return (
            "I couldn't access my AI connection. "
            "Please check the GROQ_API_KEY secret in Streamlit."
        )

    PreviousMessages = st.session_state.get("messages", [])[:-1][-10:]

    History = []
    for Message in PreviousMessages:
        Role = Message.get("role", "user")
        Content = Message.get("content", "")
        History.append(f"{Role}: {Content}")

    InputText = (
        "Previous conversation:\n"
        + "\n".join(History)
        + "\n\nReference information (if any):\n"
        + ExtraInformation
        + "\n\nCurrent user message:\n"
        + Question
    )

    try:
        Response = client.responses.create(
            model="openai/gpt-oss-120b",
            instructions=REDA_IDENTITY + "\n\n" + REDA_INSTRUCTIONS,
            input=InputText,
            max_output_tokens=1000
        )

        return Response.output_text

    except Exception as Error:
        st.error("Groq connection error: " + str(Error))
        return "I couldn't generate an answer right now. Please try again."


# ==========================================
# REDA MAIN BRAIN - ONE CONVERSATION MODE
# ==========================================

def reda_chat(Question):
    Q = Question.strip().lower()

    # Urgent safety check always has priority.
    if is_emergency(Question):
        return emergency_response()

    # Simple greetings.
    if Q in ["hello", "hi", "hey", "good morning", "good evening"]:
        return random.choice([
            "Hello! How can I help you?",
            "Greetings! REDA V2 is ready! 🇲🇦",
            "Hello there! What would you like to explore today?"
        ])

    if Q in ["who are you", "who are you?"]:
        return (
            "I am REDA V2, a smart assistant project made in Morocco! 🇲🇦 "
            "My AI model is provided by Groq."
        )

    if Q in ["what is your name", "what's your name"]:
        return "My name is REDA V2! 🇲🇦"

    if Q in ["thank you", "thanks"]:
        return "You're welcome! Happy to help."

    # Handle simple arithmetic directly.
    MathAnswer = calculate_simple_math(Question)
    if MathAnswer is not None:
        return MathAnswer

    if Q in ["what were we talking about?", "what is our topic?"]:
        Topic = st.session_state.get("last_topic")
        if Topic:
            return f"We were discussing {Topic}."
        return "We haven't discussed a specific research topic yet."

    # Use Wikipedia as an optional research tool.
    ExtraInformation = ""

    if should_search_wikipedia(Question):
        try:
            Title, Information = wikipedia_search(Question)

            if Information:
                st.session_state.last_topic = Title
                ExtraInformation = (
                    "Wikipedia article title: "
                    + Title
                    + "\n\nArticle information:\n"
                    + Information[:7000]
                    + "\n\nUse this information carefully."
                    "Do not add unsupported details."
                )
        except (requests.RequestException, ValueError, KeyError):
            # REDA can still answer using its AI model if Wikipedia fails.
            ExtraInformation = ""

    Answer = ai_response(Question, ExtraInformation)

    if ExtraInformation:
        Answer += "\n\n*Need more informations ? i will help 😀*"

    return Answer


# ==========================================
# SIDEBAR - ONLY TWO AREAS
# ==========================================

st.sidebar.title("REDA BRAIN 🧠")

SelectedArea = st.sidebar.selectbox(
    "Choose an area:",
    ["Conversation", "Image Generation"]
)

st.sidebar.write(
    "In Conversation, REDA automatically adapts to what you need."
)

st.sidebar.divider()
st.sidebar.subheader("🧠 REDA Memory")
st.sidebar.caption("Saved conversations")

if st.session_state.saved_chats:
    ChatOptions = {
        (
            f"{Chat['chat_name']} — "
            f"{str(Chat.get('created_at', ''))[:10]} — "
            f"ID {Chat['id']}"
        ): Chat["id"]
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
# IMAGE GENERATION AREA
# ==========================================

if SelectedArea == "Image Generation":
    st.subheader("🎨 REDA Image Generator")
    st.write("Describe the image you want REDA to create.")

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
                GeneratedImage = generate_image(ImagePrompt.strip())
                st.session_state.generated_image = GeneratedImage
                st.session_state.generated_image_prompt = ImagePrompt.strip()

            except requests.HTTPError as Error:
                Details = (
                    Error.response.text
                    if Error.response is not None
                    else str(Error)
                )
                st.error(
                    "Cloudflare image-generation request failed: "
                    + Details[:1000]
                )

            except Exception as Error:
                st.error("Image generation failed: " + str(Error))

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
            file_name="reda-generated-image.jpg",
            mime="image/jpeg"
        )


# ==========================================
# CONVERSATION AREA
# ==========================================

else:
    st.subheader("💬 Conversation")
    st.caption(
        "Ask REDA anything. It can explain, research, teach, "
        "create exercises, help with maths or programming, and chat."
    )

    # Display conversation history.
    for Message in st.session_state.messages:
        with st.chat_message(Message["role"]):
            st.markdown(Message["content"])

    # Receive a new message.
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
                Answer = reda_chat(Question)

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

    st.divider()

    if st.button("💾 Save Chat"):
        if save_chat():
            st.success("Conversation saved!")
            st.rerun()
        else:
            st.warning("There are no new messages to save.")
