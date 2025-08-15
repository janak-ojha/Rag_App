
from pinecone import Pinecone, ServerlessSpec
import uuid
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
from pinecone import Pinecone
from django.conf import settings

# Initialize Pinecone
pc = Pinecone(api_key=settings.PINECONE_API_KEY)
INDEX_NAME = "chats"
if INDEX_NAME not in pc.list_indexes().names():
    pc.create_index(
        name=INDEX_NAME,
        dimension=768,
        metric="cosine",
        spec=ServerlessSpec(cloud="aws", region="us-east-1")
    )

index = pc.Index(INDEX_NAME)

# Load embedding model
embedding_model = SentenceTransformer("all-mpnet-base-v2")  # 768-dim output

def upsert_to_pinecone(pdf_id, full_text):
    # Step 1: Split into chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=512,
        chunk_overlap=100,
        separators=["\n\n", "\n", ".", " ", ""]
    )
    chunks = splitter.split_text(full_text)

    # Step 2: Generate embeddings
    embeddings = embedding_model.encode(chunks, show_progress_bar=True)

    # Step 3: Prepare vectors
    vectors = [
        {
            "id": str(uuid.uuid4()),
            "values": emb.tolist(),
            "metadata": {
                "text": chunk[:1000],
                "pdf_id": str(pdf_id),
                "chunk_index": idx
            }
        }
        for idx, (chunk, emb) in enumerate(zip(chunks, embeddings))
    ]

    # Step 4: Upsert to Pinecone
    index.upsert(vectors=vectors)

    return chunks, vectors
