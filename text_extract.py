from pathlib import Path
import os
import pandas as pd
from dotenv import load_dotenv
from mistralai.client import Mistral
from scorer import score_resume
from cache import extract_text_with_cache, get_file_hash

load_dotenv()
client = Mistral(api_key=os.getenv("MISTRAL_API_KEY"))

def _mistral_ocr_for_cache(file_path):
    """Wrapper function for Mistral OCR to be used with cache"""
    path = Path(file_path)
    
    # Upload file for OCR
    uploaded_file = client.files.upload(
        file={
            "file_name": path.name,
            "content": path.read_bytes(),
        },
        purpose="ocr"
    )

    # Get signed URL
    signed_url = client.files.get_signed_url(
        file_id=uploaded_file.id,
        expiry=1
    )

    # OCR processing
    ocr_response = client.ocr.process(
        document={
            "type": "document_url",
            "document_url": signed_url.url
        },
        model="mistral-ocr-latest"
    )

    # Combine pages
    pages = []
    for page in ocr_response.pages:
        pages.append(page.markdown)

    return "\n\n".join(pages)

import json # Make sure to import json at the top of the file

def extract_and_store_resumes(file_paths, JD):
    # Local resume store for this batch of uploads only
    resume_store = {}
    
    for file_path in file_paths:
        path = Path(file_path)
        doc_id = get_file_hash(file_path)

        # Use cache wrapper for OCR
        full_text = extract_text_with_cache(file_path, _mistral_ocr_for_cache)

        # Store in dictionary
        resume_store[doc_id] = {
            "file_name": path.name,
            "text": full_text
        }

        print(f"Stored {path.name} with ID: {doc_id}")

    results = score_resume(JD, resume_store)
    
    # Save Email -> Hash mapping ---
    mapping_file = "JSON/candidate_mapping.json"
    mapping = {}
    if os.path.exists(mapping_file):
        with open(mapping_file, "r") as f:
            mapping = json.load(f)
            
    for res in results:
        email = res.get("email")
        doc_id = res.get("doc_id")
        if email and email != "Error" and doc_id:
            mapping[email] = doc_id # Link the email to the OCR cache hash
            
    with open(mapping_file, "w") as f:
        json.dump(mapping, f, indent=2)
        
    # Remove doc_id before displaying in Gradio to keep the UI clean
    for r in results:
        r.pop("doc_id", None)
    # --- END NEW BLOCK ---

    df = pd.DataFrame(results)
    return df