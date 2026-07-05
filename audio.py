import os
import tempfile
from groq import Groq
from dotenv import load_dotenv
import gradio as gr

# Load environment variables (Make sure GROQ_API_KEY is in your .env)
load_dotenv()

# Initialize Groq client
client = Groq()

def generate_tts(text):
    """
    Converts AI text into a WAV file using Groq's Orpheus model.
    Provides ultra-low latency, expressive human speech.
    """
    if not text: return None
    try:
        # Create a temporary file to store the audio
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
        
        # Groq TTS API Call
        response = client.audio.speech.create(
            model="canopylabs/orpheus-v1-english",
            voice="hannah", # You can change this to: autumn, diana, austin, daniel, or troy
            input=text,
            response_format="wav"
        )
        
        # Save the audio stream to the temp file
        response.write_to_file(temp_file.name)
        return temp_file.name
        
    except Exception as e:
        print(f"Groq TTS Error: {e}")
        return None

def transcribe_audio(audio_path, current_text=""):
    """
    Converts the candidate's microphone recording into text 
    using Groq's Whisper Large V3 Turbo.
    """
    if not audio_path: return current_text
    
    try:
        # Groq STT API Call
        with open(audio_path, "rb") as file:
            transcription = client.audio.transcriptions.create(
                file=file,
                model="whisper-large-v3-turbo",
            )
            
        # Extract the transcribed text
        text = transcription.text.strip()
        
        # Append to existing text if the candidate already typed something
        if current_text and current_text.strip():
            return current_text + " " + text
        return text
        
    except Exception as e:
        print(f"Groq STT Error: {e}")
        error_msg = "[Audio could not be transcribed]"
        if current_text:
            return current_text + " " + error_msg
        return error_msg
    
def read_latest_question(chat_history):
            """Grabs the last AI message from the chat and generates audio for it."""
            if not chat_history: 
                return None
                
            last_message = chat_history[-1]
            
            # Make sure we are reading the AI's question, not the user's answer!
            if last_message["role"] == "assistant":
                raw_content = last_message["content"]

                if isinstance(raw_content, list):
                    text_to_read = raw_content[0].get("text", "")
                else:
                    text_to_read = str(raw_content)
                        
                # We import generate_tts from your new audio_handler.py
                audio_file = generate_tts(text_to_read)
                
                # Return the audio file and make the player temporarily visible
                return gr.update(value=audio_file, visible=True)
                
            return gr.update(visible=False)

def clear_user_inputs():
            """Clears both the text box and the microphone after submission."""
            return gr.update(value=""), None