from typing import Any, Dict, List

from groq import Groq
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import FakeEmbeddings
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.config import get_settings


class ChatRagService:
    def __init__(self) -> None:
        settings = get_settings()
        self.client = Groq(api_key=settings.GROQ_API_KEY)
        self.model_name = "llama-3.3-70b-versatile"

        try:
            self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        except ImportError:
            # Fallback when sentence-transformers/torch stack is unavailable.
            self.embeddings = FakeEmbeddings(size=384)

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
        )

    def _build_vector_store(self, text_content: str) -> FAISS:
        if not text_content or text_content.strip() == "":
            text_content = "No report context available."

        texts = self.text_splitter.split_text(text_content)
        if not texts:
            texts = [text_content]
        return FAISS.from_texts(texts, self.embeddings)

    def _contextualize_query(self, query: str, chat_history: List[Dict[str, Any]]) -> str:
        if not chat_history:
            return query

        recent_history = chat_history[-4:]
        history_text = "\n".join(
            [
                f"{'User' if msg['role'] == 'user' else 'Assistant'}: {msg['content']}"
                for msg in recent_history
            ]
        )
        contextualize_prompt = (
            "Given a chat history and the latest user question, formulate a standalone question "
            "which can be understood without the chat history. Do NOT answer the question, just "
            "reformulate it if needed and otherwise return it as is.\n\n"
            f"Chat History:\n{history_text}\n\nLatest User Question: {query}\n\nStandalone Question:"
        )

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You reformulate questions to be standalone.",
                    },
                    {"role": "user", "content": contextualize_prompt},
                ],
                temperature=0.1,
                max_tokens=200,
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return query

    def get_response(
        self,
        query: str,
        report_text: str,
        chat_history: List[Dict[str, Any]],
    ) -> str:
        contextualized_query = self._contextualize_query(query, chat_history)
        vectorstore = self._build_vector_store(report_text)

        try:
            retriever = vectorstore.as_retriever(search_kwargs={"k": 3})
            docs = retriever.get_relevant_documents(contextualized_query)
            context = "\n\n".join(doc.page_content for doc in docs)
            if context.strip() == "No report context available.":
                context = ""
        except Exception:
            context = ""

        system_prompt = (
            "You are an assistant for question-answering tasks. "
            "Use the following pieces of retrieved context to answer the question. "
            "If you don't know the answer, just say that you don't know. "
            "Use three sentences maximum and keep the answer concise."
        )

        messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]

        if chat_history:
            messages.extend(chat_history[-6:])

        if context:
            user_message = f"Context:\n{context}\n\nQuestion: {query}"
        else:
            user_message = (
                f"Question: {query}\n\nNote: No report context is available. "
                "Please answer based on the chat history."
            )
        messages.append({"role": "user", "content": user_message})

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.7,
                max_tokens=500,
            )
            return response.choices[0].message.content
        except Exception as exc:  # noqa: BLE001
            return f"Error generating response: {str(exc)}"

