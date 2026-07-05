import gradio as gr

# ==========================================
# CUSTOM CSS & JAVASCRIPT FOR PROCTORING
# ==========================================
# This safely hides the button without removing it from the code
CSS = """
#tab_switch_trigger { display: none !important; }
"""

# This script runs globally to detect tab switching
PROCTOR_JS = """
<script>
document.addEventListener("visibilitychange", function() {
    if (document.hidden) {
        // Find the button and click it
        var btn = document.querySelector('#tab_switch_trigger');
        if (btn) {
            btn.click();
        }
    }
});
</script>
"""

# We add a JS check that runs BEFORE the Python function
CAMERA_CHECK_JS = """
        function() {
            // Find the video element on the page
            var video = document.querySelector('video');
            // Check if it exists and is actually playing data
            if (!video || video.readyState === 0) {
                alert("🚨 You must allow camera permissions and turn on your webcam to begin the interview.");
                throw new Error("Camera not active"); // Stops the Python function from running
            }
            return []; // Proceed to Python
        }
        """

def handle_tab_switch(count, chat_history, jd):
    """Handles the logic when a user switches tabs or minimizes the browser."""
    # If the interview hasn't started yet (JD is empty), don't penalize them
    if not jd.strip():
        return count, chat_history, gr.update(), gr.update(), gr.update()

    count += 1
    chat_history = chat_history or []

    if count == 1:
        # FIRST OFFENSE: Warning
        warning_msg = "🚨 **PROCTORING WARNING:** Tab switching or minimizing the window is strictly prohibited. If you leave this page again, your interview will be terminated automatically."
        chat_history.append({"role": "assistant", "content": warning_msg})
        status_ui = "🟠 **Status:** 1 Warning Issued (Tab Switch)"
        return count, chat_history, status_ui, gr.update(), gr.update()
    else:
        # SECOND OFFENSE: Terminate
        terminate_msg = "⛔ **INTERVIEW TERMINATED:** Multiple proctoring violations detected. Your session has been locked and reported to HR."
        chat_history.append({"role": "assistant", "content": terminate_msg})
        status_ui = "🔴 **Status:** INTERVIEW TERMINATED"
        # gr.update(interactive=False) completely locks the text box so they can't type anymore
        return count, chat_history, status_ui, gr.update(interactive=False, placeholder="Input locked due to violation."), gr.update(interactive=False)