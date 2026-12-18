"""
Hybrid Personal Assistant
Answers from Knowledge Base (RAG) OR General Questions
"""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import logging

# LLM Providers
from langchain_cohere import ChatCohere
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI

# Chains & Memory
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.prompts import PromptTemplate, ChatPromptTemplate
from langchain_core.documents import Document
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

# Local imports
from backend.config import settings
from backend.core.document_processing.pdf_processor import PDFProcessor
from backend.core.document_processing.text_chunker import TextChunker
from backend.core.vector_store.manager import VectorStoreManager
from backend.utils.cache import QueryCache

logger = logging.getLogger(__name__)
MAX_OUTPUT_TOKENS = 400


class LLMFactory:
    """Create LLM instances based on provider"""
    
    @staticmethod
    def create(provider: str = None, temperature: float = 0.3):
        provider = provider or settings.LLM_PROVIDER
        
        if provider == "cohere":
            return ChatCohere(
                model="command-r-plus-08-2024",
                temperature=temperature,
                max_tokens=MAX_OUTPUT_TOKENS,
                cohere_api_key=settings.COHERE_API_KEY
            )
        elif provider == "groq":
            return ChatGroq(
                model_name="llama-3.1-8b-instant",
                temperature=temperature,
                max_tokens=MAX_OUTPUT_TOKENS,
                api_key=settings.GROQ_API_KEY
            )
        elif provider == "openai":
            return ChatOpenAI(
                model_name="gpt-3.5-turbo",
                temperature=temperature,
                max_tokens=MAX_OUTPUT_TOKENS,
                api_key=settings.OPENAI_API_KEY
            )
        else:
            raise ValueError(f"Unknown provider: {provider}")


class HybridAssistant:
    """
    Personal Assistant that:
    1. Answers from knowledge base when relevant
    2. Answers general questions when not in KB
    """
    
    def __init__(
        self,
        llm_provider: str = None,
        knowledge_base_path: str | Path | None = None,
        vector_db_path: str | Path | None = None,
        cache_namespace: str = "default",
    ):
        self.llm_provider = llm_provider or settings.LLM_PROVIDER
        self.knowledge_base_path = Path(knowledge_base_path or settings.KNOWLEDGE_BASE_PATH)
        self.vector_db_path = Path(vector_db_path or settings.VECTOR_DB_PATH)
        
        # Initialize components
        self.pdf_processor = PDFProcessor(
            parallel=settings.ENABLE_PARALLEL_PROCESSING,
            max_workers=settings.MAX_WORKERS
        )
        self.chunker = TextChunker(settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        self.vector_store = VectorStoreManager(persist_directory=str(self.vector_db_path))
        
        # Initialize Redis cache
        self.cache = QueryCache(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            password=settings.REDIS_PASSWORD,
            ttl=settings.CACHE_TTL,
            enabled=settings.REDIS_ENABLED,
            namespace=cache_namespace,
        )
        
        # LLM (will be initialized later)
        self.llm = None
        
        # Conversation memory - using ChatMessageHistory
        self.chat_history = ChatMessageHistory()
        self.max_history = 10
        
        # Chains
        self.rag_chain = None
        self.general_chain = None
        self.retriever = None
        self._provider_chains: Dict[str, Tuple[Any | None, Any]] = {}
        
        self.is_initialized = False
    
    def initialize(self, force_rebuild: bool = False) -> bool:
        """Initialize the assistant"""
        logger.info(f" Initializing Hybrid Assistant with {self.llm_provider.upper()}")
        
        # Create LLM
        self.llm = LLMFactory.create(self.llm_provider)
        
        logger.info(" Retrieval Mode: cosine similarity")
        
        # Load or build vector store
        if not force_rebuild and self.vector_store.load_vector_store():
            logger.info(" Using existing knowledge base")
        else:
            logger.info(" Building knowledge base from PDFs...")
            
            if not os.path.exists(self.knowledge_base_path):
                os.makedirs(self.knowledge_base_path)
                logger.warning(f"Created empty folder: {self.knowledge_base_path}")
                logger.warning("Add PDF files and run again with force_rebuild=True")
            
            # Process PDFs
            documents = self.pdf_processor.process_directory(self.knowledge_base_path)
            
            if documents:
                chunks = self.chunker.chunk_documents(documents)
                self.vector_store.create_vector_store(chunks)
            else:
                logger.warning(" No documents found in knowledge base")
        
        # Setup chains
        self._setup_chains()
        
        self.is_initialized = True
        logger.info(" Assistant initialized successfully!")
        
        return True
    
    def _setup_chains(self):
        """Setup RAG and General chains"""

        self.rag_chain, self.general_chain, self.retriever = self._build_chains(self.llm)
        self._provider_chains[self.llm_provider] = (self.rag_chain, self.general_chain)

    def _build_chains(self, llm: Any) -> Tuple[Any | None, Any, Any | None]:
        # ===== RAG Chain (for knowledge base queries) =====
        rag_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful personal assistant with access to a knowledge base.

Use the following context from the knowledge base to answer the question.
Be accurate and cite information from the context when possible.

Context:
{context}

Chat History:
{chat_history}"""),
            ("human", "{question}")
        ])
        
        # Debug logging
        vector_store_exists = self.vector_store.vector_store is not None
        doc_count = self.vector_store.vector_store._collection.count() if vector_store_exists else 0
        logger.info(f"🔧 Setting up chains - Vector store exists: {vector_store_exists}, Doc count: {doc_count}")

        retriever = None
        rag_chain = None
        if self.vector_store.vector_store:
            # Modern LCEL chain
            def format_docs(docs):
                return "\n\n".join(doc.page_content for doc in docs)
            
            retriever = self.vector_store.get_retriever()
            
            rag_chain = (
                {
                    "context": retriever | format_docs,
                    "question": RunnablePassthrough(),
                    "chat_history": lambda _: self._format_chat_history()
                }
                | rag_prompt
                | llm
                | StrOutputParser()
            )
            logger.info("✓ RAG chain created successfully")
        else:
            logger.warning("⚠ RAG chain NOT created - vector store is empty")

        # ===== General Chain (for random questions) =====
        general_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a helpful, friendly personal assistant.
            
You can answer any question the user asks - general knowledge, advice, 
coding help, explanations, creative tasks, etc.

Be conversational and helpful. If you don't know something, say so honestly.

Previous conversation:
{chat_history}"""),
            ("human", "{question}")
        ])

        general_chain = general_prompt | llm | StrOutputParser()
        return rag_chain, general_chain, retriever

    def _chains_for_provider(self, provider: str) -> Tuple[Any | None, Any]:
        if provider == self.llm_provider:
            return self.rag_chain, self.general_chain

        chains = self._provider_chains.get(provider)
        if chains is None:
            llm = LLMFactory.create(provider)
            rag_chain, general_chain, _ = self._build_chains(llm)
            chains = (rag_chain, general_chain)
            self._provider_chains[provider] = chains
        return chains
    
    def _format_chat_history(self) -> str:
        """Format chat history for prompts"""
        messages = self.chat_history.messages[-self.max_history:]  # Last N messages
        
        history = []
        for msg in messages:
            role = "Human" if msg.type == "human" else "Assistant"
            history.append(f"{role}: {msg.content}")
        
        return "\n".join(history) if history else "No previous conversation"
    
    def ask(
        self,
        question: str,
        model_provider: str | None = None,
        source_mode: str = "auto",
    ) -> Dict:
        """
        Main method to ask questions
        Automatically decides: RAG or General response
        Checks cache first for instant responses
        """
        if not self.is_initialized:
            return {
                "answer": " Assistant not initialized. Call initialize() first.",
                "source_type": "error",
                "sources": []
            }
        
        provider = model_provider or self.llm_provider
        if source_mode not in {"auto", "documents", "general"}:
            raise ValueError(f"Unknown source mode: {source_mode}")
        cache_key = f"{provider}:{source_mode}:{question}"
        logger.info(
            "Question: %s (provider: %s, source mode: %s)",
            question,
            provider,
            source_mode,
        )

        # Check cache first
        cached_response = self.cache.get(cache_key)
        if cached_response:
            logger.info("📦 Returning cached response")
            return cached_response

        rag_chain, general_chain = self._chains_for_provider(provider)

        if source_mode == "general":
            response = self._answer_general_question(question, general_chain)
        else:
            is_relevant, relevant_docs, scores = self.vector_store.is_query_relevant(
                question,
                threshold=0.2,
            )
            logger.info(
                "Query check - relevant: %s, docs: %s, RAG chain exists: %s",
                is_relevant,
                len(relevant_docs),
                rag_chain is not None,
            )

        if source_mode == "documents":
            if is_relevant and rag_chain and relevant_docs:
                logger.info("Using knowledge base (%s docs found)", len(relevant_docs))
                response = self._answer_from_knowledge_base(
                    question,
                    relevant_docs,
                    scores,
                    rag_chain,
                )
            else:
                response = {
                    "answer": (
                        "I couldn't find a relevant answer in your uploaded documents. "
                        "Try General knowledge or add more documents."
                    ),
                    "source_type": "knowledge_base",
                    "sources": [],
                    "_no_llm_usage": True,
                }
        elif source_mode == "auto" and is_relevant and rag_chain and relevant_docs:
            response = self._answer_from_knowledge_base(
                question,
                relevant_docs,
                scores,
                rag_chain,
            )
        elif source_mode == "auto":
            response = self._answer_general_question(question, general_chain)
        
        if response.get("source_type") != "error":
            self.cache.set(cache_key, response)
        
        return response
    
    def _answer_from_knowledge_base(
        self, 
        question: str, 
        relevant_docs: List[Document],
        scores: List[float],
        rag_chain: Any | None = None,
    ) -> Dict:
        """Answer using RAG from knowledge base"""
        logger.info(" Answering from Knowledge Base (RAG)")
        
        try:
            # Get answer from RAG chain
            chain = rag_chain if rag_chain is not None else self.rag_chain
            answer = chain.invoke(question)
            
            # Update memory
            self.chat_history.add_user_message(question)
            self.chat_history.add_ai_message(answer)
            
            # Format sources from relevant_docs
            sources = []
            for i, doc in enumerate(relevant_docs[:3]):  # Top 3 sources for faster processing
                sources.append({
                    "content": doc.page_content[:300] + "..." if len(doc.page_content) > 300 else doc.page_content,
                    "source": doc.metadata.get("filename", "Unknown"),
                    "page": doc.metadata.get("page", "N/A"),
                    "extraction_method": doc.metadata.get("extraction_method", "unknown"),
                    "relevance": scores[i] if i < len(scores) else None
                })
            
            return {
                "answer": answer,
                "source_type": "knowledge_base",
                "sources": sources
            }
            
        except Exception as e:
            logger.error(f"RAG error: {e}")
            return {
                "answer": "The selected model could not answer this request.",
                "source_type": "error",
                "sources": [],
                "provider_status_code": getattr(e, "status_code", None),
            }
    
    def _answer_general_question(self, question: str, chain: Any | None = None) -> Dict:
        """Answer general questions using LLM directly"""
        logger.info(" Answering as General Question")
        
        try:
            chat_history = self._format_chat_history()
            
            selected_chain = chain if chain is not None else self.general_chain
            answer = selected_chain.invoke({
                "question": question,
                "chat_history": chat_history
            })
            
            # Update memory manually for general chain
            self.chat_history.add_user_message(question)
            self.chat_history.add_ai_message(answer)
            
            return {
                "answer": answer,
                "source_type": "general_knowledge",
                "sources": []
            }
            
        except Exception as e:
            logger.error(f"General chain error: {e}")
            import traceback
            traceback.print_exc()
            return {
                "answer": f"Sorry, I encountered an error: {str(e)}",
                "source_type": "error",
                "sources": [],
                "provider_status_code": getattr(e, "status_code", None),
            }
    
    def force_rag(self, question: str) -> Dict:
        """Force answer from knowledge base only"""
        if not self.rag_chain:
            return {
                "answer": "Knowledge base not available",
                "source_type": "error",
                "sources": []
            }
        
        relevant_docs = self.vector_store.similarity_search(question)
        scores = [0.5] * len(relevant_docs)  # Placeholder scores
        
        return self._answer_from_knowledge_base(question, relevant_docs, scores)
    
    def force_general(self, question: str) -> Dict:
        """Force answer as general question"""
        return self._answer_general_question(question)
    
    def search_knowledge_base(self, query: str, k: int = 5) -> List[Dict]:
        """Search knowledge base without generating answer"""
        docs = self.vector_store.similarity_search(query, k=k)
        
        return [
            {
                "content": doc.page_content,
                "source": doc.metadata.get("filename", "Unknown"),
                "page": doc.metadata.get("page", "N/A")
            }
            for doc in docs
        ]
    
    def add_document(self, pdf_path: str) -> bool:
        """Add a new PDF to knowledge base"""
        try:
            documents = self.pdf_processor.extract_text_from_pdf(pdf_path)
            chunks = self.chunker.chunk_documents(documents)
            self.vector_store.add_documents(chunks)
            
            # Reinitialize RAG chain with updated retriever
            self._setup_chains()
            
            logger.info(f" Added {pdf_path} to knowledge base")
            return True
            
        except Exception as e:
            logger.error(f"Error adding document: {e}")
            return False
    
    def clear_memory(self):
        """Clear conversation history and optionally cache"""
        self.chat_history.clear()
        logger.info("🧹 Conversation memory cleared")
    
    def clear_cache(self):
        """Clear all cached queries"""
        if self.cache.clear_all():
            logger.info("🧹 Query cache cleared")
            return True
        return False
    
    def get_stats(self) -> Dict:
        """Get assistant statistics"""
        stats = {
            "llm_provider": self.llm_provider,
            "is_initialized": self.is_initialized,
            "vector_store": self.vector_store.get_stats(),
            "memory_messages": len(self.chat_history.messages),
            "cache": self.cache.get_stats()
        }
        return stats