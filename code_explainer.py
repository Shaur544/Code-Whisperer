# code_explainer.py
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from mistralai.client import MistralClient
from mistralai.models.chat_completion import ChatMessage
from dotenv import load_dotenv
import os

load_dotenv()

class CodeAnalyzer:
    def __init__(self):
        self.client = MistralClient(api_key=os.environ.get("MISTRAL_API_KEY"))
        self.vectorstore = None
        self.retriever = None
    
    def create_vectorstore(self, code_chunks):
        """Create vector store from code chunks"""
        texts = [chunk["content"] for chunk in code_chunks]
        splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
        docs = splitter.create_documents(texts)

        # Use HuggingFace embeddings
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'}
        )
        
        self.vectorstore = Chroma.from_documents(docs, embeddings)
        self.retriever = self.vectorstore.as_retriever(search_kwargs={"k": 5})
        return self
    
    def ask_question(self, question: str) -> str:
        """Ask a question about the codebase with context retrieval"""
        if not self.retriever:
            raise ValueError("Vector store not initialized. Call create_vectorstore() first.")
        
        # Retrieve relevant context
        relevant_docs = self.retriever.get_relevant_documents(question)
        context = "\n\n".join([doc.page_content for doc in relevant_docs])
        
        # Format prompt for code analysis
        system_prompt = """You are an expert code analyst. Analyze the provided code context and answer questions about it.

Guidelines:
- Be concise but thorough
- Focus on the code structure, functionality, and purpose
- If the context doesn't contain enough information, say so
- Provide specific examples from the code when relevant
- Explain technical concepts clearly"""

        user_prompt = f"""Context (relevant code files):
{context}

Question: {question}

Please provide a detailed answer based on the code context above."""

        try:
            messages = [
                ChatMessage(role="system", content=system_prompt),
                ChatMessage(role="user", content=user_prompt)
            ]
            response = self.client.chat(
                model="mistral-7b-instruct-v0.3",
                messages=messages,
                max_tokens=1000,
                temperature=0.3
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error calling Mistral API: {str(e)}"

def create_code_qa(code_chunks):
    """Create a code analyzer instance"""
    analyzer = CodeAnalyzer()
    analyzer.create_vectorstore(code_chunks)
    return analyzer
