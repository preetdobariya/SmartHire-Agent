import gradio as gr
from agent import run_interview_agent

def handle_skip(chat_history, jd, resume, email):
            """Sends the secret skip code to LangGraph"""
            if not jd.strip() or not resume.strip():
                error_history = chat_history + [{"role": "assistant", "content": "Error: Session expired."}]
                return error_history, gr.update(), gr.update()
            
            try:
                # Send the secret code to the agent!
                updated_history = run_interview_agent("<SKIP_QUESTION>", jd, resume, chat_history, email)
                
                # Check if the AI just ended the interview
                latest_ai_msg = updated_history[-1]["content"].lower()
                if "conclude" in latest_ai_msg or "successfully submitted" in latest_ai_msg:
                    return updated_history, gr.update(interactive=False, placeholder="Interview Complete."), gr.update(interactive=False)
                
                return updated_history, gr.update(), gr.update()
            
            except Exception as e:
                error_history = chat_history + [{"role": "assistant", "content": f"System Error: {str(e)}"}]
                return error_history, gr.update(), gr.update()