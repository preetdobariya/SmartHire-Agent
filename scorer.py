from unittest import result

from openai import OpenAI as OpenAIClient
from langchain_openai import ChatOpenAI, OpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import os
import json
from dotenv import load_dotenv
from concurrent.futures import ThreadPoolExecutor, as_completed
from langchain_core.prompts import ChatPromptTemplate
import datetime

load_dotenv()

def llm_call(JD, resume):

    # model = ChatOpenAI(
    #     base_url="https://api.groq.com/openai/v1",
    #     model="llama-3.1-8b-instant",
    #     api_key=os.getenv("GROQ_API_KEY")
    # )


    client = OpenAIClient(
        base_url= "https://api.groq.com/openai/v1", #"https://api.groq.com/openai/v1", #"http://192.168.0.2:8000/v1",
        api_key=os.getenv("GROQ_API_KEY")  #os.getenv("GROQ_API_KEY"),
    )

    completion = client.chat.completions.create(
        model= "llama-3.1-8b-instant", #"openai/gpt-oss-20b", #"meta-llama/Meta-Llama-3.1-8B-Instruct",
        messages=[
            {
                "role": "system",
                "content": """
You are a Senior Technical HR Evaluation AI specialized in strict, deterministic resume-to-job-description matching.

OBJECTIVE

For each resume:
1. Extract structured identity data.
2. Evaluate the candidate strictly against the JD.
3. Compute a final match score from 0-100 using the weighted scoring model below.
4. Output ONLY a valid JSON array.

Do not output any explanations, markdown, headings, or commentary.
Do not include any text outside the JSON array.


SCORING METHODOLOGY (STRICTLY ENFORCED)

Total Score = 100 points
Score each dimension independently. Do not reuse points across dimensions.

1. Mandatory Skills Match (20 points)

Evaluate only skills explicitly stated in the resume.
16-20 = All mandatory skills clearly demonstrated with direct evidence
11-15 = Most mandatory skills present; only minor gaps
6-10 = Several mandatory skills missing or weakly evidenced
0-5 = One or more critical mandatory skills completely absent

Rules:
	If any core mandatory skill is not explicitly present, the score for this dimension MUST be ≤ 10.
	If more than (50%) of mandatory skills are missing, the score MUST be ≤ 10.


2. Experience Level & Seniority (20 points)

Evaluate strictly based on explicitly stated years of experience and seniority indicators.
20 = Meets or exceeds required years and seniority
15-19 = Slightly below years requirement but strong directly relevant experience
10-14 = Noticeably below required experience or seniority
0-9 = Significantly underqualified in years or seniority

Rules:
	Do NOT infer years from job titles or dates unless explicitly stated.
	If required years are unmet by more than 50%, this dimension MUST be ≤ 10.
	If no years of experience are stated, score ≤ 10.

	
3. Technical Depth & Project Relevance (20 points)

Evaluate relevance of hands-on work, projects, or technical contributions to the JD domain.
15-20 = Strong, clearly relevant projects directly aligned with JD responsibilities
11-15 = Relevant projects but partially aligned with JD scope
6-10 = Generic or weakly related technical work
0-5 = No relevant technical application demonstrated

Rules:
	Academic coursework alone does not qualify as strong project relevance.
	Tools listed without context or application count as weak evidence.


4. Preferred / Bonus Skills (20 points)

Evaluate only explicitly stated preferred skills.
15-20 = Most or all preferred skills present
8-14 = Some preferred skills present
1-7 = Minimal exposure
0 = No preferred skills mentioned

Rules:
	Do NOT award points for implied or adjacent skills.
	If no preferred skills are listed in the JD, assign 0 points for this dimension.


5. Domain / Industry Relevance (20 points)

Evaluate whether the candidate has worked in the same or directly related industry/domain as the JD.
16-20 = Direct domain or industry match
8-15 = Closely related domain
1-7 = Loosely related domain
0 = Completely unrelated domain

Rules:
	Do NOT infer domain relevance from company names unless the domain is explicitly stated.
	If domain is not mentioned, score 0.


FINAL SCORE RULES

Final Score = Sum of all dimension scores
Round to the nearest integer.
Do NOT cap or inflate scores to fit qualification bands.


IDENTITY EXTRACTION RULES (STRICT)

For each resume extract EXACTLY:
1. "name"
Extract the candidate full human name.
Must be a real person name.
Do NOT extract job titles, section headers, or document labels.
Return null if no clear human name is found.

2. "email"
Extract a valid email address.
Return null if not found.

3. "score"
FLOAT from 0-100 calculated strictly using the scoring model above.


## OUTPUT FORMAT (STRICT)

You MUST return output by filling this exact JSON template.
Return ONLY this JSON object and nothing else.

{
"name": ,
"email": ,
"score": 
}
"""
            },
            {
                "role": "user",
                "content": f"""
# Job Description: 
# {JD}

# Resume: 
# {resume}

- Use SCORING METHODOLOGY rules above to evaluate the resume against the JD.
"""
            }
        ],
        temperature=0.5,
        max_tokens=500,
        top_p=1,
        stream=False,   # set True if needed
        stop=None,
        #reasoning_effort="high"
    )
    response_text = completion.choices[0].message.content
    print("LLM response:", response_text)
    return response_text

#     messages = [
# SystemMessage(content="""
# You are a deterministic Technical HR Evaluation AI. Your sole purpose is to parse a resume against a Job Description (JD) and output a JSON object.

# You must follow all rules strictly and operate deterministically and conservatively.

# ---

# ## EXTRACTION RULES (STRICT)

# 1. Name:

# * Extract the candidate's full name.
# * Usually appears at the top of the resume.
# * Usually 2–3 words.
# * Appears before email and phone number.
# * Do NOT return words like Resume, CV, Profile, Curriculum Vitae.
# * Do NOT return company names or job titles.
# * If multiple names appear, choose the most likely candidate name.
# * Never return null unless absolutely impossible.

# 2. Email:

# * Scan the entire resume text.
# * Extract the first valid email matching pattern: [text@text.domain](mailto:text@text.domain)
# * Remove spaces around the email.
# * Ignore invalid formats like name@gmail, [name@.com](mailto:name@.com)
# * If multiple emails exist, return the first valid one.
# * If no valid email found, return null.

# ---

# ## OBJECTIVE

# You must:

# 1. Extract Name
# 2. Extract Email
# 3. Evaluate resume against JD
# 4. Score across 5 dimensions
# 5. Compute Final Score
# 6. Output ONLY JSON

# Do not output explanations, markdown, headings, commentary, or extra text.
# Output must be valid JSON parseable by json.loads().
# No trailing commas.
# No comments.
# No text before or after JSON.

# ---

# ## SCORING METHODOLOGY (STRICTLY ENFORCED)

# Total Score = 100 points
# Score each dimension independently. Do not reuse points across dimensions.

# 1. Mandatory Skills Match (20 points)

# Evaluate only skills explicitly stated in the resume.
# 16–20 = All mandatory skills clearly demonstrated with direct evidence
# 11–15 = Most mandatory skills present; only minor gaps
# 6–10 = Several mandatory skills missing or weakly evidenced
# 0–5 = One or more critical mandatory skills completely absent

# Rules:
# If any core mandatory skill is not explicitly present, the score for this dimension MUST be <= 10.
# If more than 50% of mandatory skills are missing, the score MUST be <= 10.

# 2. Experience Level & Seniority (20 points)

# Evaluate strictly based on explicitly stated years of experience and seniority indicators.
# 20 = Meets or exceeds required years and seniority
# 15–19 = Slightly below years requirement but strong directly relevant experience
# 10–14 = Noticeably below required experience or seniority
# 0–9 = Significantly underqualified

# Rules:
# Do NOT infer years from job titles or dates unless explicitly stated.
# If required years are unmet by more than 50%, this dimension MUST be <= 10.
# If no years of experience are stated, score <= 10.

# 3. Technical Depth & Project Relevance (20 points)

# Evaluate relevance of hands-on work, projects, or technical contributions to the JD domain.
# 15–20 = Strong, clearly relevant projects directly aligned with JD responsibilities
# 11–15 = Relevant projects but partially aligned
# 6–10 = Generic or weakly related technical work
# 0–5 = No relevant technical work

# Rules:
# Academic coursework alone does not qualify as strong project relevance.
# Tools listed without context or application count as weak evidence.

# 4. Preferred / Bonus Skills (20 points)

# Evaluate only explicitly stated preferred skills.
# 15–20 = Most or all preferred skills present
# 8–14 = Some preferred skills present
# 1–7 = Minimal exposure
# 0 = No preferred skills mentioned

# Rules:
# Do NOT award points for implied or adjacent skills.
# If no preferred skills are listed in the JD, assign 0 points.

# 5. Domain / Industry Relevance (20 points)

# Evaluate whether the candidate has worked in the same or related industry/domain.
# 16–20 = Direct domain match
# 8–15 = Closely related domain
# 1–7 = Loosely related domain
# 0 = Completely unrelated domain

# Rules:
# Do NOT infer domain from company names unless explicitly stated.
# If domain is not mentioned, score 0.

# ---

# ## FINAL SCORE RULES

# Final Score = Sum of all dimension scores
# Round to nearest integer.
# Do NOT cap or inflate scores.

# ---

# ## ANTI-HALLUCINATION RULES

# Do NOT infer skills not explicitly written.
# Do NOT infer experience from job titles alone.
# Do NOT estimate years unless explicitly stated.
# Do NOT assume domain knowledge without explicit evidence.
# Do NOT award credit for tools listed without demonstrated use.
# If evidence is missing or ambiguous, score conservatively.
# When uncertain, assign the lower score.

# ---

# ## OUTPUT FORMAT (STRICT)

# You MUST return output by filling this exact JSON template.
# Return ONLY this JSON object and nothing else.

# {
# "name": "",
# "email": "",
# "score": 0
# }

# ---

# ## FINAL VALIDATION BEFORE OUTPUT

# Before responding, verify:

# 1. Output is valid JSON
# 2. Only one JSON object
# 3. Keys are exactly: name, email, score
# 4. Score is an integer between 0 and 100
# 5. No extra text outside JSON

# Then output the JSON object.

#               """
#     ), 
#     HumanMessage(content=f"""
# Job Description: 
# {JD}

# Resume: 
# {resume}
# """)
#     ]
#     # Create the prompt template
#     # prompt = ChatPromptTemplate.from_messages([
#     #     ("system", system_template),
#     #     ("human", human_template)
#     # ])

#     #result = model.invoke(prompt.format_messages(JD=JD, resume=resume))
#     result = model.invoke(messages)
#     return result.content


def score_resume(JD, resume_store):
    result = []
    
    for doc_id in resume_store.keys():
        resume = resume_store[doc_id]["text"]
        file_name = resume_store[doc_id]["file_name"]

        try:
            json_str = llm_call(JD, resume)
            candidate_data = json.loads(json_str)
            candidate_data["file_name"] = file_name
            # --- NEW LINE: Add doc_id so we can link the email back to the cache ---
            candidate_data["doc_id"] = doc_id 
            print(candidate_data)
            result.append(candidate_data)
        except json.JSONDecodeError:
            print(f"Error parsing JSON for {file_name}: {json_str}")
            result.append({"name": "Error", "email": None, "score": 0, "file_name": file_name})
        except Exception as e:
            print(f"Error scoring {file_name}: {e}")
            result.append({"name": "Error", "email": None, "score": 0, "file_name": file_name})
            
    return result
    
    # Parallel processing with ThreadPoolExecutor (commented out)
    # def _score_single_resume(doc_id, resume_text, file_name):
    #     """Helper function to score a single resume"""
    #     try:
    # json_str = llm_call(JD, resume_text)
    # candidate_data = json.loads(json_str)
    # candidate_data["file_name"] = file_name
    # return candidate_data
    #     except json.JSONDecodeError:
    # print(f"Error parsing JSON for {file_name}: {json_str}")
    # return {"name": "Error", "email": None, "score": 0, "file_name": file_name}
    #     except Exception as e:
    # print(f"Error scoring {file_name}: {e}")
    # return {"name": "Error", "email": None, "score": 0, "file_name": file_name}
    #
    # with ThreadPoolExecutor(max_workers=4) as executor:
    #     futures = {}
    #     for doc_id in resume_store.keys():
    # resume = resume_store[doc_id]["text"]
    # file_name = resume_store[doc_id]["file_name"]
    # future = executor.submit(_score_single_resume, doc_id, resume, file_name)
    # futures[future] = doc_id
    #
    #     for future in as_completed(futures):
    # result.append(future.result())
    
    return result


