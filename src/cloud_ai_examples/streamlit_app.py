"""Small UI for the local PDF question answering example."""

import os
from pathlib import Path

import streamlit as st
from botocore.exceptions import BotoCoreError, ClientError
from pypdf.errors import PdfReadError

from cloud_ai_examples.bedrock import TITAN_EMBEDDING_MODEL, runtime_client
from cloud_ai_examples.rag import answer_question, build_index, load_index

st.set_page_config(page_title="Bedrock PDF Q&A")
st.title("Bedrock PDF Q&A")
st.caption("Local PDF index, Bedrock embeddings, and cited answers")
model_id = os.getenv("BEDROCK_TEXT_MODEL_ID", "")
embedding_model_id = os.getenv("BEDROCK_EMBEDDING_MODEL_ID", TITAN_EMBEDDING_MODEL)
pdf_dir = Path("data")
index_path = Path("indexes/pdfs.json")
question = st.text_input("Question")

if st.button("Index PDFs"):
    try:
        count = build_index(runtime_client(), pdf_dir, index_path, embedding_model_id)
        st.success(f"Indexed {count} chunks")
    except (BotoCoreError, ClientError, OSError, ValueError, PdfReadError, RuntimeError) as exc:
        st.error(f"Indexing failed: {exc}")

if st.button("Ask"):
    if not model_id:
        st.error("Set BEDROCK_TEXT_MODEL_ID")
    else:
        try:
            answer, sources = answer_question(
                runtime_client(),
                load_index(index_path, embedding_model_id),
                question,
                model_id,
                embedding_model_id,
            )
            st.write(answer)
            st.caption("Retrieved: " + ", ".join(sources))
        except (BotoCoreError, ClientError, OSError, ValueError, KeyError, RuntimeError) as exc:
            st.error(f"Question failed: {exc}")
