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

app.launch()
