# AI Resume Agent & HR Dashboard

An intelligent resume screening and interview proctoring agent built with Python and Gradio. This application empowers HR teams to parse resumes, match them against job descriptions, generate candidate access credentials, and conduct automated, proctored interviews.

## Features
- **Resume Screening**: Upload candidate resumes in PDF format and match them against specific Job Descriptions.
- **Candidate Credential Generation**: Automatically generate access passwords for selected candidates.
- **Automated Interviewing**: Conduct interactive, AI-driven candidate interviews with audio processing.
- **Interview Proctoring**: Built-in proctoring checks including camera access and tab-switch monitoring.
- **HR Dashboard**: A comprehensive Gradio interface for HR professionals to manage the screening process.

## How the AI Agents Work

The system employs two distinct AI workflows to evaluate candidates efficiently:

1. **AI Resume Screener (`scorer.py`)**: 
   - Uses Groq's fast LLMs to strictly parse unstructured PDF resumes and evaluate them deterministically against the provided Job Description.
   - Computes an objective 0-100 match score based on a weighted methodology (Mandatory Skills, Experience, Education, Projects/Certifications).
   
2. **AI Interview Agent (`agent.py`)**: 
   - Powered by **LangChain** and **LangGraph** (StateGraph), the agent acts as a virtual technical interviewer.
   - **Planner Node**: At the start, it analyzes both the JD and the candidate's resume to generate a progressive list of exactly 10 interview questions tailored to the candidate's experience level (from basic concepts to advanced problem-solving scenarios).
   - **Interview Loop**: It sequentially asks questions, listens to responses (via audio transcription), evaluates the answers on a 1-5 scale, and intelligently decides whether to ask a follow-up question or proceed to the next topic.

## Tech Stack
- **UI Framework**: Gradio
- **AI/LLM**: LangChain, LangGraph, OpenAI, Mistral, Groq, Jina
- **Document Processing**: PyMuPDF, pdfminer, pytesseract, Unstructured
- **Dependency Management**: uv (pyproject.toml)

## Setup & Installation

### Prerequisites
- Python 3.10+
- `uv` package manager (recommended) or `pip`

### Installation
1. Clone the repository:
   ```bash
   git clone <your-repo-url>
   cd AI_Resume_agent
   ```

2. Install dependencies using `uv` or `pip`:
   ```bash
   # If using uv
   uv venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   uv pip install -e .

   # Or using pip directly
   pip install -r requirements.txt # if exported, else rely on pyproject.toml
   ```

3. Configure Environment Variables:
   Copy the example environment file and add your API keys.
   ```bash
   cp .env.example .env
   ```
   *Note: Never commit your `.env` file to version control.*

4. Run the application:
   ```bash
   python app.py
   ```

## Usage
1. Open the Gradio app in your browser (default usually `http://localhost:7860`).
2. Navigate to the **HR Dashboard**.
3. In the **Resume Screening & Setup** tab, paste a Job Description and upload candidate PDFs.
4. Click **Analyze** to parse and score resumes.
5. Generate candidate passwords and proceed to the automated interview workflows.

## Contributing
Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details on our code of conduct, and the process for submitting pull requests to us.

## License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
