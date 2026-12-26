"""Gradio frontend for the Agentic Profile Matching API."""
import gradio as gr

from ui_client import API_URL, send_chat


def respond(
    message: str,
    history: list[dict[str, str]],
    session_id: str | None,
) -> tuple[str, list[dict[str, str]], str | None]:
    if not message.strip():
        return "", history, session_id

    reply, session_id, trace = send_chat(message, session_id)
    if trace:
        reply += "\n\n---\n\n**Reasoning trace**\n\n" + "\n".join(f"- {step}" for step in trace)
    updated_history = history + [
        {"role": "user", "content": message},
        {"role": "assistant", "content": reply},
    ]
    return "", updated_history, session_id


with gr.Blocks(title="Agentic Profile Matching") as demo:
    gr.Markdown(f"# Agentic Profile Matching\nConnected to `{API_URL}`")
    chat = gr.Chatbot(label="Conversation")
    session_id = gr.State(None)
    message = gr.Textbox(
        label="Message",
        placeholder="Find candidates with React and 3+ years experience",
    )
    with gr.Row():
        send = gr.Button("Send", variant="primary")
        clear = gr.Button("New conversation")

    send.click(respond, [message, chat, session_id], [message, chat, session_id])
    message.submit(respond, [message, chat, session_id], [message, chat, session_id])
    clear.click(lambda: ([], None), outputs=[chat, session_id])


if __name__ == "__main__":
    demo.launch()
