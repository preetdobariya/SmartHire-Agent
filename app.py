import gradio as gr
from skip import handle_skip
from text_extract import extract_and_store_resumes
from cache import clear_ocr_cache
import password
from QA import generate_response
from proctoring import CAMERA_CHECK_JS, PROCTOR_JS, handle_tab_switch, CSS
from agent import run_interview_agent
import os
from audio import read_latest_question, transcribe_audio, clear_user_inputs


with gr.Blocks() as demo:
    # --- NEW: Store the logged-in user's email securely in the session ---
    logged_in_email = gr.State("")

    with gr.Column(visible=False) as hr_view:
        gr.Markdown("## HR Dashboard - Resume Scoring Agent")

        with gr.Tabs():
            # --- TAB 1: RESUME SCREENING ---
            with gr.Tab("Resume Screening & Setup"):   
                with gr.Row():
                    with gr.Column(scale=2):
                        #gr.Markdown("## Resume Scoring Agent")
                        JD = gr.Textbox(label="Job Description")
                        file_path = gr.Files(file_types=[".pdf"], label="Upload Resumes (PDFs)")
                    with gr.Column(scale=3):
                        output = gr.Dataframe(label="Scoring Results", interactive=False)
                        
                gr.Markdown("### Generate Access Credentials")
                selected_candidate = gr.Textbox(label="Enter Emails (comma, newline, or semicolon separated)", lines=3)
                password_output = gr.Textbox(label="Password Generation Results", interactive=False, lines=8)
                
                with gr.Row():
                    btn = gr.Button("Analyze", variant="primary")
                    clear_btn = gr.Button("Clear Cache", variant="stop")
                    process_btn = gr.Button("Generate Passwords", variant="secondary")
                
                cache_status = gr.Textbox(label="Cache Status", interactive=False)
                

                btn.click(fn=extract_and_store_resumes, inputs=[file_path, JD], outputs=output, api_name="extract_text")
                clear_btn.click(fn=clear_ocr_cache, outputs=cache_status, api_name="clear_cache")
                process_btn.click(fn=password.create_passwords_for_multiple_emails, inputs=[selected_candidate, JD], outputs=password_output)
            
            # --- TAB 2: INTERVIEW RESULTS ---
            with gr.Tab("Interview Results"):
                gr.Markdown("### Review Completed Candidate Interviews")
                
                # Helper function to find all generated reports
                def get_completed_reports():
                    if not os.path.exists("reports"): return []
                    # Strip out the "_report.txt" part to just show the emails in the dropdown
                    return [f.replace("_report.txt", "") for f in os.listdir("reports") if f.endswith("_report.txt")]

                # Helper function to read the text file when a candidate is selected
                def load_report_data(email):
                    if not email: 
                        return gr.update(value=""), gr.update(value=None)
                    
                    path = f"reports/{email}_report.txt"
                    try:
                        with open(path, "r", encoding="utf-8") as f:
                            content = f.read()
                        
                        # FIX: Explicitly tell Gradio to update the values on the screen
                        return gr.update(value=content), gr.update(value=path)
                    
                    except Exception as e:
                        return gr.update(value=f"Error loading report: {str(e)}"), gr.update(value=None)

                with gr.Row():
                    with gr.Column(scale=1):
                        refresh_reports_btn = gr.Button("🔄 Refresh List")
                        candidate_dropdown = gr.Dropdown(choices=get_completed_reports(), label="Select Candidate Email")
                        download_btn = gr.File(label="Download Full Report", interactive=False)
                    with gr.Column(scale=2):
                        report_display = gr.Textbox(label="AI Interview Evaluation", lines=15, interactive=False)

                # Bindings for Tab 2
                refresh_reports_btn.click(
                    fn=lambda: gr.update(choices=get_completed_reports(), value=None), 
                    inputs=[], 
                    outputs=[candidate_dropdown]
                )
                
                candidate_dropdown.change(
                    fn=load_report_data, 
                    inputs=[candidate_dropdown], 
                    outputs=[report_display, download_btn]
                )
    
    with gr.Column(visible=False) as candidate_view:
        gr.Markdown("## AI Interview Portal")
        gr.Markdown("Welcome! Click below to begin your technical interview.")
        gr.Markdown("Please allow camera permissions. Leaving this tab during the interview will result in termination.")
               
                # with gr.Row():
                #     candidate_email = gr.Textbox(label="Candidate Email", placeholder="Enter candidate email to load data")
                
        with gr.Row():
            
            # LEFT SIDE: Camera & Status (Takes up 1/4 of the width)
            with gr.Column(scale=1):
                gr.Markdown("### Proctoring Camera")
                # This is the actual webcam UI component that you were missing!
                proctor_cam = gr.Image(sources=["webcam"], streaming=True, label="Live Feed")
                proctor_status = gr.Markdown("🟢 **Status:** Monitoring Active")
                
                # Hidden variables for state tracking
                warning_count = gr.State(0)
                jd_state = gr.State("")
                resume_state = gr.State("")
                hidden_tab_btn = gr.Button("Hidden Tab Switch", elem_id="tab_switch_trigger")
            
            # RIGHT SIDE: Chat Interface (Takes up 3/4 of the width)
            with gr.Column(scale=3):
                start_interview_btn = gr.Button("Start Interview", variant="primary", size="lg")
                status_text = gr.Textbox(label="Status", interactive=False, value="Ready")

                with gr.Row():
                    read_aloud_btn = gr.Button("🔊 Listen to Question", size="sm")
                    ai_voice_player = gr.Audio(label="AI Voice", autoplay=True, visible=False)
                
                chatbot = gr.Chatbot(label="Interview Chat", height=400)
                
                with gr.Row():
                    message_input = gr.Textbox(label="Your Response", placeholder="Type or speak your answer...", lines=3, scale=4)
                    mic_input = gr.Audio(sources=["microphone"], type="filepath", label="Dictate Answer", scale=1)

                with gr.Row():
                    submit_btn = gr.Button("Submit Answer", variant="primary")
                    skip_btn = gr.Button("⏭️ Skip", variant="secondary")
                    end_btn = gr.Button("End Interview", variant="stop")

                
        def start_interview(email):
            """Automatically uses the logged-in email to start the interview"""
            import json, os
            from cache import load_cache

            # The username they logged in with is their email!
            if not email: return "✗ Error: Session disconnected.", "", "", []

            try:
                jd = password.get_jd_for_candidate(email)
                if not jd:
                    return f"✗ Error: No Job Description found for {email}.", "", "", []
                
                mapping_file = "JSON/candidate_mapping.json"
                if not os.path.exists(mapping_file):
                    return "✗ Error: System mapping file missing. Contact HR.", "", "", []
                    
                with open(mapping_file, "r") as f:
                    mapping = json.load(f)
                    
                file_hash = mapping.get(email)
                if not file_hash:
                    return f"✗ Error: No resume linked to {email}. Contact HR.", "", "", []
                
                cache = load_cache()
                resume_text = cache.get(file_hash, "")
                if not resume_text:
                    return f"✗ Error: Resume text missing from system for {email}.", "", "", []
                
                # Triggers the LangGraph 'Planner' to build the notepad and ask the first question!
                initial_history = run_interview_agent("", jd, resume_text, [], email)
                
                # # Generate first question
                # first_question = generate_response("", jd, resume_text, [])
                # initial_history = [{"role": "assistant", "content": first_question}]
                
                return f"✓ Connected securely as {email}. Interview started!", jd, resume_text, initial_history
            
            except Exception as e:
                return f"✗ Error: {str(e)}", "", "", []

        def handle_chat_submit(message, chat_history, jd, resume, email):
            if not message.strip(): 
                return chat_history, gr.update(), gr.update()  # Prevent empty submissions
            
            if not jd.strip() or not resume.strip():
                error_history = chat_history + [{"role": "assistant", "content": "Error: Session expired."}]
                return error_history, gr.update(), gr.update()
            
            try:
                # Trigger the LangGraph Scorer & Router
                updated_history = run_interview_agent(message, jd, resume, chat_history, email)
                
                # Check if the AI just ended the interview
                latest_ai_msg = updated_history[-1]["content"].lower()
                if "conclude" in latest_ai_msg or "successfully submitted" in latest_ai_msg:
                    # Lock the UI if the graph summarized and ended it
                    return updated_history, gr.update(interactive=False, placeholder="Interview Complete."), gr.update(interactive=False)
                
                # Normal chat update
                return updated_history, gr.update(), gr.update()
            
            except Exception as e:
                return chat_history + [{"role": "user", "content": message}, {"role": "assistant", "content": f"System Error: {str(e)}"}], gr.update(), gr.update()

        def manual_end_interview(chat_history):
            chat_history = chat_history or []
            msg = "You have manually terminated the session. Your responses up to this point have been saved."
            return chat_history + [{"role": "assistant", "content": msg}], gr.update(interactive=False, placeholder="Interview Ended."), gr.update(interactive=False)

        # def chat_response(message, chat_history, jd, resume):
        #     chat_history = chat_history or []
        #     if not jd.strip() or not resume.strip():
        #         chat_history.append({"role": "user", "content": message})
        #         chat_history.append({"role": "assistant", "content": "Error: Session expired. Please refresh."})
        #         return chat_history
            
        #     try:
        #         ai_response = generate_response(message, jd, resume, chat_history)
        #         chat_history.append({"role": "user", "content": message})
        #         chat_history.append({"role": "assistant", "content": ai_response})
        #         return chat_history
        #     except Exception as e:
        #         chat_history.append({"role": "user", "content": message})
        #         chat_history.append({"role": "assistant", "content": f"System Error: {str(e)}"})
        #         return chat_history
            
        # def end_interview_session(chat_history):
        #     chat_history = chat_history or []
        #     chat_history.append({"role": "assistant", "content": "Thank you for your time! The interview has been formally concluded. You may now close this window."})
        #     # Lock the text box and the submit button so no more answers can be sent
        #     return chat_history, gr.update(interactive=False, placeholder="Interview has ended."), gr.update(interactive=False)
        
        
        # Clicking the 'Skip' button
        skip_btn.click(
            fn=handle_skip,
            inputs=[chatbot, jd_state, resume_state, logged_in_email],
            outputs=[chatbot, message_input, submit_btn]
        ).then(
            fn=clear_user_inputs, 
            inputs=[], 
            outputs=[message_input, mic_input]
        )

        read_aloud_btn.click(
            fn=read_latest_question,
            inputs=[chatbot],
            outputs=[ai_voice_player]
        )

        mic_input.change(
            fn=transcribe_audio,
            inputs=[mic_input, message_input],
            outputs=[message_input]
        )

        hidden_tab_btn.click(
            fn=handle_tab_switch,
            inputs=[warning_count, chatbot, jd_state],
            outputs=[warning_count, chatbot, proctor_status, message_input, submit_btn]
        )

        # Candidate Button Actions
        start_interview_btn.click(
            fn=start_interview,
            inputs=[logged_in_email],
            outputs=[status_text, jd_state, resume_state, chatbot],
            #js=CAMERA_CHECK_JS
        )
        
        message_input.submit(
            fn=handle_chat_submit,
            inputs=[message_input, chatbot, jd_state, resume_state, logged_in_email],
            outputs=[chatbot, message_input, submit_btn]
        ).then(clear_user_inputs, outputs=[message_input, mic_input])

        # Clicking the 'Submit Answer' button
        submit_btn.click(
            fn=handle_chat_submit,
            inputs=[message_input, chatbot, jd_state, resume_state, logged_in_email],
            outputs=[chatbot, message_input, submit_btn]
        ).then(clear_user_inputs, outputs=[message_input, mic_input])

        # Clicking the 'End Interview' button
        end_btn.click(
            fn=manual_end_interview,
            inputs=[chatbot],
            outputs=[chatbot, message_input, submit_btn]
        )

    # ==========================================
    # 3. ROUTING LOGIC
    # ==========================================
    def route_user(request: gr.Request):
        """Checks who logged in and shows the correct UI"""
        # Extract the email safely
        email = request.username if request else ""

        if request.username == "troohr@gmail.com":
            # Show HR view, Hide Candidate view
            return gr.update(visible=True), gr.update(visible=False), email
        else:
            # Hide HR view, Show Candidate view
            return gr.update(visible=False), gr.update(visible=True), email

    # Run the router the moment the page loads
    demo.load(fn=route_user, inputs=None, outputs=[hr_view, candidate_view, logged_in_email])
 
demo.launch(auth=password.authenticate_user, theme=gr.themes.Ocean(), css=CSS, head=PROCTOR_JS)    #'shivi/calm_seafoam'