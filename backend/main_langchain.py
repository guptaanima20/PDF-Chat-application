from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import os
from dotenv import load_dotenv

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda
from google import genai as google_genai
from langgraph.graph import StateGraph, END




load_dotenv()
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

vectorstore = None
retriever = None
chat_history = []

class ChatRequest(BaseModel):
    question: str
    history: Optional[List] = []

class ChatResponse(BaseModel):
    answer: str




# Google client
google_client = google_genai.Client(
    api_key=os.getenv("GOOGLE_API_KEY")
)

# LLM
llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite",
    temperature=0.2,
    google_api_key=os.getenv("GOOGLE_API_KEY")
)

# GeminiEmbeddings

class GeminiEmbeddings:
    def embed_documents(self, texts):
        embeddings = []
        for text in texts:
            # Clean text — special characters hatao
            clean_text = text.encode(
                'utf-8', errors='ignore'
            ).decode('utf-8')
            
            result = google_client.models.embed_content(
                model="gemini-embedding-001",
                contents=clean_text
            )
            embeddings.append(result.embeddings[0].values)
        return embeddings

    def embed_query(self, text):
        clean_text = text.encode(
            'utf-8', errors='ignore'
        ).decode('utf-8')
        
        result = google_client.models.embed_content(
            model="gemini-embedding-001",
            contents=clean_text
        )
        return result.embeddings[0].values

embeddings = GeminiEmbeddings()



@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    global vectorstore, retriever, chat_history

    # File save karo
    file_path = f"/tmp/{file.filename}"
    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    # Load + chunk
    loader = PyPDFLoader(file_path)
    docs = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50
    )
    chunks = splitter.split_documents(docs)

    for chunk in chunks:
        chunk.page_content = chunk.page_content.encode(
            'utf-8', errors='ignore'
        ).decode('utf-8')

    

    # Vector store
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        collection_name="pdf_docs"
    )

    retriever = vectorstore.as_retriever(
        search_kwargs={"k": 3}
    )

    chat_history = []

    return {
        "message": "PDF processed!",
        "chunks": len(chunks)
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    global retriever, chat_history

    if not retriever:
        return ChatResponse(
            answer="Please upload a PDF first!"
        )

    # History convert
    history_msgs = []
    for msg in request.history:
        if msg.get("role") == "user":
            history_msgs.append(
                HumanMessage(content=msg["content"])
            )
        elif msg.get("role") == "assistant":
            history_msgs.append(
                AIMessage(content=msg["content"])
            )

    # Context get karo
    def get_context(inputs):
        if inputs.get("chat_history"):
            contextualize_prompt = ChatPromptTemplate.from_messages([
                ("system", "Reformulate as standalone question."),
                MessagesPlaceholder("chat_history"),
                ("human", "{input}")
            ])
            chain = contextualize_prompt | llm | StrOutputParser()
            reformulated = chain.invoke({
                "input": inputs["input"],
                "chat_history": inputs["chat_history"]
            })
            return retriever.invoke(reformulated)
        return retriever.invoke(inputs["input"])

    def format_docs(docs):
        return "\n\n".join(
            doc.page_content for doc in docs
        )

    # QA Prompt
    qa_prompt = ChatPromptTemplate.from_messages([
        ("system", """Answer based on context only.
        Say 'I don't know' if not in context.

        Context: {context}"""),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}")
    ])

    # Chain
    rag_chain = (
        {
            "context": RunnableLambda(get_context) | format_docs,
            "input": RunnableLambda(lambda x: x["input"]),
            "chat_history": RunnableLambda(
                lambda x: x["chat_history"]
            )
        }
        | qa_prompt
        | llm
        | StrOutputParser()
    )

    answer = rag_chain.invoke({
        "input": request.question,
        "chat_history": history_msgs
    })

    chat_history.append(HumanMessage(content=request.question))
    chat_history.append(AIMessage(content=answer))

    return ChatResponse(answer=answer)

@app.get("/health")
def health():
    return {
        "status": "ok",
        "vectorstore": vectorstore is not None
    }