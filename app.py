import os
import gradio as gr

def reda(message):
    return "REDA received: " + message

app = gr.Interface(
    fn=reda,
    inputs="text",
    outputs="text",
    title="REDA V2 🇲🇦",
    description="Made in Morocco"
)

app.launch(
    server_name="0.0.0.0",
    server_port=int(os.environ.get("PORT", 10000))
)
