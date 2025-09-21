import re
import numpy as np
from typing import List, Dict
from sentence_transformers import SentenceTransformer
from django.conf import settings
import google.generativeai as genai
from .pinecone import index
import logging

# Setup logger
logger = logging.getLogger("myapp")

# Initialize Gemini and embedding model
genai.configure(api_key=settings.GEMINI_API_KEY)
model = SentenceTransformer("all-mpnet-base-v2")  # 768-dimension
gemini_model = genai.GenerativeModel("models/gemini-1.5-flash")

TOP_K = 50
MIN_CHUNK_LENGTH = 50
MAX_CONTEXT_CHUNKS = 8

def encode_query(query: str) -> List[float]:
    embedding = model.encode(query, convert_to_numpy=True).tolist()
    return embedding

def semantic_search(query: str, pdf_id: str) -> List[Dict]:
    try:
        query_vector = encode_query(query)
        response = index.query(
            vector=query_vector,
            top_k=TOP_K,
            include_metadata=True,
            filter={"pdf_id": str(pdf_id)}
        )
        return response.get("matches", [])
    except Exception as e:
        logger.exception(f"Pinecone query failed: {e}")
        return []

def extract_context_chunks(matches: List[Dict]) -> List[str]:
    chunks = []
    for match in matches:
        text = match.get("metadata", {}).get("text", "").strip()
        if len(text) >= MIN_CHUNK_LENGTH:
            chunks.append(text)
        if len(chunks) >= MAX_CONTEXT_CHUNKS:
            break
    return chunks

def generate_prompt(query: str, context_chunks: List[str]) -> str:
    formatted_context = "\n\n".join(text for text in context_chunks)
    return f"""
You are a helpful and knowledgeable assistant. Based only on the DOCUMENT CONTEXT provided below, answer the QUESTION accurately.

DOCUMENT CONTEXT:
{formatted_context}

QUESTION:
{query}

ANSWER INSTRUCTIONS:
- First, try to base your answer ONLY on the document context.
- If the document does not include enough information, then say: "Not present in the document. Based on my knowledge, ..." and provide the best possible answer.
- Do NOT hallucinate facts unrelated to the question.
- Answer clearly and concisely in 3–5 sentences.
- If the question asks for a list, answer in a list format.
- Use bullet points if the question asks for a list.
- Avoid citing chunk numbers or section labels.

ANSWER:
""".strip()

def generate_answer(query: str, pdf_id: str) -> str:
    matches = semantic_search(query, pdf_id)
    chunks = extract_context_chunks(matches)

    if not chunks:
        return "😔 Sorry, no relevant information found in the document."

    prompt = generate_prompt(query, chunks)

    try:
        response = gemini_model.generate_content(prompt)
        if hasattr(response, "text") and response.text:
            answer = response.text.strip()
            answer = re.sub(r"\s{2,}", " ", answer)
            return answer
        else:
            return "⚠️ Gemini did not return a valid response."
    except Exception as e:
        logger.exception(f"Error generating response from Gemini: {e}")
        return f"⚠️ Error generating response: {str(e)}"

def answer_query(query: str, pdf_id: str) -> Dict:
    answer = generate_answer(query, pdf_id)
    return {
        "question": query,
        "answer": answer
    }
