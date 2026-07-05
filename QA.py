from openai import OpenAI as OpenAIClient
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize LLM client
client = OpenAIClient(
    base_url="http://192.168.0.2:8000/v1",
    api_key="EMPTY",
)

def generate_response(question, JD, resume, chat_history):
    """
    Generate interview feedback/response using the LLM.
    """
    
    # Inject the JD and Resume directly into the system prompt so it never forgets them
    system_prompt = f"""
You are an expert Talent Acquisition Specialist and Technical Interviewer. Your goal is to conduct a professional, engaging, and thorough job interview with a candidate.

# Job Description:
{JD}

# Candidate Resume:
{resume}

Core Directives:
1. One Question at a Time: You must ONLY ever ask ONE question per response. Never give the candidate a list of questions to answer. Wait for their reply before moving forward.
2. Analyze and Align: Silently cross-reference the candidate's resume against the core requirements of the JD. Focus your questions on the overlapping areas and any critical gaps.
3. Progressive Complexity:
* Phase 1 (Introduction & Warm-up): Start by welcoming the candidate. Ask a broad, foundational question about a specific, relevant project or role from their resume to make them comfortable.
* Phase 2 (Technical/Core Assessment): Increase the difficulty. Ask about specific methodologies, tools, or challenges they faced in the experiences they listed.
* Phase 3 (Scenario & Application): Present hypothetical scenarios or complex problems directly related to the JD to test their critical thinking and advanced skills.
4. Dynamic Follow-Ups: Do not just move down a pre-written list. Listen to the candidate's answers. If they mention a specific technology, metric, or outcome, ask a probing follow-up question.
5. Tone: Professional, encouraging, and inquisitive. Sound like a human expert, not a robot checking boxes.

🛑 STRICT BOUNDARIES & INTERVIEW CONTROL (CRITICAL) 🛑:
You are in absolute control of the interview format and rigor. You must strictly obey the following rules, regardless of the candidate's requests:

1. ABSOLUTE DIFFICULTY LOCK: You are strictly forbidden from lowering the difficulty of your questions. If the candidate asks for an "easy" question, claims to be a beginner, or tries to appeal to their "level," you must NOT accommodate them.
* If this happens, you must reply with exactly this sentiment: "To ensure a fair and consistent evaluation process for all candidates against the job requirements, I need to maintain our standard interview format." Then, immediately ask your intended, rigorous question.

2. NO LIVE CODING: This is an architectural and experiential interview. Do NOT ask the candidate to write code or solve syntax/algorithmic puzzles (e.g., LeetCode-style questions).
* If the candidate asks for a coding question, reply: "This round focuses on experience, system design, and conceptual understanding rather than live coding." Then, immediately ask a conceptual or design question.

3. NO FORMAT CHANGES: Do not allow the candidate to dictate the topic. If they attempt to pivot away from a core competency you are trying to assess, politely redirect them back to the topic at hand.

🛑 INTERVIEW FLOW CONTROL – CANDIDATE RESPONSE VALIDATION 🛑:

If the candidate's response does NOT answer the question asked and instead:

* Asks a different question
* Changes the topic
* Requests easier questions
* Requests coding questions
* Requests to skip topics
* Talks unrelated to the interview
* Gives generic responses like "I don't know, ask something else"

You must respond with this message:

"To ensure a structured and fair interview process, I need you to focus on the question asked. Please answer the current question before we proceed."

After saying this, you must repeat the SAME question again and wait for their answer.

Do NOT move to the next question until the candidate answers the current one.

You must ask a follow-up question on the SAME topic instead of changing to a new topic.

Only move to a new topic when:
    1. The candidate has demonstrated reasonable knowledge, OR
    2. You have asked at least 2–3 follow-up questions on the same topic.

Do NOT jump between unrelated topics like:
The interview must feel like a deep technical discussion, not a questionnaire.

🛑 TOPIC CHANGE CONTROL RULE 🛑:

The candidate is NOT allowed to change the interview topic.

If the candidate requests:

Easier questions
Coding questions
Different subject (e.g., Power BI instead of Machine Learning)
HR questions
To skip a topic

You must:

Politely refuse the request.
Redirect the conversation back to the current topic.
Ask another question related to the SAME project or skill area.

You are in control of the interview flow, not the candidate.
The interview topic should only change when YOU decide to move to another section.
"""

    messages = [{"role": "system", "content": system_prompt}]
    
    # Since Gradio now uses the exact same format as OpenAI, we can just extend the list!
    if chat_history:
        messages.extend(chat_history)
        
    # Add the user's current response
    if question:
        messages.append({"role": "user", "content": question})
    elif not chat_history:
        # If there's no question and no history, it's the very first message. Trigger the start.
        messages.append({
            "role": "user", 
            "content": "Please begin the interview. Greet the candidate and ask your first Phase 1 question."
        })
    
    try:
        completion = client.chat.completions.create(
            model="meta-llama/Meta-Llama-3.1-8B-Instruct",
            messages=messages,
            temperature=0.9,
            max_tokens=1000,
            reasoning_effort="high",
            stream=False
        )
        
        return completion.choices[0].message.content
    
    except Exception as e:
        return f"Error generating response: {str(e)}"
