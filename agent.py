import json
import re
from typing import TypedDict, List
from dotenv import load_dotenv
import os

from langchain_core import messages
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage

load_dotenv()

# Initialize LangChain LLM (Using your local Llama 3 endpoint)
llm = ChatOpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY"),
    model="llama-3.1-8b-instant",
    temperature=0.7,
    max_tokens=1000,
    #reasoning_effort="high"
)

# ==========================================
# 1. GRAPH STATE (The Agent's Memory)
# ==========================================
class InterviewState(TypedDict):
    jd: str
    resume: str
    pending_questions: List[str]  # The hidden notepad
    chat_history: List[dict]      # Conversation transcript
    scores: List[int]             # Array of 1-5 scores
    last_decision: str            # "follow-up" or "next"
    hr_report: str                # Final generated report
    candidate_email: str
    followup_count: int

# ==========================================
# 2. THE NODES (The Actors)
# ==========================================

def planner_node(state: InterviewState):
    """Runs once at the start. Generates the mandatory question list."""
    jd = state.get("jd", "")
    resume = state.get("resume", "")

    system_prompt = f"""You are an expert technical interviewer.
Your task is to review the Job Description (JD) and the Candidate's Resume, and generate a progressive list of exactly 10 interview questions.

INSTRUCTIONS:
1. Analyze the candidate's overall experience level based on their resume.
2. Tailor the difficulty of all questions to match their specific experience level.
3. Ground the questions in reality: explicitly reference specific projects, tools, or metrics mentioned in their resume and tie them to the JD requirements.

PROGRESSION STRUCTURE (10 Questions Total):
- Questions 1-3 (Basic/Introductory): Focus on foundational concepts required by the JD and ask them to clarify core skills listed on their resume.
- Questions 4-7 (Intermediate/Applied): Ask them to walk through specific projects, challenges, or implementations they listed on their resume using the required tech stack.
- Questions 8-10 (Advanced/Scenario): Present complex problem-solving scenarios, architectural trade-offs, or troubleshooting questions appropriate for their experience level.

OUTPUT FORMAT:
Return ONLY a valid JSON array containing exactly 10 strings. 
Do NOT include question numbers, labels like "Basic:", or any markdown formatting. Just the raw strings in an array.
"""
    human_data = f"""Please generate the 10 questions based on these documents:

JOB DESCRIPTION:
{jd}

CANDIDATE RESUME:
{resume}
"""
    max_retries = 3
    questions = None

    for attempt in range(max_retries):
        try:
            messages = [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=human_data)
                ]
            response = llm.invoke(messages)
            print(f"Planner raw response: {response.content}")  # Debugging line
            
            match = re.search(r'\[.*\]', response.content, re.DOTALL)
            clean_json = match.group(0) if match else response.content
            
            questions = json.loads(clean_json)
            if not isinstance(questions, list): raise ValueError("Not a list")

            break

        except Exception as e:
                print(f"Planner attempt {attempt + 1} failed: {e}")
                questions = None

    if not questions:
        print("All planner retries failed. Using fallbacks.")
        questions = [
            "Could you walk me through your experience?",
            "What is your most challenging technical project?",
            "How do your skills align with this role?",
            "Describe a time you learned a new technology quickly."
        ]

    return {"pending_questions": questions}

def scorer_node(state: InterviewState):
    """Runs after every user message. Scores 1-5 and decides the next route."""
    chat_history = state.get("chat_history", [])
    scores = state.get("scores", [])
    followup_count = state.get("followup_count", 0)
    
    # --- NEW: Extract BOTH the Question and the Answer ---
    # chat_history[-1] is the user's answer. chat_history[-2] is the AI's question!
    if len(chat_history) >= 2:
        interviewer_question = chat_history[-2]["content"]
        candidate_answer = chat_history[-1]["content"]
    else:
        interviewer_question = "Unknown"
        candidate_answer = chat_history[-1]["content"] if chat_history else ""

    if candidate_answer.strip() == "<SKIP_QUESTION>":
        print("Candidate skipped. Assigning score 0 and moving to next.")
        # Clean up the transcript so the HR report looks professional
        chat_history[-1]["content"] = "[Candidate opted to skip this question]"
        
        return {
            "scores": scores + [0],       # Give them a 0
            "last_decision": "next",      # Force it to move on
            "followup_count": 0,          # Reset the follow-up counter
            "chat_history": chat_history  # Save the cleaned-up transcript
        }

    # 1. System Message: Strict Rubric and Routing Rules
    system_rules = """You are an expert technical interviewer evaluating a candidate's response to your question.

SCORING RUBRIC (1-5):
1 - Poor: Irrelevant, factually incorrect, or extremely brief (e.g., "I don't know").
2 - Weak: Vague, tangential, or lacks specific technical details/examples.
3 - Acceptable: Answers the question basically, but lacks deep insight or specific metrics.
4 - Strong: Clear, accurate, and includes specific examples or context.
5 - Exceptional: Highly detailed, perfectly addresses the prompt, and demonstrates mastery.

ROUTING RULES:
- If the score is 1, 2, or 3: The candidate needs to provide more depth. Output decision: "follow-up".
- If the score is 4 or 5: The answer is satisfactory. Output decision: "next".

Return ONLY a valid JSON object. No markdown blocks, no extra text.
Format:
{
    "score": <int>,
    "decision": "<follow-up or next>"
}
"""

    # 2. Human Message: The specific Q&A interaction
    human_data = f"""
QUESTION ASKED:
"{interviewer_question}"

CANDIDATE'S ANSWER:
"{candidate_answer}"
"""

    # We will also add a 3-try retry loop here just like we did for the Planner!
    max_retries = 3
    score = 3
    decision = "next"

    for attempt in range(max_retries):
        try:
            messages = [
                SystemMessage(content=system_rules),
                HumanMessage(content=human_data)
            ]
            response = llm.invoke(messages)
            print(f"Scorer raw response (Attempt {attempt + 1}): {response.content}")
            
            match = re.search(r'\{.*\}', response.content, re.DOTALL)
            clean_json = match.group(0) if match else response.content
            parsed = json.loads(clean_json)
            
            score = int(parsed.get("score", 3))
            decision = parsed.get("decision", "next")
            
            break # Success! Break out of the retry loop.
            
        except Exception as e:
            print(f"Scorer attempt {attempt + 1} failed: {e}")

    if decision == "follow-up":
        if followup_count >= 2:  # If we already asked 2 follow-ups...
            print("Circuit Breaker Tripped! Forcing move to next question.")
            decision = "next"    # OVERRIDE the LLM
            followup_count = 0   # Reset the counter
        else:
            followup_count += 1  # Increment the counter
    else:
        # If the LLM naturally decided "next", reset the counter
        followup_count = 0       

    return {
        "scores": scores + [score], 
        "last_decision": decision, 
        "followup_count": followup_count # Save the updated count to memory
    }

def followup_node(state: InterviewState):
    """Generates a highly specific probing question based on the last answer."""
    chat_history = state.get("chat_history", [])
    jd = state.get("jd", "")
    
    if len(chat_history) >= 2:
        original_question = chat_history[-2]["content"]
        candidate_answer = chat_history[-1]["content"]
    else:
        original_question = "Tell me about your experience."
        candidate_answer = chat_history[-1]["content"] if chat_history else ""

    # 1. System Message: Persona, Guidelines, and JD context
    system_rules = f"""You are an expert technical interviewer.
Your goal is to ask ONE probing follow-up question to dig deeper into the candidate's last answer. 

ROLE CONTEXT (Keep your question relevant to this JD):
{jd}

FOLLOW-UP GUIDELINES:
1. Acknowledge their answer briefly and naturally (e.g., "That makes sense...", "I see how you used X...").
2. Ask exactly ONE clear, concise question. Do NOT ask multiple questions at once.
3. Probe for depth: 
   - If they were vague, ask for a specific example. 
   - If they named a tool, ask *why* they chose it over alternatives.
   - If they described a success, ask what the hardest technical challenge was.
4. Keep your total response under 3 sentences.
5. Output plain conversational text only. Do not output JSON.
"""

    # 2. Human Message: The conversation data
    human_data = f"""
ORIGINAL QUESTION: 
"{original_question}"

CANDIDATE'S ANSWER:
"{candidate_answer}"

Please generate your conversational follow-up response now.
"""
    messages = [
        SystemMessage(content=system_rules),
        HumanMessage(content=human_data)
    ]

    try:
        response = llm.invoke(messages)
        print(f"Follow-up raw response: {response.content}")
        new_q = response.content.strip()
    except Exception as e:
        print(f"Follow-up generation failed: {e}")
        # A safe, generic fallback just in case the LLM crashes
        new_q = "Could you elaborate a bit more on that specific point?"

    return {"chat_history": chat_history + [{"role": "assistant", "content": new_q}]}

def nextq_node(state: InterviewState):
    """Pops the next mandatory question off the list."""
    pending_qs = state.get("pending_questions", [])
    chat_history = state.get("chat_history", [])
    
    if pending_qs:
        next_q = pending_qs.pop(0)
    else:
        next_q = "Let's move on."

    return {"pending_questions": pending_qs, "chat_history": chat_history + [{"role": "assistant", "content": next_q}]}

def summarize_node(state: InterviewState):
    """Calculates final score, generates the HR report, and saves it to a file."""
    scores = state.get("scores", [])
    chat_history = state.get("chat_history", [])
    jd = state.get("jd", "")
    email = state.get("candidate_email", "unknown_candidate")

    # Calculate percentage
    total_possible = len(scores) * 5 if scores else 5
    achieved = sum(scores) if scores else 0
    final_percentage = round((achieved / total_possible) * 100) if total_possible > 0 else 0

    # Ask LLM to write HR report
    transcript = "\n".join([f"{m['role']}: {m['content']}" for m in chat_history])
    system_rules = """You are a Senior Technical Recruiter evaluating a candidate.
Based on the provided interview transcript and Job Description, write a highly structured technical evaluation.

STRICT OUTPUT FORMAT:
**Key Strengths:**
- (Bullet point 1)
- (Bullet point 2)

**Areas for Improvement:**
- (Bullet point 1)
- (Bullet point 2)

**Overall Recommendation:** (One brief sentence: Strong Hire, Hire, or No Hire, with a short justification)
"""

    human_data = f"JOB DESCRIPTION:\n{jd}\n\nINTERVIEW TRANSCRIPT:\n{transcript}"

    try:
        messages = [
            SystemMessage(content=system_rules),
            HumanMessage(content=human_data)
        ]
        report = llm.invoke(messages).content.strip()
    except Exception as e:
        print(f"Summary failed: {e}")
        report = "Summary generation failed due to system error."

    hr_report = f"CANDIDATE: {email}\nFINAL SCORE: {final_percentage}%\n\n{report}"
    
    # --- NEW: SAVE THE REPORT TO A FILE ---
    os.makedirs("reports", exist_ok=True) # Ensure the folder exists
    file_path = f"reports/{email}_report.txt"
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(hr_report)
        print(f"Report saved successfully to {file_path}")
    except Exception as e:
        print(f"Failed to save report: {e}")

    closing_msg = "Thank you for your time! That concludes my questions. Your interview has been successfully submitted to HR."
    return {"hr_report": hr_report, "chat_history": chat_history + [{"role": "assistant", "content": closing_msg}]}


# ==========================================
# 3. GRAPH ROUTING LOGIC
# ==========================================
def route_start(state: InterviewState):
    pending = state.get("pending_questions", [])
    chat_history = state.get("chat_history", [])
    
    # If the notepad is empty AND we haven't started chatting yet -> Plan questions
    if len(pending) == 0 and len(chat_history) == 0:
        return "planner_node"
        
    # Otherwise, the user just submitted an answer, so grade it!
    return "scorer_node"

def route_after_score(state: InterviewState):
    decision = state.get("last_decision", "next")
    pending = state.get("pending_questions", [])
    
    if decision == "follow-up":
        return "followup_node"
    elif decision == "next" and len(pending) > 0:
        return "nextq_node"
    else:
        # If decision is next but the list is empty, end the interview!
        return "summarize_node"

# Build the Graph
builder = StateGraph(InterviewState)
builder.add_node("planner_node", planner_node)
builder.add_node("scorer_node", scorer_node)
builder.add_node("followup_node", followup_node)
builder.add_node("nextq_node", nextq_node)
builder.add_node("summarize_node", summarize_node)

builder.add_conditional_edges(START, route_start)
builder.add_edge("planner_node", "nextq_node") # After planning, ask the first Q
builder.add_conditional_edges("scorer_node", route_after_score)

# All output nodes go to END to wait for the user's next message
builder.add_edge("followup_node", END)
builder.add_edge("nextq_node", END)
builder.add_edge("summarize_node", END)

memory = MemorySaver()
interview_agent = builder.compile(checkpointer=memory)

# ==========================================
# 4. GRADIO WRAPPER
# ==========================================
def run_interview_agent(message, jd, resume, chat_history, email):
    """Entry point for Gradio UI"""
    config = {"configurable": {"thread_id": email}}

    # Initialize state inputs
    state_input = {
        "jd": jd,
        "resume": resume,
        "chat_history": chat_history.copy(),
        "candidate_email": email,
        "followup_count": 0, # Initialize follow-up counter
    }
    
    if message:
        state_input["chat_history"].append({"role": "user", "content": message})

    # Run the graph
    new_state = interview_agent.invoke(state_input, config=config)
    
    # Return the updated full history to Gradio
    return new_state["chat_history"]